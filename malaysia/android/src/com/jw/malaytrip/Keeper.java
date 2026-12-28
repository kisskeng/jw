package com.jw.malaytrip;

import android.app.WallpaperInfo;
import android.app.WallpaperManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import java.io.IOException;
import java.io.InputStream;

/**
 * Android itself keeps the chosen live wallpaper when the car is switched off and on. This is the spare wheel:
 * if the car's firmware has thrown it out during a restart, a still picture of the same place is set instead.
 * An app may not start a live wallpaper by itself, so the owner has to tap "Set as wallpaper" once more.
 * A wallpaper that the owner has chosen instead of this one is left alone.
 */
public final class Keeper extends BroadcastReceiver {
    private static final String TAG = "MalaysiaTrip";
    private static final String ACTIVE = "active";      // this is the wallpaper the owner chose last
    private static final long SETTLE_MS = 6000;

    static void started(Context context) {
        prefs(context).edit().putBoolean(ACTIVE, true).apply();
    }

    /** The wallpaper was stopped while the system runs on: has the owner chosen another one? */
    static void stopped(Context context) {
        Context app = context.getApplicationContext();
        forgetIfReplaced(app);
        new Handler(Looper.getMainLooper()).postDelayed(() -> forgetIfReplaced(app), 3000);
    }

    private static void forgetIfReplaced(Context context) {
        if (!running(context)) prefs(context).edit().putBoolean(ACTIVE, false).commit();
    }

    static boolean running(Context context) {
        WallpaperInfo info = WallpaperManager.getInstance(context).getWallpaperInfo();
        return info != null && info.getPackageName().equals(context.getPackageName());
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        if (!Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) return;
        if (!prefs(context).getBoolean(ACTIVE, false) || running(context)) return;
        PendingResult pending = goAsync();
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            if (running(context) || !prefs(context).getBoolean(ACTIVE, false)) {
                pending.finish();
                return;
            }
            new Thread(() -> {
                try {
                    still(context);
                } finally {
                    pending.finish();
                }
            }).start();
        }, SETTLE_MS);
    }

    private static void still(Context context) {
        try (InputStream in = context.getAssets().open("still_" + prefs(context).getInt(Renderer.PLACE, 0) + ".webp")) {
            Bitmap picture = BitmapFactory.decodeStream(in);
            WallpaperManager.getInstance(context).setBitmap(picture, null, true, WallpaperManager.FLAG_SYSTEM);
            prefs(context).edit().putBoolean(ACTIVE, false).commit();     // once only: what the owner chooses next stays
            Log.i(TAG, "The live wallpaper was removed during the restart; a still picture is shown");
        } catch (IOException | RuntimeException e) {
            Log.w(TAG, "still picture", e);
        }
    }

    private static SharedPreferences prefs(Context context) {
        return context.createDeviceProtectedStorageContext().getSharedPreferences(Renderer.PREFS, Context.MODE_PRIVATE);
    }
}
