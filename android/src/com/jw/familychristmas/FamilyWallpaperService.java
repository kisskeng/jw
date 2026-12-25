package com.jw.familychristmas;

import android.service.wallpaper.WallpaperService;
import android.view.MotionEvent;
import android.view.SurfaceHolder;

public final class FamilyWallpaperService extends WallpaperService {
    private static final long DOUBLE_TAP_MS = 350;
    private static final float DOUBLE_TAP_PX = 100f;

    @Override
    public Engine onCreateEngine() {
        return new FamilyEngine();
    }

    private final class FamilyEngine extends Engine {
        private Player player;
        private boolean surfaceReady;
        private boolean portrait;
        private long lastTap;
        private float lastX;
        private float lastY;

        @Override
        public void onCreate(SurfaceHolder holder) {
            super.onCreate(holder);
            setTouchEventsEnabled(true);
            player = new Player(FamilyWallpaperService.this, !isPreview());
        }

        @Override
        public void onSurfaceChanged(SurfaceHolder holder, int format, int width, int height) {
            super.onSurfaceChanged(holder, format, width, height);
            surfaceReady = true;
            portrait = height > width;
            if (isVisible()) player.start(holder.getSurface(), portrait);
        }

        @Override
        public void onVisibilityChanged(boolean visible) {
            super.onVisibilityChanged(visible);
            if (!visible) player.stop();
            else if (surfaceReady) player.start(getSurfaceHolder().getSurface(), portrait);
        }

        @Override
        public void onSurfaceDestroyed(SurfaceHolder holder) {
            surfaceReady = false;
            player.stop();
            super.onSurfaceDestroyed(holder);
        }

        @Override
        public void onDestroy() {
            player.stop();
            super.onDestroy();
        }

        @Override
        public void onTouchEvent(MotionEvent e) {
            super.onTouchEvent(e);
            if (e.getActionMasked() != MotionEvent.ACTION_DOWN) return;
            boolean second = e.getEventTime() - lastTap <= DOUBLE_TAP_MS
                    && Math.hypot(e.getX() - lastX, e.getY() - lastY) < DOUBLE_TAP_PX;
            lastTap = second ? 0 : e.getEventTime();
            lastX = e.getX();
            lastY = e.getY();
            if (second) player.change();
        }
    }
}
