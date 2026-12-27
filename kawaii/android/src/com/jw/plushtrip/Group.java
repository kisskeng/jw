package com.jw.plushtrip;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * A picture of one or more friends that is alive: they breathe, nod, blink, hop and smile.
 * The picture is a fine net; every person pulls the part of the net around them. No picture is cut apart.
 */
final class Group {
    static final class Face {
        String who;
        float cx, cy, size;                 // middle and height of the face, in pixels of the picture
        float px, py, pw, ph;               // where the eye patches belong
        float bx, by, jx, jy, sw, sh;       // blink and smile patches in the eye sheet and their size there
        float up, speed;                    // a hop
        float nod, nodSpeed, nodTarget;     // head turned to one side
        float blink = 1f, wait, joy;        // seconds
        float phase;
    }

    private static final int NX = 20, NY = 24;

    final String file;
    String pose = "";                      // tells which arms are up
    final float width, height;
    final List<Face> faces = new ArrayList<>();
    float x, foot, scale = 1f;              // middle and bottom on the screen
    float down, downSpeed;                  // 0 = standing there, 1 = below the icing
    float turn;                             // the whole picture, radians
    private final float[] net = new float[(NX + 1) * (NY + 1) * 2];
    private final float[] out = new float[2];
    private final Random random;
    private double clock;
    private float life = 1f;

    Group(String file, float width, float height, Random random) {
        this.file = file;
        this.width = width;
        this.height = height;
        this.random = random;
    }

    void step(float dt, float lively) {
        clock += dt;
        life += (lively - life) * Math.min(1f, dt * 2);
        for (Face f : faces) {
            f.speed += (-f.up * 210f - f.speed * 9f) * dt;
            f.up += f.speed * dt;
            f.nodSpeed += ((f.nodTarget - f.nod) * 38f - f.nodSpeed * 8f) * dt;
            f.nod += f.nodSpeed * dt;
            f.joy = Math.max(0f, f.joy - dt);
            f.blink += dt;
            f.wait -= dt;
            if (f.wait > 0) continue;
            if (random.nextInt(3) > 0) f.blink = 0f;
            if (random.nextInt(3) == 0) f.nodTarget = (random.nextFloat() * 2 - 1) * .085f * (.4f + .6f * lively);
            f.wait = 1.1f + 2.6f * random.nextFloat();
        }
    }

    void hop(Face f, float power) {
        f.speed = -Math.abs(power) * 7.5f;
        f.joy = 1.9f;
        f.nodSpeed += (random.nextFloat() * 2 - 1) * 1.6f;
    }

    /** The person at this point of the screen, or null. */
    Face at(float sx, float sy) {
        if (down > .3f) return null;
        float px = (sx - x) / scale + width / 2, py = height - (foot - sy) / scale;
        if (px < 0 || px > width || py < 0 || py > height) return null;
        Face best = null;
        float close = Float.MAX_VALUE;
        for (Face f : faces) {
            float dx = (px - f.cx) / f.size, dy = (py - f.cy) / f.size;
            float d = dx * dx + (dy < 0 ? dy * dy : dy * dy * .06f);
            if (d < close && dy > -1.4f && Math.abs(dx) < 2.4f) {
                close = d;
                best = f;
            }
        }
        return best;
    }

    float screenX(Face f) {
        warp(f.cx, f.cy);
        return out[0];
    }

    float screenY(Face f) {
        warp(f.cx, f.cy);
        return out[1];
    }

    /** Where a pixel of the picture is on the screen now; the result is in out. */
    private void warp(float px, float py) {
        float sum = .06f, dx = 0, dy = 0;
        for (Face f : faces) {
            float ex = (px - f.cx) / f.size, ey = (py - f.cy) / f.size;
            float near = (float) Math.exp(-(ex * ex + ey * ey) * .85f);                    // 1 at the face
            float body = (float) Math.exp(-ex * ex * .7f) * clamp((ey + 1.5f) * 1.4f);      // the column below it
            float w = body * .30f + near * 4f;
            float legs = ey <= .6f ? 1f : clamp((height - py) / (height - f.cy - .6f * f.size));
            float angle = f.nod + .012f * life * (float) Math.sin(clock * 1.3 + f.phase);
            float ry = py - (f.cy + .8f * f.size), rx = px - f.cx;                         // around the neck
            dx += w * (-ry * angle * near * 1.25f + legs * legs * 2.6f * life * (float) Math.sin(clock * .8 + f.phase));
            dy += w * (rx * angle * near * 1.25f + f.up * legs);
            sum += w;
        }
        float ax = 0, ay = 0;
        boolean left = pose.equals("cheer") || pose.equals("dance"), right = pose.equals("cheer") || pose.equals("wave");
        if (left || right) {                                                                // raised arms wave from the shoulder
            Face f = faces.get(0);
            float sx = right && px > width * .5f ? width * .66f : width * .34f, sy = height * .70f;
            float w = px > width * .5f ? right ? smooth((px - width * .74f) / (width * .14f)) : 0 : left ? smooth((width * .26f - px) / (width * .14f)) : 0;
            w *= smooth((py - height * .36f) / (height * .10f)) * smooth((height * .80f - py) / (height * .12f));
            float swing = w * (.035f + .10f * clamp(f.joy)) * life * (float) Math.sin(clock * (3.2 + (f.joy > 0 ? 5 : 0)) + f.phase);
            ax = -(py - sy) * swing;
            ay = (px - sx) * swing;
        }
        dx += ax * sum;
        dy += ay * sum;
        float high = (height - py) / height;
        float qx = (px + dx / sum - width / 2) * scale;
        float qy = (py + dy / sum - height + high * 3.2f * life * (float) Math.sin(clock * 1.7)) * scale;
        float c = (float) Math.cos(turn), s = (float) Math.sin(turn);
        out[0] = x + qx * c - qy * s;
        out[1] = foot + qx * s + qy * c + down * height * scale * 1.06f;
    }

    void draw(Draw d, int texture, int eyes, float eyesW, float eyesH, float r, float g, float b) {
        if (down >= 1f || texture == 0) return;
        for (int j = 0, o = 0; j <= NY; j++) {
            for (int i = 0; i <= NX; i++) {
                warp(width * i / NX, height * j / NY);
                net[o++] = out[0];
                net[o++] = out[1];
            }
        }
        d.use(texture, r, g, b, 1f);
        d.start();
        for (int j = 0; j < NY; j++) {
            for (int i = 0; i <= NX; i++) {
                int a = (j * (NX + 1) + i) * 2, e = a + (NX + 1) * 2;
                float u = (float) i / NX;
                if (i == 0 && j > 0) d.put(net[a], net[a + 1], u, (float) j / NY);
                d.put(net[a], net[a + 1], u, (float) j / NY);
                d.put(net[e], net[e + 1], u, (float) (j + 1) / NY);
                if (i == NX && j < NY - 1) d.put(net[e], net[e + 1], u, (float) (j + 1) / NY);
            }
        }
        d.strip(d.picture);
        if (eyes == 0) return;
        for (Face f : faces) {
            float shut = clamp(1.6f - Math.abs(f.blink - .09f) / .055f), joy = clamp(f.joy * 6f);
            if (joy > 0) patch(d, f, f.jx, f.jy, eyes, eyesW, eyesH, r, g, b, joy);
            else if (shut > 0) patch(d, f, f.bx, f.by, eyes, eyesW, eyesH, r, g, b, shut);
        }
    }

    private void patch(Draw d, Face f, float sx, float sy, int eyes, float w, float h, float r, float g, float b, float alpha) {
        d.use(eyes, r, g, b, alpha);
        d.start();
        int nx = 5, ny = 3;
        for (int j = 0; j < ny; j++) {
            for (int i = 0; i <= nx; i++) {
                for (int e = 0; e < 2; e++) {
                    float u = (float) i / nx, v = (float) (j + e) / ny;
                    warp(f.px + u * f.pw, f.py + v * f.ph);
                    d.put(out[0], out[1], (sx + u * f.sw) / w, (sy + v * f.sh) / h);
                    if (i == 0 && e == 0 && j > 0 || i == nx && e == 1 && j < ny - 1) {
                        d.put(out[0], out[1], (sx + u * f.sw) / w, (sy + v * f.sh) / h);
                    }
                }
            }
        }
        d.strip(d.picture);
    }

    private static float smooth(float v) {
        v = clamp(v);
        return v * v * (3 - 2 * v);
    }

    private static float clamp(float v) {
        return Math.max(0f, Math.min(1f, v));
    }
}
