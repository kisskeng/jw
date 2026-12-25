package com.jw.snowglobe;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES20;
import android.opengl.GLUtils;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.SystemClock;
import android.util.Log;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.ViewConfiguration;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Calendar;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Draws a {@link Scene} on a surface from its own thread, at 30 frames a second and only while visible.
 * Public methods are called on the main thread. If the GL driver fails, everything is rebuilt after a pause.
 */
final class Renderer implements Gestures.Listener {
    private static final String TAG = "SnowGlobe";
    private static final long FRAME_MS = 33;
    private static final long RETRY_MS = 1000;
    private static final int MAX_RETRY_MS = 30_000;

    private final Context context;
    private final SharedPreferences prefs;
    private final HandlerThread thread = new HandlerThread("snowglobe-gl");
    private final Handler gl;
    private final Gestures gestures;
    private final Runnable frame = this::frame;

    // Everything below is used on the GL thread only.
    private Surface surface;
    private int width;
    private int height;
    private boolean visible;
    private Scene scene;
    private EGLDisplay display = EGL14.EGL_NO_DISPLAY;
    private EGLContext eglContext = EGL14.EGL_NO_CONTEXT;
    private EGLSurface eglSurface = EGL14.EGL_NO_SURFACE;
    private long lastFrame;
    private long nextBrightness;
    private int failures;

    Renderer(Context context) {
        // Device-protected storage: readable straight after a restart, before any unlock.
        this.context = context.createDeviceProtectedStorageContext();
        prefs = this.context.getSharedPreferences("globe", Context.MODE_PRIVATE);
        thread.start();
        gl = new Handler(thread.getLooper());
        gestures = new Gestures(this, ViewConfiguration.get(context).getScaledTouchSlop() * 1.5f);
    }

    // ---- main thread -------------------------------------------------------------------------------------------

    void surface(Surface s, int w, int h) {
        gl.post(() -> {
            if (surface != s) closeSurface();
            surface = s;
            width = w;
            height = h;
            if (scene != null && eglSurface != EGL14.EGL_NO_SURFACE) scene = resized(scene);
            schedule();
        });
    }

    /** Returns only when the GL thread has let go of the surface, as Android requires. */
    void surfaceGone() {
        waitFor(() -> {
            closeSurface();
            surface = null;
            gl.removeCallbacks(frame);
        });
    }

    void visible(boolean value) {
        gl.post(() -> {
            visible = value;
            lastFrame = 0;
            schedule();
        });
    }

    void release() {
        waitFor(() -> {
            gl.removeCallbacks(frame);
            surface = null;
            closeAll();
        });
        thread.quitSafely();
    }

    void touch(MotionEvent e) {
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN: gestures.down(e.getEventTime(), e.getX(), e.getY()); break;
            case MotionEvent.ACTION_MOVE: gestures.move(e.getX(), e.getY()); break;
            case MotionEvent.ACTION_UP: gestures.up(e.getEventTime(), e.getX(), e.getY()); break;
            case MotionEvent.ACTION_CANCEL: gestures.cancel(); break;
            default: break;
        }
    }

    void nextMood() {
        onScene(() -> {
            scene.doubleTap(width / 2f, height / 2f);
            save();
        });
    }

    @Override
    public void press(float x, float y) {
        onScene(() -> scene.press(x, y));
    }

    @Override
    public void drag(float x, float y, float dx, float dy) {
        onScene(() -> scene.drag(x, y, dx, dy));
    }

    @Override
    public void tap(float x, float y) {
        onScene(() -> scene.tap(x, y));
    }

    @Override
    public void doubleTap(float x, float y) {
        onScene(() -> {
            scene.doubleTap(x, y);
            save();
        });
    }

    private void onScene(Runnable action) {
        gl.post(() -> {
            if (scene != null) action.run();
        });
    }

    private void waitFor(Runnable action) {
        CountDownLatch done = new CountDownLatch(1);
        if (!gl.post(() -> {
            try {
                action.run();
            } finally {
                done.countDown();
            }
        })) return;
        try {
            if (!done.await(3, TimeUnit.SECONDS)) Log.w(TAG, "GL thread is slow to stop");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    // ---- GL thread ---------------------------------------------------------------------------------------------

    private void save() {
        prefs.edit().putInt("mood", scene.mood()).apply();
    }

    private void schedule() {
        gl.removeCallbacks(frame);
        if (visible && surface != null) gl.post(frame);
    }

    private void frame() {
        if (!visible || surface == null || !surface.isValid()) return;
        long start = SystemClock.uptimeMillis();
        long wait = FRAME_MS;
        try {
            if (eglSurface == EGL14.EGL_NO_SURFACE) open();
            if (start >= nextBrightness) {
                nextBrightness = start + 60_000;
                scene.setBrightness(brightness());
            }
            scene.draw(lastFrame == 0 ? 0f : (start - lastFrame) / 1000f);
            lastFrame = start;
            if (!EGL14.eglSwapBuffers(display, eglSurface)) throw new IllegalStateException(eglError("swap"));
            failures = 0;
            wait = Math.max(1, FRAME_MS - (SystemClock.uptimeMillis() - start));
        } catch (RuntimeException | OutOfMemoryError e) {
            Log.w(TAG, "Drawing failed, starting again", e);
            closeAll();
            wait = Math.min(MAX_RETRY_MS, RETRY_MS << Math.min(failures++, 5));
        }
        gl.postDelayed(frame, wait);
    }

    /** Full brightness by day; 30% dimmer at night, changing slowly between 18:00-19:00 and 6:00-7:00. */
    private static float brightness() {
        Calendar now = Calendar.getInstance();
        float hour = now.get(Calendar.HOUR_OF_DAY) + now.get(Calendar.MINUTE) / 60f;
        float day = Math.min(hour - 6f, 19f - hour);
        return .70f + .30f * Math.max(0f, Math.min(1f, day));
    }

    private void open() {
        if (eglContext == EGL14.EGL_NO_CONTEXT) {
            display = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
            int[] version = new int[2];
            if (!EGL14.eglInitialize(display, version, 0, version, 1)) throw new IllegalStateException(eglError("init"));
            eglContext = EGL14.eglCreateContext(display, config(), EGL14.EGL_NO_CONTEXT,
                    new int[]{EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE}, 0);
            if (eglContext == EGL14.EGL_NO_CONTEXT) throw new IllegalStateException(eglError("context"));
        }
        eglSurface = EGL14.eglCreateWindowSurface(display, config(), surface, new int[]{EGL14.EGL_NONE}, 0);
        if (eglSurface == EGL14.EGL_NO_SURFACE) throw new IllegalStateException(eglError("surface"));
        if (!EGL14.eglMakeCurrent(display, eglSurface, eglSurface, eglContext)) {
            throw new IllegalStateException(eglError("current"));
        }
        if (scene == null) {
            Scene fresh = new Scene(loader);
            fresh.load();
            fresh.setMood(prefs.getInt("mood", 0));
            scene = resized(fresh);
        } else {
            scene = resized(scene);
        }
        nextBrightness = 0;
    }

    private Scene resized(Scene s) {
        s.resize(width, height);
        return s;
    }

    private EGLConfig config() {
        int[] want = {EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_WINDOW_BIT,
                EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_NONE};
        EGLConfig[] found = new EGLConfig[1];
        int[] count = new int[1];
        if (!EGL14.eglChooseConfig(display, want, 0, found, 0, 1, count, 0) || count[0] == 0) {
            throw new IllegalStateException(eglError("config"));
        }
        return found[0];
    }

    private void closeSurface() {
        if (eglSurface == EGL14.EGL_NO_SURFACE) return;
        EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
        EGL14.eglDestroySurface(display, eglSurface);
        eglSurface = EGL14.EGL_NO_SURFACE;
    }

    private void closeAll() {
        closeSurface();
        scene = null;
        if (eglContext != EGL14.EGL_NO_CONTEXT) EGL14.eglDestroyContext(display, eglContext);
        eglContext = EGL14.EGL_NO_CONTEXT;
        EGL14.eglReleaseThread();       // no eglTerminate: the display is shared with the rest of the process
    }

    private static String eglError(String step) {
        return "EGL " + step + " 0x" + Integer.toHexString(EGL14.eglGetError());
    }

    private final Scene.Loader loader = new Scene.Loader() {
        @Override
        public int texture(String name) {
            Bitmap image;
            try (InputStream in = context.getAssets().open(name)) {
                image = BitmapFactory.decodeStream(in);
            } catch (IOException e) {
                throw new IllegalStateException(name, e);
            }
            if (image == null) throw new IllegalStateException("cannot decode " + name);
            int[] id = new int[1];
            GLES20.glGenTextures(1, id, 0);
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, id[0]);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_LINEAR);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
            GLUtils.texImage2D(GLES20.GL_TEXTURE_2D, 0, image, 0);
            image.recycle();
            return id[0];
        }

        @Override
        public String text(String name) {
            try (InputStream in = context.getAssets().open(name)) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] part = new byte[4096];
                for (int n; (n = in.read(part)) > 0; ) out.write(part, 0, n);
                return out.toString("UTF-8");
            } catch (IOException e) {
                throw new IllegalStateException(name, e);
            }
        }
    };
}
