package com.jw.blockarena;

import android.content.Context;
import android.content.SharedPreferences;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.SystemClock;
import android.util.Log;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.ViewConfiguration;
import java.util.Calendar;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Draws a {@link Scene} on a surface from its own thread, at 30 frames a second and only while visible.
 * Public methods are called on the main thread. If the GL driver fails, everything is rebuilt after a pause.
 */
final class Renderer implements Gestures.Listener {
    private static final String TAG = "BlockArena";
    private static final long FRAME_MS = 33;
    private static final long RETRY_MS = 1000;
    private static final int MAX_RETRY_MS = 30_000;
    private static final int SLOW_MS = 45;            // average time of a frame that is too slow for smooth edges
    private static final int SLOW_FRAMES = 300;       // this many in a row
    private static final long BOOT_MS = 3 * 60_000;   // everything is slow while the car starts: no judgement yet
    static final String PREFS = "arena";
    static final String THEME = "theme";
    private static final String PLAIN = "plain";      // this screen's GPU has shown that it is too slow for smooth edges

    private final Context context;
    private final SharedPreferences prefs;
    private final HandlerThread thread = new HandlerThread("arena-gl");
    private final Handler gl;
    private final Gestures gestures;
    private final Runnable frame = this::frame;
    private final Textures textures;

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
    private float average = FRAME_MS;
    private int slow;
    private int failures;
    private Calendar clock = Calendar.getInstance();

    Renderer(Context context) {
        // Device-protected storage: readable straight after a restart, before any unlock.
        this.context = context.createDeviceProtectedStorageContext();
        prefs = this.context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        thread.start();
        gl = new Handler(thread.getLooper());
        textures = new Textures(this.context);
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
            if (value) {
                if (scene != null) {
                    scene.wake();
                    scene.show(prefs.getInt(THEME, scene.theme()));           // may have been changed in the app
                }
            }
            schedule();
        });
    }

    void release() {
        waitFor(() -> {
            gl.removeCallbacks(frame);
            surface = null;
            closeAll();
            textures.close();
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

    void nextTheme() {
        onScene(() -> {
            scene.nextTheme();
            save();
        });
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
            scene.doubleTap();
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
        prefs.edit().putInt(THEME, scene.theme()).apply();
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
            scene.setBrightness(brightness());
            scene.draw(lastFrame == 0 ? 0f : (start - lastFrame) / 1000f);
            lastFrame = start;
            if (!EGL14.eglSwapBuffers(display, eglSurface)) throw new IllegalStateException(eglError("swap"));
            failures = 0;
            long took = SystemClock.uptimeMillis() - start;
            wait = Math.max(1, FRAME_MS - took);
            watchSpeed(took);
        } catch (RuntimeException | OutOfMemoryError e) {
            Log.w(TAG, "Drawing failed, starting again", e);
            closeAll();
            wait = Math.min(MAX_RETRY_MS, RETRY_MS << Math.min(failures++, 5));
        }
        gl.postDelayed(frame, wait);
    }

    /** Smooth edges cost time. A GPU that cannot keep up does without them from then on. */
    private void watchSpeed(long took) {
        average += (took - average) * .04f;
        slow = average < SLOW_MS ? 0 : slow + 1;
        if (slow < SLOW_FRAMES || SystemClock.elapsedRealtime() < BOOT_MS || prefs.getBoolean(PLAIN, false)) return;
        Log.i(TAG, "Slow GPU, " + average + " ms a frame: drawing without smooth edges");
        prefs.edit().putBoolean(PLAIN, true).apply();
        closeAll();
    }

    /** Full by day, 30 % darker at night, with an hour in between. */
    private float brightness() {
        clock.setTimeInMillis(System.currentTimeMillis());
        float h = clock.get(Calendar.HOUR_OF_DAY) + clock.get(Calendar.MINUTE) / 60f;
        float day = Math.max(0, Math.min(1, Math.min(h - 5.5f, 19f - h)));
        return .70f + .30f * day;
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
            Scene fresh = new Scene(textures);
            fresh.setTheme(prefs.getInt(THEME, 0));
            fresh.load();
            scene = resized(fresh);
        } else {
            scene = resized(scene);
        }
        clock = Calendar.getInstance();                 // also picks up a changed time zone
    }

    private Scene resized(Scene s) {
        s.resize(width, height);
        return s;
    }

    /** The best the GPU offers: smooth edges and a fine depth buffer first. */
    private EGLConfig config() {
        EGLConfig[] found = new EGLConfig[1];
        int[] count = new int[1];
        for (int samples = prefs.getBoolean(PLAIN, false) ? 0 : 4; samples >= 0; samples -= 4) {
            for (int depth = 24; depth >= 16; depth -= 8) {
                int[] want = {EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_WINDOW_BIT,
                        EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_DEPTH_SIZE, depth,
                        EGL14.EGL_SAMPLE_BUFFERS, samples > 0 ? 1 : 0, EGL14.EGL_SAMPLES, samples, EGL14.EGL_NONE};
                if (EGL14.eglChooseConfig(display, want, 0, found, 0, 1, count, 0) && count[0] > 0) return found[0];
            }
        }
        throw new IllegalStateException(eglError("config"));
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
        slow = 0;
        average = FRAME_MS;
        textures.dropAll();
        if (eglContext != EGL14.EGL_NO_CONTEXT) EGL14.eglDestroyContext(display, eglContext);
        eglContext = EGL14.EGL_NO_CONTEXT;
        EGL14.eglReleaseThread();       // no eglTerminate: the display is shared with the rest of the process
    }

    private static String eglError(String step) {
        return "EGL " + step + " 0x" + Integer.toHexString(EGL14.eglGetError());
    }
}
