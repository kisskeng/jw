package com.jw.malaytrip;

import android.service.wallpaper.WallpaperService;
import android.view.MotionEvent;
import android.view.SurfaceHolder;

/** The live wallpaper itself. */
public final class TripWallpaperService extends WallpaperService {
    @Override
    public Engine onCreateEngine() {
        return new TripEngine();
    }

    private final class TripEngine extends Engine {
        private Renderer renderer;

        @Override
        public void onCreate(SurfaceHolder holder) {
            super.onCreate(holder);
            renderer = new Renderer(TripWallpaperService.this);
            setTouchEventsEnabled(true);
            if (!isPreview()) Keeper.started(TripWallpaperService.this);
        }

        @Override
        public void onSurfaceChanged(SurfaceHolder holder, int format, int width, int height) {
            renderer.surface(holder.getSurface(), width, height);
        }

        @Override
        public void onVisibilityChanged(boolean visible) {
            renderer.visible(visible);
        }

        @Override
        public void onTouchEvent(MotionEvent event) {
            renderer.touch(event);
        }

        @Override
        public void onSurfaceDestroyed(SurfaceHolder holder) {
            renderer.surfaceGone();
            super.onSurfaceDestroyed(holder);
        }

        @Override
        public void onDestroy() {
            renderer.release();
            if (!isPreview()) Keeper.stopped(TripWallpaperService.this);
            super.onDestroy();
        }
    }
}
