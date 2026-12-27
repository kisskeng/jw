package com.jw.blockarena;

import android.opengl.GLES20;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.Random;

/** Quads (beams, rings, glows, comic words, clouds) and particles, collected each frame and drawn in batches. */
final class Effects {
    static final int PICTURE = 0, BEAM = 1, RING = 2, GLOW = 3, SHADOW = 4, CLOUD = 5, SHAFT = 6;
    static final int DUST = 0, STAR = 1, BLOCK = 2, CONFETTI = 3, SHARD = 4;
    private static final int QUADS = 220, PARTICLES = 420, POINTS = 620, FIELDS = 14;

    private final Random random = new Random(5);
    private final FloatBuffer quads = floats(QUADS * 6 * 10);
    private final FloatBuffer points = floats(POINTS * 9);
    private final float[] p = new float[PARTICLES * FIELDS];    // x y z vx vy vz life span size kind r g b weight
    private int next;
    private int pointCount;
    private Program quad, point;
    private int quadBuffer, pointBuffer;

    void load() {
        quad = new Program(Shaders.QUAD_VS, Shaders.QUAD_FS, "aPos:3", "aUv:3", "aColour:4");
        point = new Program(Shaders.POINT_VS, Shaders.POINT_FS, "aPoint:4", "aKind:1", "aColour:4");
        int[] id = new int[2];
        GLES20.glGenBuffers(2, id, 0);
        quadBuffer = id[0];
        pointBuffer = id[1];
    }

    // ---- quads: corners from a centre and two half axes; colour premultiplied, a = 0 adds light -----------------

    void quad(int mode, float[] c, float[] u, float[] v, float r, float g, float b, float a) {
        quad(mode, c, u, v, -1, -1, 1, 1, r, g, b, a);
    }

    void picture(int mode, int cell, float[] c, float[] u, float[] v, float r, float g, float b, float a) {
        float x = cell % 2 * .5f, y = cell / 2 / 6f;
        quad(mode, c, u, v, x + .002f, y + 1 / 6f - .002f, x + .498f, y + .002f, r, g, b, a);
    }

    private void quad(int mode, float[] c, float[] u, float[] v, float u0, float v0, float u1, float v1, float r, float g, float b, float a) {
        if (quads.remaining() < 60) return;
        for (int i = 0; i < 6; i++) {
            int k = i < 3 ? i : i == 3 ? 2 : i == 4 ? 1 : 3;
            float s = (k & 1) == 0 ? -1 : 1, t = k < 2 ? -1 : 1;
            for (int j = 0; j < 3; j++) quads.put(c[j] + u[j] * s + v[j] * t);
            quads.put(s < 0 ? u0 : u1).put(t < 0 ? v0 : v1).put(mode).put(r).put(g).put(b).put(a);
        }
    }

    /** A strip of light from a to b that always shows its broad side to the eye. */
    void beam(int mode, float[] eye, float[] a, float[] b, float half, float r, float g, float bl) {
        float dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
        float ex = eye[0] - (a[0] + b[0]) / 2, ey = eye[1] - (a[1] + b[1]) / 2, ez = eye[2] - (a[2] + b[2]) / 2;
        float sx = dy * ez - dz * ey, sy = dz * ex - dx * ez, sz = dx * ey - dy * ex;
        float n = half / Math.max(1e-5f, (float) Math.sqrt(sx * sx + sy * sy + sz * sz));
        float[] side = {sx * n, sy * n, sz * n};
        float[] c = {(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2}, v = {dx / 2, dy / 2, dz / 2};
        quad(mode, c, side, v, -1, 0, 1, 1, r, g, bl, 0);
    }

    void flushQuads(float[] view, float dim) {
        int n = quads.position() / 10;
        if (n == 0) return;
        quads.flip();
        quad.use(quadBuffer);
        GLES20.glBufferData(GLES20.GL_ARRAY_BUFFER, n * 40, quads, GLES20.GL_STREAM_DRAW);
        quad.matrix("uView", view);
        quad.set("uDim", dim);
        quad.unit("uArt", 0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, n);
        quads.clear();
    }

    // ---- particles ---------------------------------------------------------------------------------------------

    void emit(float x, float y, float z, float vx, float vy, float vz, float life, float size, int kind, float r, float g, float b, float weight) {
        int o = next * FIELDS;
        next = (next + 1) % PARTICLES;
        float[] v = {x, y, z, vx, vy, vz, life, life, size, kind + random.nextFloat() * .99f, r, g, b, weight};
        System.arraycopy(v, 0, p, o, FIELDS);
    }

    /** A ball of particles thrown from one place. */
    void burst(float[] at, int count, float speed, float life, float size, int kind, float[] colours, int first, float weight) {
        for (int i = 0; i < count; i++) {
            float a = random.nextFloat() * 6.28f, h = random.nextFloat() * 2 - 1, s = (float) Math.sqrt(1 - h * h), v = speed * (.35f + .65f * random.nextFloat());
            int c = first + (kind == CONFETTI ? random.nextInt(3) * 3 : 0);
            emit(at[0], at[1], at[2], s * (float) Math.cos(a) * v, h * v + speed * .3f, s * (float) Math.sin(a) * v, life * (.6f + .4f * random.nextFloat()),
                    size * (.6f + .7f * random.nextFloat()), kind, colours[c], colours[c + 1], colours[c + 2], weight);
        }
    }

    void step(float dt) {
        float drag = Math.max(0, 1 - dt * 1.4f);
        for (int o = 0; o < p.length; o += FIELDS) {
            if (p[o + 6] <= 0) continue;
            p[o + 6] -= dt;
            p[o + 4] -= p[o + 13] * dt;
            for (int k = 0; k < 3; k++) {
                p[o + 3 + k] *= drag;
                p[o + k] += p[o + 3 + k] * dt;
            }
            if (p[o + 13] > 2 && p[o + 1] < .06f) {
                p[o + 1] = .06f;
                p[o + 4] *= -.4f;
            }
        }
    }

    void collect(float[] camera) {
        for (int o = 0; o < p.length; o += FIELDS) {
            if (p[o + 6] <= 0) continue;
            float f = p[o + 6] / p[o + 7], a = Math.min(1, f * 2.5f), kind = p[o + 9];
            boolean solid = kind >= BLOCK;
            float turned = (float) Math.floor(kind) + (kind + p[o + 6] * (solid ? .7f : .1f)) % 1f * .999f;
            point(p[o], p[o + 1], p[o + 2], p[o + 8] * (solid ? Math.min(1, f * 4) : .5f + .5f * f), turned, p[o + 10] * a, p[o + 11] * a, p[o + 12] * a, solid ? a : 0);
        }
    }

    void point(float x, float y, float z, float size, float kind, float r, float g, float b, float a) {
        if (points.remaining() < 9) return;
        points.put(x).put(y).put(z).put(size).put(kind).put(r).put(g).put(b).put(a);
        pointCount++;
    }

    void flushPoints(float[] view, float pixels, float dim) {
        if (pointCount > 0) {
            points.flip();
            point.use(pointBuffer);
            GLES20.glBufferData(GLES20.GL_ARRAY_BUFFER, pointCount * 36, points, GLES20.GL_STREAM_DRAW);
            point.matrix("uView", view);
            point.set("uPixels", pixels);
            point.set("uDim", dim);
            GLES20.glDrawArrays(GLES20.GL_POINTS, 0, pointCount);
        }
        pointCount = 0;
        points.clear();
    }

    private static FloatBuffer floats(int n) {
        return ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
    }
}
