package com.jw.blockarena;

/** The colours of the four looks. The matching light is baked by art/bake.py. */
final class Theme {
    static final int COUNT = 4;
    /** Order of the colours in a row; the shaders use the same numbers. */
    static final int TOP = 0, LOW = 1, BLOCK = 2, ACCENT = 3, LINE = 4, FOG = 5, GLOW0 = 6, GLOW1 = 7, DEEP = 8, MID = 9, SHINE = 10, SUN = 11, AMBIENT = 12, CLOUD = 13,
            COLOURS = 14;

    private static final float[][] ROWS = {
            // golden day
            {.30f, .56f, .96f, .86f, .88f, .99f, .74f, .78f, .88f, .98f, .74f, .36f, .36f, .42f, .60f, .78f, .84f, .98f, 1f, .78f, .28f, .30f, .78f, 1f,
                    .50f, .24f, .02f, 1f, .72f, .14f, 1f, .97f, .78f, 1f, .93f, .80f, .60f, .66f, .80f, 1f, 1f, 1f},
            // ruby sunset
            {.36f, .22f, .56f, 1f, .60f, .42f, .80f, .66f, .74f, .98f, .50f, .42f, .44f, .24f, .42f, .96f, .60f, .54f, 1f, .36f, .50f, 1f, .74f, .28f,
                    .38f, .01f, .10f, .96f, .14f, .28f, 1f, .84f, .80f, 1f, .70f, .46f, .56f, .42f, .62f, 1f, .74f, .72f},
            // neon night
            {.03f, .03f, .15f, .22f, .13f, .44f, .46f, .50f, .78f, .52f, .40f, .92f, .14f, .90f, 1f, .13f, .10f, .32f, .12f, .90f, 1f, 1f, .24f, .80f,
                    .01f, .20f, .42f, .10f, .72f, .96f, .88f, 1f, 1f, .72f, .78f, 1f, .54f, .54f, .86f, .24f, .22f, .52f},
            // candy
            {.56f, .60f, 1f, 1f, .84f, .93f, .97f, .78f, .87f, .60f, .90f, .84f, .78f, .46f, .66f, .98f, .84f, .95f, 1f, .50f, .78f, .34f, .94f, .76f,
                    .26f, .05f, .48f, .68f, .32f, .98f, .98f, .88f, 1f, 1f, .94f, .88f, .74f, .66f, .80f, 1f, 1f, 1f}};
    private static final float[][] SUNS = {{-.45f, .80f, .42f}, {.78f, .36f, .38f}, {-.40f, .80f, .30f}, {.35f, .85f, .45f}};

    private Theme() { }

    static float[] colours(int theme) {
        return ROWS[theme].clone();
    }

    /** Direction to the light, length 1. */
    static float[] sun(int theme) {
        float[] s = SUNS[theme].clone();
        float n = (float) Math.sqrt(s[0] * s[0] + s[1] * s[1] + s[2] * s[2]);
        for (int i = 0; i < 3; i++) s[i] /= n;
        return s;
    }

    static float[] mix(float[] a, float[] b, float f) {
        float[] m = new float[a.length];
        for (int i = 0; i < m.length; i++) m[i] = a[i] + (b[i] - a[i]) * f;
        return m;
    }
}
