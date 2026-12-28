package com.jw.malaytrip;

/** Turns GPS speeds into "moving", "parked" or "unknown". Has no Android calls, so it can be tested anywhere. */
final class Motion {
    private static final float START = 6f, STOP = 3f;        // km/h
    private static final long STOPPED_MS = 4000;             // must stand still this long to count as parked
    private static final long LOST_MS = 60_000;              // in a tunnel the last state is kept this long

    private float kmh = -1f;
    private boolean moving;
    private long slowSince = -1;
    private long last = -1;
    private float bearing = Float.NaN;
    private float right;
    private float forward;

    void fix(long now, float metresPerSecond, float newBearing) {
        float speed = metresPerSecond * 3.6f;
        float seconds = (now - last) / 1000f;
        if (last >= 0 && seconds > .2f && seconds < 4f) {
            forward = (speed - kmh) / 3.6f / seconds;
            float turn = Float.isNaN(newBearing) || Float.isNaN(bearing) ? 0f : (newBearing - bearing + 540f) % 360f - 180f;
            right = speed < STOP ? 0f : (float) Math.toRadians(turn) / seconds * metresPerSecond;
        } else {
            forward = right = 0f;
        }
        bearing = newBearing;
        kmh = speed;
        if (speed > START) {
            moving = true;
        }
        if (speed >= STOP) {
            slowSince = -1;
        } else if (slowSince < 0) {
            slowSince = now;
        }
        if (slowSince >= 0 && now - slowSince >= STOPPED_MS) moving = false;
        last = now;
    }

    /** GPS may go quiet: first drop the acceleration, later everything. */
    void age(long now) {
        if (last < 0) return;
        if (now - last > 3000) forward = right = 0f;
        if (now - last > LOST_MS) forget();
    }

    void forget() {
        kmh = -1f;
        moving = false;
        slowSince = last = -1;
        bearing = Float.NaN;
        forward = right = 0f;
    }

    /** -1 when unknown. */
    float kmh() {
        return kmh;
    }

    boolean moving() {
        return moving;
    }

    float right() {
        return right;
    }

    float forward() {
        return forward;
    }
}
