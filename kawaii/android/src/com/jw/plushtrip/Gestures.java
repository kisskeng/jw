package com.jw.plushtrip;

/** Turns raw touches into press, drag, tap and double-tap. Times are milliseconds, distances are pixels. */
final class Gestures {
    interface Listener {
        void press(float x, float y);

        void drag(float x, float y, float dx, float dy);

        void tap(float x, float y);

        void doubleTap(float x, float y);
    }

    private static final long TAP_MS = 350;
    private static final long DOUBLE_MS = 400;

    private final Listener listener;
    private final float slop;
    private boolean down;
    private boolean moved;
    private long downAt;
    private float downX, downY, lastX, lastY;
    private long tapAt = Long.MIN_VALUE / 2;
    private float tapX, tapY;

    Gestures(Listener listener, float slop) {
        this.listener = listener;
        this.slop = slop;
    }

    void down(long now, float x, float y) {
        down = true;
        moved = false;
        downAt = now;
        downX = lastX = x;
        downY = lastY = y;
        listener.press(x, y);
    }

    void move(float x, float y) {
        if (!down) return;
        if (!moved && far(x, y, downX, downY, slop)) moved = true;
        if (moved) {
            listener.drag(x, y, x - lastX, y - lastY);
            lastX = x;
            lastY = y;
        }
    }

    void up(long now, float x, float y) {
        boolean tap = down && !moved && now - downAt <= TAP_MS && !far(x, y, downX, downY, slop);
        down = false;
        if (!tap) return;
        if (now - tapAt <= DOUBLE_MS && !far(x, y, tapX, tapY, slop * 4)) {
            tapAt = Long.MIN_VALUE / 2;       // a third tap starts again
            listener.doubleTap(x, y);
        } else {
            tapAt = now;
            tapX = x;
            tapY = y;
            listener.tap(x, y);
        }
    }

    void cancel() {
        down = false;
    }

    private static boolean far(float x, float y, float x2, float y2, float limit) {
        return Math.hypot(x - x2, y - y2) > limit;
    }
}
