package com.jw.malaytrip;

/** One of the family, drawn as a puppet: body, head (four faces) and a waving arm, from one sheet for each place. */
final class Person {
    static final float CELL = 340f, ARM = 260f, SHEET_W = 1360f, SHEET_H = 1620f;
    /** How high the neck is above the feet: dad, mum, son, girl. The same numbers as in art/people.py. */
    private static final float[] NECK = {176f, 170f, 150f, 142f};
    private static final int OPEN = 1, JOY = 2, BLINK = 3;

    final int who;
    final float phase;
    float hop, hopSpeed;           // sheet pixels above the ground
    float joy;                     // seconds of laughing left
    float board;                   // 0 = standing here, 1 = in the car
    float x, foot, scale = 1;      // on the screen, set by the scene
    private float wait, shut;

    Person(int who) {
        this.who = who;
        phase = who * 1.7f;
        wait = 1 + who;
    }

    void jump(float height) {
        if (hop < 4) hopSpeed = (float) Math.sqrt(2 * 1500 * height);
        joy = Math.max(joy, 1.6f);
    }

    void step(float dt) {
        joy = Math.max(0, joy - dt);
        if (hop > 0 || hopSpeed > 0) {
            hopSpeed -= 1500 * dt;
            hop += hopSpeed * dt;
            if (hop <= 0) {
                hop = 0;
                hopSpeed = hopSpeed < -260 ? -hopSpeed * .32f : 0;      // one small bounce
            }
        }
        shut -= dt;
        wait -= dt;
        if (wait < 0) {
            shut = .13f;
            wait = 2.2f + (who * 37 % 10) * .23f + phase % 1;
        }
    }

    boolean at(float px, float py) {
        return board <= 0 && Math.abs(px - x) < 135 * scale && py < foot + 20 * scale && py > foot - 400 * scale;
    }

    float headY() {
        return foot - (NECK[who] + 100 + hop) * scale;
    }

    void draw(Draw draw, int texture, float clock, float lively, float r, float g, float b) {
        if (board >= 1) return;
        float s = scale, y = foot - hop * s, sway = (float) Math.sin(clock * 1.5 + phase);
        float air = Math.min(1, hop / 60f), squash = 1 + .015f * sway * lively + .05f * air;
        draw.use(texture, r, g, b, 1);
        cell(draw, 0, CELL, 170, 330, x, y, s, squash, 0);
        int face = joy > 0 ? JOY : shut > 0 ? BLINK : OPEN;
        float neck = (NECK[who] - 6) * s * squash, tilt = (.035f * sway + (joy > 0 ? .05f * (float) Math.sin(clock * 9 + phase) : 0)) * lively;
        cell(draw, face, CELL, 170, 276, x, y - neck, s, 1, tilt);
        float wave = (joy > 0 ? .26f * (float) Math.sin(clock * 13 + phase) - .06f : .07f * (float) Math.sin(clock * 2.1 + phase)) * lively;
        cell(draw, 4, ARM, 170, 200, x + 38 * s, y - (NECK[who] - 24) * s * squash, s, 1, wave);
    }

    private void cell(Draw draw, int row, float high, float px, float py, float x, float y, float s, float tall, float angle) {
        float u = who * CELL / SHEET_W, v = row * CELL / SHEET_H;
        draw.turned(x - px * s, y - py * s * tall, CELL * s, high * s * tall, angle, x, y, u + .5f / SHEET_W, v + .5f / SHEET_H, u + (CELL - .5f) / SHEET_W, v + (high - .5f) / SHEET_H);
    }
}
