package com.jw.snowglobe;

import android.service.wallpaper.WallpaperService;
import android.view.MotionEvent;
import android.view.SurfaceHolder;

/** The live wallpaper itself. */
public final class GlobeWallpaperService extends WallpaperService {
    @Override
    public Engine onCreateEngine() {
        return new GlobeEngine();
    }

    private final class GlobeEngine extends Engine {
        private Renderer renderer;

        @Override
        public void onCreate(SurfaceHolder holder) {
            super.onCreate(holder);
            renderer = new Renderer(GlobeWallpaperService.this);
            setTouchEventsEnabled(true);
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
            super.onDestroy();
        }
    }
}
