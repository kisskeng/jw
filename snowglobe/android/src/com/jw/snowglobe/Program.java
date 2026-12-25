package com.jw.snowglobe;

import android.opengl.GLES20;
import java.util.HashMap;
import java.util.Map;

/** A linked shader program with its two vertex attributes and cached uniform locations. */
final class Program {
    final int id;
    final int first;
    final int second;
    private final Map<String, Integer> uniforms = new HashMap<>();

    Program(String vertex, String fragment) {
        id = GLES20.glCreateProgram();
        GLES20.glAttachShader(id, compile(GLES20.GL_VERTEX_SHADER, vertex));
        GLES20.glAttachShader(id, compile(GLES20.GL_FRAGMENT_SHADER, fragment));
        boolean points = vertex.contains("aPoint");
        first = 0;
        second = 1;
        GLES20.glBindAttribLocation(id, first, points ? "aPoint" : "aPos");
        GLES20.glBindAttribLocation(id, second, points ? "aColor" : "aUv");
        GLES20.glLinkProgram(id);
        int[] ok = new int[1];
        GLES20.glGetProgramiv(id, GLES20.GL_LINK_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("link: " + GLES20.glGetProgramInfoLog(id));
    }

    /** Location of a uniform; -1 (which GL ignores) when the shader does not use it. */
    int at(String name) {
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
