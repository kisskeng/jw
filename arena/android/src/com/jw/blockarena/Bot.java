package com.jw.blockarena;

import java.util.Random;

/** One block bot. It idles, waves, dances and hops; when it is hit it pops into its blocks and builds itself again. */
final class Bot {
    private static final float[][] PIVOT = {{0, .92f, 0}, {0, 1.24f, 0}, {-.42f, 1.18f, 0}, {.42f, 1.18f, 0}, {-.17f, .62f, 0}, {.17f, .62f, 0}};
    private static final float[][] CENTRE = {{0, .93f, 0}, {0, 1.6f, 0}, {-.43f, .9f, 0}, {.43f, .9f, 0}, {-.17f, .3f, 0}, {.17f, .3f, 0}};
    static final int HAPPY = 0, CALM = 1, BLINK = 2, WOW = 3, DIZZY = 4, STARS = 5, WINK = 6, GRIN = 7;
    private static final float APART = 1.5f, BUILD = .65f;

    final int kind;
    final float x, y, z, size;
    final float[] bones = new float[96];
    private final Random random;
    private final float phase;
    private final float[] offset = new float[18], speed = new float[18], spin = new float[6], angle = new float[6];
    private float turn, aim;                    // looks towards the player
    private float broken = -1;                  // seconds since it was hit, -1 when whole
    private float up, rise;
    private float dance, wave, wow, nextAct = 3;
    float flash;
    float squash;

    Bot(int kind, float x, float y, float z, float size, float turn, Random random) {
        this.kind = kind;
        this.x = x;
        this.y = y;
        this.z = z;
        this.size = size;
        this.random = random;
        this.turn = aim = turn;
        phase = kind * 1.7f;
        pose(0);
    }

    boolean whole() {
        return broken < 0;
    }

    float height() {
        return up;
    }

    /** Throws the blocks away from the shot. */
    void pop() {
        broken = 0;
        flash = .55f;
        for (int i = 0; i < 6; i++) {
            offset[i * 3] = offset[i * 3 + 1] = offset[i * 3 + 2] = angle[i] = 0;
            float a = random.nextFloat() * 6.28f, v = 1.2f + 1.6f * random.nextFloat();
            speed[i * 3] = CENTRE[i][0] * 3f + v * (float) Math.cos(a);
            speed[i * 3 + 1] = 3.4f + 2.4f * random.nextFloat() + (i == 1 ? 1.4f : 0);
            speed[i * 3 + 2] = v * (float) Math.sin(a) * .7f;
            spin[i] = (random.nextBoolean() ? 1 : -1) * (4 + 5 * random.nextFloat());
        }
    }

    void hop(float power) {
        if (up <= 0 && whole()) rise = 3.6f * (float) Math.sqrt(power);
    }

    void surprise() {
        wow = 1.1f;
    }

    void party(float seconds) {
        dance = seconds;
    }

    int face(double clock) {
        if (broken >= 0) return broken < APART + BUILD * .7f ? DIZZY : STARS;
        if (wow > 0) return WOW;
        if (dance > 0) return kind % 2 == 0 ? STARS : HAPPY;
        if (wave > 0) return kind == 1 ? WINK : HAPPY;
        if ((clock * .9 + phase) % 3.7 < .13) return BLINK;
        return kind == 2 ? GRIN : CALM;
    }

    /** Returns 1 when it lands and 2 when it has just been rebuilt. */
    int step(float dt, boolean lively, double clock) {
        int event = 0;
        flash = Math.max(0, flash - dt * 2.2f);
        squash -= squash * Math.min(1, dt * 9);
        dance = Math.max(0, dance - dt);
        wave = Math.max(0, wave - dt);
        wow = Math.max(0, wow - dt);
        if (rise != 0 || up > 0) {
            up += rise * dt;
            rise -= 11f * dt;
            if (up <= 0) {
                up = rise = 0;
                squash = .16f;
                event = 1;
                if (dance > .4f) hop(.35f);
            }
        }
        if (broken >= 0) {
            broken += dt;
            if (broken < APART) {
                for (int i = 0; i < 6; i++) {
                    speed[i * 3 + 1] -= 9.8f * dt;
                    for (int k = 0; k < 3; k++) offset[i * 3 + k] += speed[i * 3 + k] * dt;
                    angle[i] += spin[i] * dt;
                    float floor = .16f - CENTRE[i][1];
                    if (offset[i * 3 + 1] < floor) {
                        offset[i * 3 + 1] = floor;
                        speed[i * 3 + 1] *= -.38f;
                        speed[i * 3] *= .6f;
                        speed[i * 3 + 2] *= .6f;
                        spin[i] *= .5f;
                    }
                }
            } else if (broken > APART + BUILD) {
                broken = -1;
                wave = 1.4f;
                hop(.4f);
                event = 2;
            }
        } else if (lively && (nextAct -= dt) <= 0) {
            nextAct = 4 + 5 * random.nextFloat();
            int act = random.nextInt(4);
            if (act == 0) wave = 2f;
            else if (act == 1) hop(.5f);
            else if (act == 2) dance = 2.6f;
            aim = turn + (random.nextFloat() - .5f) * .7f;
        }
        pose(clock);
        return event;
    }

    private void pose(double clock) {
        float t = (float) (clock + phase), beat = dance > 0 ? Math.min(1, dance * 2) : 0;
        float breathe = .018f * (float) Math.sin(t * 2.1), look = .22f * (float) Math.sin(t * .47) + (aim - turn);
        float sway = beat * .22f * (float) Math.sin(t * 8), step = beat * .6f * (float) Math.sin(t * 8), air = Math.min(1, up * 2.2f);
        float[] base = M4.times(M4.move(x, y + up, z), M4.times(M4.turnY(turn + .3f * sway), M4.scale(size * (1 + squash * .6f), size * (1 - squash), size * (1 + squash * .6f))));
        float build = broken < APART ? 0 : smooth((broken - APART) / BUILD);
        for (int i = 0; i < 6; i++) {
            float rx = 0, rz = 0, ry = 0, dy = 0;
            if (i == 0) {
                rz = sway * .5f;
                dy = breathe;
            } else if (i == 1) {
                ry = look;
                rz = sway * .8f + .05f * (float) Math.sin(t * .8);
                dy = breathe * 1.5f;
            } else if (i == 2) {
                rx = .10f * (float) Math.sin(t * 1.6) + step;
                rz = -.10f - air * 1.9f - beat * 1.3f;
                dy = breathe;
            } else if (i == 3) {
                rx = -.10f * (float) Math.sin(t * 1.6) - step;
                rz = .10f + air * 1.9f + beat * 1.3f;
                if (wave > 0) rz = 2.5f + .35f * (float) Math.sin(t * 11);
                dy = breathe;
            } else {
                rx = (i == 4 ? 1 : -1) * (step * .7f + air * .45f);
            }
            float[] p = PIVOT[i], c = CENTRE[i];
            float[] m = M4.times(M4.move(p[0], p[1] + dy, p[2]), M4.times(M4.turnZ(rz), M4.times(M4.turnY(ry), M4.times(M4.turnX(rx), M4.move(-p[0], -p[1], -p[2])))));
            if (broken >= 0) {
                float k = 1 - build, a = angle[i] * k;
                float[] loose = M4.times(M4.move(c[0] + offset[i * 3] * k, c[1] + offset[i * 3 + 1] * k + .5f * (float) Math.sin(Math.PI * build), c[2] + offset[i * 3 + 2] * k),
                        M4.times(M4.turnY(a * .7f), M4.times(M4.turnX(a), M4.move(-c[0], -c[1], -c[2]))));
                m = loose;
            }
            System.arraycopy(M4.times(base, m), 0, bones, i * 16, 16);
        }
    }

    static float smooth(float t) {
        t = Math.max(0, Math.min(1, t));
        return t * t * (3 - 2 * t);
    }
}
