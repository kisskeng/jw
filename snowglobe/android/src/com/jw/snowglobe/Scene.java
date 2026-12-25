package com.jw.snowglobe;

import android.opengl.GLES20;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * The whole picture: forest, snow globe, snow, sleigh and touch effects.
 * Plain OpenGL ES 2.0 with no other Android dependency, so the same code can be rendered on a desktop.
 * Every method must be called on the thread that owns the GL context.
 */
final class Scene {
    interface Loader {
        /** Uploads an image from the assets as a premultiplied texture and returns its id. */
        int texture(String name);

        String text(String name);
    }

    static final int MOODS = 4;
    static final float SLEIGH_EVERY = 90f;

    private static final int SNOW = 130;
    private static final int GLOBE_SNOW = 260;
    private static final int SPARKS = 420;
    private static final double CLOCK_WRAP = 200 * Math.PI;
    private static final float TAU = (float) (2 * Math.PI);
    private static final float GLOBE_ASPECT = 1364f / 1812f;

    // Per mood: tint of the picture, colour of the northern lights, colours of the fairy lights.
    private static final float[][] TINT = {{1.03f, 1f, .96f}, {1f, 1f, 1f}, {.84f, 1f, 1.03f}, {1.06f, .91f, 1.0f}};
    private static final float[][] AURORA = {{.10f, .06f, 0f}, {.02f, .05f, .10f}, {.08f, .62f, .42f}, {.56f, .16f, .42f}};
    private static final float[][] LIGHTS = {
            {1f, .74f, .34f, 1f, .82f, .50f, 1f, .66f, .28f, 1f, .78f, .42f},
            {1f, .30f, .24f, .32f, .90f, .42f, 1f, .76f, .30f, .36f, .62f, 1f},
            {.60f, 1f, .84f, .70f, .92f, 1f, .46f, .94f, .72f, .94f, 1f, .96f},
            {1f, .54f, .66f, 1f, .76f, .50f, .96f, .46f, .72f, 1f, .84f, .74f}};
    private static final float[] SPARK = {1f, .84f, .48f, 1f, .96f, .86f, .72f, .90f, 1f, 1f, .62f, .52f};

    private final Loader loader;
    private final Random random = new Random(7);
    private final FloatBuffer quad = floats(16);
    private final FloatBuffer points = floats(8 * (SPARKS + 200));
    private int count;

    private Program background;
    private Program globe;
    private Program shadow;
    private Program sprite;
    private Program point;
    private int landTexture;
    private int portTexture;
    private int globeTexture;
    private int maskTexture;
    private int sleighTexture;
    private float[] landLights;
    private float[] portLights;
    private float[] globeLights;
    private float[] stars;

    private int width;
    private int height;
    private float unit;                                  // 1/1080 of the short side
    private float bgX, bgY, bgW, bgH;
    private float globeX, globeY, globeW, globeH;
    private double clock;
    private float dim = 1f;
    private int mood;
    private final float[] tint = TINT[0].clone();
    private final float[] aurora = AURORA[0].clone();
    private final float[] lights = LIGHTS[0].clone();
    private float party;                                 // 1 = fairy lights dancing, fades to 0
    private float shake;                                 // 1 = globe snow in full whirl, fades to 0
    private float sinceShake = 99f;
    private float wind;
    private float sleigh = -1f;                          // 0..1 while flying
    private float untilSleigh = 8f;

    private final float[] snow = new float[SNOW * 4];               // x, y, depth, phase (x, y in 0..1)
    private final float[] inside = new float[GLOBE_SNOW * 4];       // u, v, size, phase
    private final float[] spark = new float[SPARKS * 12];           // x y vx vy life span size kind rot r g b
    private int nextSpark;

    Scene(Loader loader) {
        this.loader = loader;
        for (int i = 0; i < snow.length; i++) snow[i] = random.nextFloat();
        for (int i = 0; i < GLOBE_SNOW; i++) {
            respawnInside(i, false);
            inside[i * 4 + 2] = random.nextFloat();
            inside[i * 4 + 3] = random.nextFloat();
        }
    }

    /** Creates all GL objects. Call once for each new context. */
    void load() {
        background = new Program(Shaders.QUAD_VS, Shaders.BACKGROUND_FS);
        globe = new Program(Shaders.QUAD_VS, Shaders.GLOBE_FS);
        shadow = new Program(Shaders.QUAD_VS, Shaders.SHADOW_FS);
        sprite = new Program(Shaders.QUAD_VS, Shaders.SPRITE_FS);
        point = new Program(Shaders.POINT_VS, Shaders.POINT_FS);
        landTexture = 0;
        portTexture = 0;
        globeTexture = loader.texture("globe.webp");
        maskTexture = loader.texture("mask.png");
        sleighTexture = loader.texture("sleigh.webp");
        String list = loader.text("lights.txt");
        landLights = positions(list, "land");
        portLights = positions(list, "port");
        globeLights = positions(list, "globe");
        stars = positions(list, "star");
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
        GLES20.glBlendFunc(GLES20.GL_ONE, GLES20.GL_ONE_MINUS_SRC_ALPHA);
    }

    void resize(int w, int h) {
        width = Math.max(1, w);
        height = Math.max(1, h);
        unit = Math.min(width, height) / 1080f;
        boolean portrait = portrait();
        float ratio = portrait ? 9f / 16f : 16f / 9f;
        bgW = Math.max(width, height * ratio);
        bgH = bgW / ratio;
        bgX = (width - bgW) / 2;
        bgY = (height - bgH) / 2;
        globeH = portrait ? Math.min(height * .74f, width * .95f / GLOBE_ASPECT) : height * .87f;
        globeW = globeH * GLOBE_ASPECT;
        globeX = (width - globeW) / 2;
        globeY = height * (portrait ? .53f : .49f) - globeH / 2;
        if (portrait && portTexture == 0) portTexture = loader.texture("bg_port.webp");
        if (!portrait && landTexture == 0) landTexture = loader.texture("bg_land.webp");
    }

    // ---- input -------------------------------------------------------------------------------------------------

    int mood() {
        return mood;
    }

    void setMood(int value) {
        mood = ((value % MOODS) + MOODS) % MOODS;
    }

    /** 1 = day, lower = dimmer. */
    void setBrightness(float value) {
        dim = value;
    }

    /** Finger down: an immediate small sparkle, so the screen always answers the touch. */
    void press(float x, float y) {
        ring(x, y, 150);
        for (int i = 0; i < 16; i++) {
            float a = TAU * (i + random.nextFloat() * .7f) / 16, v = (90 + 230 * random.nextFloat()) * unit;
            int kind = i % 4 == 0 ? 3 : i % 4 == 2 ? 0 : 2;
            emit(x, y, (float) Math.cos(a) * v, (float) Math.sin(a) * v - 40 * unit, .9f + .7f * random.nextFloat(),
                    (kind == 3 ? 46 : kind == 0 ? 13 : 38) * (.7f + .6f * random.nextFloat()), kind, random.nextInt(4));
        }
    }

    /** Finger sliding: a trail of stardust, and the snow outside is blown along. */
    void drag(float x, float y, float dx, float dy) {
        float length = (float) Math.sqrt(dx * dx + dy * dy);
        int n = Math.min(10, 1 + (int) (length / (16 * unit)));
        for (int i = 0; i < n; i++) {
            float f = random.nextFloat();
            emit(x - dx * f, y - dy * f, dx * .8f + spread(34), dy * .8f + spread(34) + 20 * unit,
                    .7f + .7f * random.nextFloat(), 14 + 26 * random.nextFloat(), i % 3 == 0 ? 0 : 2, random.nextInt(4));
        }
        wind = clamp(wind + dx / width * 1.6f, -1.2f, 1.2f);
    }

    /** One tap: the globe is shaken when it is touched; anywhere else the fairy lights dance. */
    void tap(float x, float y) {
        if (onGlobe(x, y)) {
            shake = 1f;
            sinceShake = 0f;
        } else {
            party = 1f;
        }
    }

    /** Two taps: next colour mood, and the sleigh flies past. */
    void doubleTap(float x, float y) {
        setMood(mood + 1);
        party = 1f;
        if (sleigh < 0) sleigh = 0f;
    }

    boolean onGlobe(float x, float y) {
        float u = (x - globeX) / globeW, v = (y - globeY) / globeH;
        float a = (u - .5f) / .5f, b = (v - .36f) / .38f;
        return a * a + b * b < 1f || (v > .7f && v < 1f && u > .06f && u < .97f);
    }

    // ---- frame -------------------------------------------------------------------------------------------------

    void draw(float dt) {
        dt = clamp(dt, 0f, .1f);
        step(dt);
        GLES20.glViewport(0, 0, width, height);

        GLES20.glDisable(GLES20.GL_BLEND);
        use(background, portrait() ? portTexture : landTexture, dim, tint);
        rect(background, bgX, bgY, bgW, bgH, 0, 0, 0);
        GLES20.glEnable(GLES20.GL_BLEND);

        bulbs(portrait() ? portLights : landLights, bgX, bgY, bgW, bgH, 0, 30);
        outsideSnow(0f, .55f);
        flush(false);

        float swing = sinceShake < 2.5f
                ? (float) (.017 * Math.sin(sinceShake * 14) * Math.exp(-2.2 * sinceShake)) : 0f;
        use(shadow, 0, 1f, new float[]{.05f * dim, .07f * dim, .16f * dim});
        rect(shadow, globeX - globeW * .10f, globeY + globeH * .90f, globeW * 1.2f, globeH * .15f, 0, 0, 0);
        use(globe, globeTexture, dim, tint);
        rect(globe, globeX, globeY, globeW, globeH, swing, globeX + globeW / 2, globeY + globeH);
        aim(swing);
        bulbs(globeLights, globeX, globeY, globeW, globeH, swing, 25);
        if (sinceShake > 2.5f) twinkle();
        flush(false);
        insideSnow();
        flush(true);

        drawSleigh();
        outsideSnow(.55f, 1.01f);
        sparks();
        flush(false);
    }

    private void step(float dt) {
        clock = (clock + dt) % CLOCK_WRAP;
        float k = Math.min(1f, dt * 2.2f);
        blend(tint, TINT[mood], k);
        blend(aurora, AURORA[mood], k);
        blend(lights, LIGHTS[mood], k);
        party = Math.max(0f, party - dt / 6f);
        shake = Math.max(0f, shake - dt / 8f);
        sinceShake += dt;
        wind -= wind * Math.min(1f, dt * .9f);

        for (int i = 0; i < SNOW; i++) {
            int o = i * 4;
            float depth = snow[o + 2];
            snow[o + 1] += dt * (.028f + .05f * depth);
            snow[o] += dt * ((.4f + depth) * (wind * .45f + .006f) + .008f * sin(clock * .7 + snow[o + 3] * TAU));
            if (snow[o + 1] > 1.03f) {
                snow[o + 1] = -.03f;
                snow[o] = random.nextFloat();
            }
            snow[o] -= (float) Math.floor(snow[o]);
        }

        for (int i = 0; i < GLOBE_SNOW; i++) {
            int o = i * 4;
            float u = inside[o] - .5f, v = inside[o + 1] - .36f, phase = inside[o + 3] * TAU;
            float e = shake * shake * (3 - 2 * shake), size = .5f + inside[o + 2];
            float du = .010f * sin(clock * .9 + phase) - e * v * 2.6f + e * .16f * sin(clock * 3 + phase * 3);
            float dv = (.030f + .022f * inside[o + 2]) + e * u * 1.6f + e * .15f * sin(clock * 3.7 + phase * 5);
            u += dt * du * size;
            v += dt * dv * size;
            float r = (float) Math.sqrt(u * u / .23f + v * v / .135f);
            inside[o] = u + .5f;
            inside[o + 1] = v + .36f;
            if (r > 1f) {
                if (e > .15f) {
                    inside[o] = .5f + u / r * .98f;
                    inside[o + 1] = .36f + v / r * .98f;
                } else {
                    respawnInside(i, true);
                }
            }
        }

        for (int i = 0; i < SPARKS; i++) {
            int o = i * 12;
            if (spark[o + 4] <= 0) continue;
            spark[o + 4] -= dt;
            float drag = Math.max(0f, 1 - dt * 1.7f);
            spark[o] += spark[o + 2] * dt;
            spark[o + 1] += spark[o + 3] * dt;
            spark[o + 2] *= drag;
            spark[o + 3] = spark[o + 3] * drag + 55 * unit * dt;
        }

        if (sleigh >= 0) {
            sleigh += dt / 7.5f;
            if (sleigh > 1) {
                sleigh = -1;
                untilSleigh = SLEIGH_EVERY;
            }
        } else if ((untilSleigh -= dt) <= 0) {
            sleigh = 0;
        }
    }

    // ---- parts of the picture ----------------------------------------------------------------------------------

    private void bulbs(float[] at, float x, float y, float w, float h, float swing, float size) {
        float px = globeX + globeW / 2, py = globeY + globeH, c = (float) Math.cos(swing), s = (float) Math.sin(swing);
        for (int i = 0; i < at.length / 2; i++) {
            float bx = x + at[i * 2] * w, by = y + at[i * 2 + 1] * h;
            if (swing != 0) {
                float dx = bx - px, dy = by - py;
                bx = px + dx * c - dy * s;
                by = py + dx * s + dy * c;
            }
            float calm = .62f + .26f * sin(clock * (.5 + (i % 5) * .13) + i * 2.4);
            float dance = .5f + .5f * sin(clock * 4.2 - i * 1.571);
            float a = calm + party * (.15f + dance * .55f - calm * .35f);
            int q = (i % 4) * 3;
            float g = size * unit * (1.55f + party * dance * .7f);
            a *= .30f + .70f * dim;
            add(bx, by, g * 1.25f, 1f, lights[q] * a * 1.35f, lights[q + 1] * a * 1.35f, lights[q + 2] * a * 1.35f, .75f * a);
        }
    }

    /** The painted stars sparkle one after another. */
    private void twinkle() {
        for (int i = 0; i < stars.length / 2; i++) {
            float a = sin(clock * (.4 + (i % 7) * .11) + i * 1.9);
            a = a * a * a * (.35f + .65f * dim);
            if (a < .02f) continue;
            add(globeX + stars[i * 2] * globeW, globeY + stars[i * 2 + 1] * globeH, 34 * unit * (.5f + .5f * a), 2f,
                    a * .9f, a * .95f, a, a * .2f);
        }
    }

    private void outsideSnow(float from, float to) {
        for (int i = 0; i < SNOW; i++) {
            int o = i * 4;
            float depth = snow[o + 2];
            if (depth < from || depth >= to) continue;
            float a = (.35f + .45f * depth) * (.45f + .55f * dim);
            a *= clear(snow[o] * width, snow[o + 1] * height);
            boolean flake = depth > .86f;
            float size = (flake ? 25 : 5 + 9 * depth) * unit;
            float turn = flake ? frac(snow[o + 3] + (float) clock * .02f) : 0f;
            add(snow[o] * width, snow[o + 1] * height, size, (flake ? 3 : 0) + turn, a * .95f, a * .98f, a, a);
        }
    }

    private void insideSnow() {
        float seen = 70 + (GLOBE_SNOW - 70) * Math.min(1f, shake * 2.2f);
        for (int i = 0; i < GLOBE_SNOW; i++) {
            float a = clamp((seen - i) / 20f, 0f, 1f) * .85f * (.45f + .55f * dim);
            if (a <= 0) continue;
            int o = i * 4;
            add(globeX + inside[o] * globeW, globeY + inside[o + 1] * globeH,
                    (5 + 9 * inside[o + 2]) * globeH / 940f, 0f, a, a, a, a);
        }
    }

    private void drawSleigh() {
        if (sleigh < 0) return;
        float w = width * (portrait() ? .50f : .25f), h = w * .37f;
        float x = -w * .7f + sleigh * (width + w * 1.4f);
        float arc = (float) Math.sin(Math.PI * sleigh);
        float y = height * ((portrait() ? .135f : .20f) - .055f * arc) + 5 * unit * sin(clock * 2.6);
        float angle = (float) -Math.atan(height * .055 * Math.PI * Math.cos(Math.PI * sleigh) / (width + w * 1.4f)) + .10f;
        use(sprite, sleighTexture, .5f, new float[]{.03f, .05f, .16f});       // soft shade so it reads on any sky
        rect(sprite, x - w / 2 + 4 * unit, y - h / 2 + 5 * unit, w, h, angle, x, y);
        use(sprite, sleighTexture, .96f * (.5f + .5f * dim), new float[]{1f, .92f, .74f});
        rect(sprite, x - w / 2, y - h / 2, w, h, angle, x, y);
        for (int i = 0; i < 2; i++) {
            emit(x - w * (.30f + .18f * random.nextFloat()), y + h * (.15f + .25f * random.nextFloat()),
                    -60 * unit + spread(30), 20 * unit + spread(25), 1f + random.nextFloat(),
                    12 + 22 * random.nextFloat(), i == 0 ? 2 : 0, random.nextInt(2));
        }
    }

    private void sparks() {
        for (int i = 0; i < SPARKS; i++) {
            int o = i * 12;
            float life = spark[o + 4];
            if (life <= 0) continue;
            float f = life / spark[o + 5], kind = spark[o + 7], size = spark[o + 6] * unit, a = Math.min(1f, f * 1.6f);
            if (kind == 4) {
                size *= 1.15f - f * f;
                a = f * .55f;
            } else {
                a *= .8f + .2f * sin(clock * 9 + i);
            }
            a *= (.5f + .5f * dim) * clear(spark[o], spark[o + 1]);
            add(spark[o], spark[o + 1], size, kind + frac(spark[o + 8] + life * .12f),
                    spark[o + 9] * a, spark[o + 10] * a, spark[o + 11] * a, a * (kind == 2 ? .35f : .8f));
        }
    }

    /** Fades whatever is drawn in front of the children, so their faces stay visible. */
    private float clear(float x, float y) {
        float u = (x - globeX) / globeW, v = (y - globeY) / globeH;
        return u > .35f && u < .71f && v > .40f && v < .76f ? .15f : 1f;
    }

    private void ring(float x, float y, float size) {
        emit(x, y, 0, -unit, .75f, size, 4, 0);
    }

    private void emit(float x, float y, float vx, float vy, float life, float size, int kind, int color) {
        int o = nextSpark * 12;
        nextSpark = (nextSpark + 1) % SPARKS;
        spark[o] = x;
        spark[o + 1] = y;
        spark[o + 2] = vx;
        spark[o + 3] = vy;
        spark[o + 4] = life;
        spark[o + 5] = life;
        spark[o + 6] = size;
        spark[o + 7] = kind;
        spark[o + 8] = random.nextFloat();
        System.arraycopy(SPARK, color * 3, spark, o + 9, 3);
    }

    private void respawnInside(int i, boolean top) {
        float a = TAU * random.nextFloat(), r = (float) Math.sqrt(random.nextFloat()) * .97f;
        float v = (float) Math.sin(a) * r;
        inside[i * 4] = .5f + (float) Math.cos(a) * r * .479f;
        inside[i * 4 + 1] = .36f + (top ? -Math.abs(v) : v) * .367f;
    }

    // ---- drawing helpers ---------------------------------------------------------------------------------------

    private void use(Program p, int texture, float dimming, float[] color) {
        GLES20.glUseProgram(p.id);
        GLES20.glUniform2f(p.at("uRes"), width, height);
        GLES20.glUniform1f(p.at("uTime"), (float) clock);
        GLES20.glUniform1f(p.at("uDim"), dimming);
        GLES20.glUniform3f(p.at("uTint"), color[0], color[1], color[2]);
        GLES20.glUniform3f(p.at("uAurora"), aurora[0], aurora[1], aurora[2]);
        GLES20.glUniform1i(p.at("uTex"), 0);
        GLES20.glUniform1i(p.at("uMask"), 1);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE1);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, maskTexture);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, texture);
    }

    private void rect(Program p, float x, float y, float w, float h, float angle, float px, float py) {
        float c = (float) Math.cos(angle), s = (float) Math.sin(angle);
        quad.clear();
        for (int i = 0; i < 4; i++) {
            float u = i & 1, v = i >> 1, dx = x + u * w - px, dy = y + v * h - py;
            quad.put(px + dx * c - dy * s).put(py + dx * s + dy * c).put(u).put(v);
        }
        attribute(p.first, quad, 0, 2, 16);
        attribute(p.second, quad, 2, 2, 16);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
    }

    /** Tells the point shader how to turn a screen position into a position on the globe picture. */
    private void aim(float swing) {
        float px = globeX + globeW / 2, py = globeY + globeH, c = (float) Math.cos(swing), s = (float) Math.sin(swing);
        GLES20.glUseProgram(point.id);
        GLES20.glUniform3f(point.at("uToU"), c / globeW, s / globeW, (px - globeX - c * px - s * py) / globeW);
        GLES20.glUniform3f(point.at("uToV"), -s / globeH, c / globeH, (py - globeY + s * px - c * py) / globeH);
    }

    private void add(float x, float y, float size, float kind, float r, float g, float b, float a) {
        if (points.remaining() < 8) return;
        points.put(x).put(y).put(size).put(kind).put(r).put(g).put(b).put(a);
        count++;
    }

    private void flush(boolean clipped) {
        if (count > 0) {
            GLES20.glUseProgram(point.id);
            GLES20.glUniform2f(point.at("uRes"), width, height);
            GLES20.glUniform1f(point.at("uClip"), clipped ? 1f : 0f);
            GLES20.glUniform1i(point.at("uMask"), 1);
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

    private boolean portrait() {
        return height > width;
    }

    private float spread(float range) {
        return (random.nextFloat() * 2 - 1) * range * unit;
    }

    private static float sin(double x) {
        return (float) Math.sin(x);
    }

    private static float frac(float x) {
        return Math.min(.999f, x - (float) Math.floor(x));
    }

    private static float clamp(float x, float low, float high) {
        return Math.max(low, Math.min(high, x));
    }

    private static void blend(float[] value, float[] target, float k) {
        for (int i = 0; i < value.length; i++) value[i] += (target[i] - value[i]) * k;
    }

    private static FloatBuffer floats(int n) {
        return ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
    }

    private static float[] positions(String list, String group) {
        List<Float> found = new ArrayList<>();
        for (String line : list.split("\n")) {
            String[] part = line.trim().split(" ");
            if (part.length == 3 && part[0].equals(group)) {
                found.add(Float.parseFloat(part[1]));
                found.add(Float.parseFloat(part[2]));
            }
        }
        float[] out = new float[found.size()];
        for (int i = 0; i < out.length; i++) out[i] = found.get(i);
        return out;
    }
}
