package com.jw.blockarena;

import android.opengl.GLES20;
import java.util.HashMap;
import java.util.Map;

/** A linked shader program. Its attributes are numbered in the order they are given. */
final class Program {
    final int id;
    private final int[] sizes;
    private final Map<String, Integer> uniforms = new HashMap<>();

    /** Attributes are written as "name:size". */
    Program(String vertex, String fragment, String... attributes) {
        id = GLES20.glCreateProgram();
        GLES20.glAttachShader(id, compile(GLES20.GL_VERTEX_SHADER, vertex));
        GLES20.glAttachShader(id, compile(GLES20.GL_FRAGMENT_SHADER, fragment));
        sizes = new int[attributes.length];
        for (int i = 0; i < sizes.length; i++) {
            String[] part = attributes[i].split(":");
            sizes[i] = Integer.parseInt(part[1]);
            GLES20.glBindAttribLocation(id, i, part[0]);
        }
        GLES20.glLinkProgram(id);
        int[] ok = new int[1];
        GLES20.glGetProgramiv(id, GLES20.GL_LINK_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("link: " + GLES20.glGetProgramInfoLog(id));
    }

    /** Selects the program and points its attributes, tightly packed floats, at a vertex buffer. */
    void use(int buffer) {
        GLES20.glUseProgram(id);
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, buffer);
        int stride = 0, offset = 0;
        for (int size : sizes) stride += size * 4;
        for (int i = 0; i < 8; i++) {
            if (i >= sizes.length) {
                GLES20.glDisableVertexAttribArray(i);
                continue;
            }
            GLES20.glEnableVertexAttribArray(i);
            GLES20.glVertexAttribPointer(i, sizes[i], GLES20.GL_FLOAT, false, stride, offset);
            offset += sizes[i] * 4;
        }
    }

    void set(String name, float x) {
        GLES20.glUniform1f(at(name), x);
    }

    void set(String name, float x, float y, float z) {
        GLES20.glUniform3f(at(name), x, y, z);
    }

    void vectors(String name, float[] v) {
        GLES20.glUniform3fv(at(name), v.length / 3, v, 0);
    }

    void matrix(String name, float[] m) {
        GLES20.glUniformMatrix4fv(at(name), m.length / 16, false, m, 0);
    }

    void unit(String name, int unit) {
        GLES20.glUniform1i(at(name), unit);
    }

    /** Location of a uniform; -1 (which GL ignores) when the shader does not use it. */
    private int at(String name) {
        Integer location = uniforms.get(name);
        if (location == null) {
            location = GLES20.glGetUniformLocation(id, name);
            uniforms.put(name, location);
        }
        return location;
    }

    private static int compile(int type, String source) {
        int shader = GLES20.glCreateShader(type);
        GLES20.glShaderSource(shader, source);
        GLES20.glCompileShader(shader);
        int[] ok = new int[1];
        GLES20.glGetShaderiv(shader, GLES20.GL_COMPILE_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("shader: " + GLES20.glGetShaderInfoLog(shader));
        return shader;
    }
}
