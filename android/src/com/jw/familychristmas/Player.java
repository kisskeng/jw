package com.jw.familychristmas;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Surface;

/**
 * Plays the costume loops on a Surface. idle_N loops; change_N is the one-shot clip that
 * ends on the first frame of the next costume. Used by both the wallpaper and the app preview.
 * All calls must be made on the main thread.
 */
final class Player {
    private static final String TAG = "FamilyChristmas";
    private static final String KEY = "costume";
    static final int COSTUMES = 4;
    private static final long AUTO_CHANGE_MS = 30_000;
    private static final int MAX_RETRIES = 5;

    private final Context context;
    private final boolean remember;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable autoChange = this::change;
    private final Runnable retry = this::playIdle;

    private Surface surface;
    private boolean portrait;
    private MediaPlayer player;
    private boolean changing;
    private int costume;
    private int errors;

    Player(Context context, boolean remember) {
        this.context = context;
        this.remember = remember;
        costume = Math.floorMod(prefs(context).getInt(KEY, 1), COSTUMES);
    }

    /** Device-protected storage: readable before the first unlock, when the wallpaper starts. */
    private static SharedPreferences prefs(Context c) {
        return c.createDeviceProtectedStorageContext()
                .getSharedPreferences("wallpaper", Context.MODE_PRIVATE);
    }

    /** Starts (or restarts) playback. Does nothing if this surface and orientation already play. */
    void start(Surface s, boolean isPortrait) {
        if (player != null && s == surface && isPortrait == portrait) return;
        surface = s;
        portrait = isPortrait;
        errors = 0;
        playIdle();
    }

    /** Releases the decoder. The car needs it for the cameras and for video apps. */
    void stop() {
        handler.removeCallbacksAndMessages(null);
        changing = false;
        release();
        surface = null;
    }

    /** Plays the costume change, then the next costume's loop. Ignored while one is running. */
    void change() {
        if (surface == null || changing) return;
        changing = true;
        String clip = "change_" + costume;
        costume = (costume + 1) % COSTUMES;
        if (remember) prefs(context).edit().putInt(KEY, costume).apply();
        play(clip, false);
    }

    private void playIdle() {
        changing = false;
        play("idle_" + costume, true);
    }

    private void play(String clip, boolean loop) {
        handler.removeCallbacksAndMessages(null);
        release();
        if (surface == null || !surface.isValid()) return;
        String file = clip + (portrait ? "_port.mp4" : "_land.mp4");
        MediaPlayer p = new MediaPlayer();
        player = p;
        try (AssetFileDescriptor fd = context.getAssets().openFd(file)) {
            p.setDataSource(fd.getFileDescriptor(), fd.getStartOffset(), fd.getLength());
            p.setSurface(surface);
            p.setVolume(0f, 0f);
            p.setLooping(loop);
            p.setOnPreparedListener(mp -> {
                if (player != mp) return;
                mp.setVideoScalingMode(MediaPlayer.VIDEO_SCALING_MODE_SCALE_TO_FIT_WITH_CROPPING);
                mp.start();
                errors = 0;
                if (loop) handler.postDelayed(autoChange, AUTO_CHANGE_MS);
            });
            p.setOnCompletionListener(mp -> {
                if (player == mp && !loop) playIdle();
            });
            p.setOnErrorListener((mp, what, extra) -> {
                Log.e(TAG, "player error " + what + "/" + extra + " in " + file);
                if (player == mp) recover();
                return true;
            });
            p.prepareAsync();
        } catch (Exception e) {
            Log.e(TAG, "cannot play " + file, e);
            recover();
        }
    }

    /** The decoder can be taken away at any time: back off and retry, never crash. */
    private void recover() {
        release();
        if (++errors <= MAX_RETRIES) handler.postDelayed(retry, 1000L * errors);
    }

    private void release() {
        MediaPlayer p = player;
        player = null;
        if (p != null) p.release();
    }
}
