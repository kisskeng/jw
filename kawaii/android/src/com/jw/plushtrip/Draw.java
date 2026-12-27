package com.jw.plushtrip;

import android.opengl.GLES20;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/** The few drawing operations the scene needs: textured strips and points. */
final class Draw {
    final Program sky, picture, point;
    private final FloatBuffer mesh = floats(4 * 1400);
    private final FloatBuffer points = floats(8 * 900);
    private int count;
    private int width = 1, height = 1;
    private int atlas;

    Draw() {
        sky = new Program(Shaders.QUAD_VS, Shaders.SKY_FS);
        picture = new Program(Shaders.QUAD_VS, Shaders.PICTURE_FS);
        point = new Program(Shaders.POINT_VS, Shaders.POINT_FS);
    }

    void size(int w, int h) {
        width = w;
        height = h;
    }

    void atlas(int texture) {
        atlas = texture;
    }

    void begin() {
        GLES20.glViewport(0, 0, width, height);
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        GLES20.glEnable(GLES20.GL_BLEND);
        GLES20.glBlendFunc(GLES20.GL_ONE, GLES20.GL_ONE_MINUS_SRC_ALPHA);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
    }

    /** Selects a picture and its light. fog 0..1 mixes it with the haze colour. */
    void use(int texture, float r, float g, float b, float alpha) {
        GLES20.glUseProgram(picture.id);
        GLES20.glUniform2f(picture.at("uRes"), width, height);
        GLES20.glUniform1i(picture.at("uTex"), 0);
        GLES20.glUniform3f(picture.at("uTint"), r, g, b);
        GLES20.glUniform1f(picture.at("uAlpha"), alpha);
        GLES20.glUniform1f(picture.at("uAdd"), 0f);
        GLES20.glUniform1f(picture.at("uLamp"), 0f);
        GLES20.glUniform1f(picture.at("uFog"), 0f);
        GLES20.glUniform1f(picture.at("uSoft"), 0f);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, texture);
    }

    void fog(float r, float g, float b, float amount) {
        GLES20.glUniform3f(picture.at("uHaze"), r, g, b);
        GLES20.glUniform1f(picture.at("uFog"), amount);
    }

    void soft(float part) {
        GLES20.glUniform1f(picture.at("uSoft"), part);
    }

    /** The next pictures only add light. */
    void light() {
        GLES20.glUniform1f(picture.at("uAdd"), 1f);
    }

    /** The next picture is lamp light: warm where it shines, nothing where it is dark. */
    void lamp() {
        GLES20.glUniform1f(picture.at("uLamp"), 1f);
    }

    void quad(float x, float y, float w, float h) {
        quad(x, y, w, h, 0, 0, 1, 1);
    }

    void quad(float x, float y, float w, float h, float u0, float v0, float u1, float v1) {
        start();
        put(x, y, u0, v0);
        put(x, y + h, u0, v1);
        put(x + w, y, u1, v0);
        put(x + w, y + h, u1, v1);
        strip(picture);
    }

    /** A picture turned by angle around (px, py). */
    void turned(float x, float y, float w, float h, float angle, float px, float py) {
        turned(x, y, w, h, angle, px, py, 0, 0, 1, 1);
    }

    void turned(float x, float y, float w, float h, float angle, float px, float py, float u0, float v0, float u1, float v1) {
        float c = (float) Math.cos(angle), s = (float) Math.sin(angle);
        start();
        for (int i = 0; i < 4; i++) {
            float u = i >> 1, v = i & 1, dx = x + u * w - px, dy = y + v * h - py;
            put(px + dx * c - dy * s, py + dx * s + dy * c, u0 + (u1 - u0) * u, v0 + (v1 - v0) * v);
        }
        strip(picture);
    }

    void start() {
        mesh.clear();
    }

    void put(float x, float y, float u, float v) {
        mesh.put(x).put(y).put(u).put(v);
    }

    void strip(Program p) {
        int n = mesh.position() / 4;
        attribute(p.first, mesh, 0, 2, 16);
        attribute(p.second, mesh, 2, 2, 16);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, n);
    }

    /** Collects a point; see Shaders for the kinds. Alpha 0 with a colour adds light. */
    void add(float x, float y, float size, int kind, float turn, float r, float g, float b, float a) {
        if (points.remaining() < 8 || size < .5f) return;
        points.put(x).put(y).put(size).put(kind + Math.min(.999f, turn - (float) Math.floor(turn))).put(r).put(g).put(b).put(a);
        count++;
    }

    void flush() {
        if (count > 0 && atlas != 0) {
            GLES20.glUseProgram(point.id);
            GLES20.glUniform2f(point.at("uRes"), width, height);
            GLES20.glUniform1i(point.at("uTex"), 0);
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, atlas);
            attribute(point.first, points, 0, 4, 32);
            attribute(point.second, points, 4, 4, 32);
            GLES20.glDrawArrays(GLES20.GL_POINTS, 0, count);
        }
        count = 0;
        points.clear();
    }

    private static void attribute(int index, FloatBuffer data, int offset, int size, int stride) {
        data.position(offset);
        GLES20.glEnableVertexAttribArray(index);
        GLES20.glVertexAttribPointer(index, size, GLES20.GL_FLOAT, false, stride, data);
    }

    private static FloatBuffer floats(int n) {
        return ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
    }
}
