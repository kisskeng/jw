package com.jw.thaipop;

import android.opengl.GLES20;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * A Thai pop-up book: four paper scenes, two paper figures, a hanging garland and a silk ribbon.
 * The light follows the clock; the movement follows the car. Only GLES20 is used, so it also runs on a desktop.
 * Every method must be called on the thread that owns the GL context.
 */
final class Scene {
    interface Loader {
        /** Starts decoding an image in the background. */
        void request(String name);

        /** Uploads a requested image as a premultiplied texture; 0 while it is still being decoded. */
        int take(String name);

        /** Forgets a request that is no longer needed. */
        void drop(String name);

        String text(String name);
    }

    static final String[] SCENES = {"lotus", "rice", "sea", "garden"};
    private static final String[] LAYERS = {"far", "mid", "near", "front"};
    private static final String[] SPRITES = {"boy.webp", "girl.webp", "garland.webp", "cloud.webp", "band.webp"};
    private static final int BOY = 0, GIRL = 1, GARLAND = 2, CLOUD = 3, BAND = 4;
    private static final float[] DEPTH = {.28f, .55f, 1f, 1.55f};
    private static final float[] FOG = {.24f, .07f, 0f, 0f};
    private static final float PHOTO_BOY = 1381f;            // height of the boy in the photo, in pixels
    private static final float TAU = (float) (2 * Math.PI);
    private static final int PETALS = 46, FLIES = 30, STARS = 60, SPARKS = 320;
    private static final double CLOCK_WRAP = 200 * Math.PI;

    /** Light of the day: hour, sky top rgb, sky low rgb, paper tint rgb, lamps, brightness. */
    private static final float[][] DAY = {
            {0f, .06f, .10f, .25f, .17f, .25f, .46f, .40f, .46f, .74f, 1f, .92f},
            {4.9f, .07f, .11f, .27f, .20f, .27f, .48f, .42f, .47f, .74f, 1f, .92f},
            {6.0f, .42f, .50f, .76f, 1f, .77f, .62f, .92f, .80f, .82f, .35f, .97f},
            {7.4f, .48f, .76f, .92f, 1f, .93f, .81f, 1f, .98f, .94f, 0f, 1f},
            {12f, .38f, .71f, .90f, .86f, .95f, .96f, 1f, 1f, 1f, 0f, 1f},
            {15.8f, .44f, .72f, .88f, 1f, .91f, .75f, 1f, .97f, .90f, 0f, 1f},
            {17.6f, .42f, .50f, .76f, 1f, .69f, .46f, 1f, .84f, .72f, .35f, .98f},
            {18.5f, .22f, .23f, .50f, .94f, .53f, .48f, .72f, .62f, .80f, .9f, .95f},
            {19.7f, .08f, .11f, .28f, .22f, .27f, .50f, .44f, .48f, .76f, 1f, .92f},
            {24f, .06f, .10f, .25f, .17f, .25f, .46f, .40f, .46f, .74f, 1f, .92f}};
    private static final float[] PETAL = {1f, .72f, .80f, 1f, .97f, .93f, 1f, .86f, .52f, .96f, .60f, .74f};

    /** One paper child: a stiff card that hops, leans and swings left and right. It never bends. */
    private static final class Figure {
        float x, y, w, h, px, py;       // place of the feet, size, and where the feet are inside the picture
        float up, speed;                // height above the stage
        float lean, leanSpeed;
        float turn = 1f;                // 0..1 while swinging round
    }

    /** One set of four layers for a scene. */
    private static final class Set {
        final int index;
        final boolean portrait;
        final int[] texture = new int[4];
        int ready;

        Set(int index, boolean portrait) {
            this.index = index;
            this.portrait = portrait;
        }

        String file(int layer) {
            return SCENES[index] + "_" + LAYERS[layer] + (portrait ? "_port.webp" : "_land.webp");
        }
    }

    private final Loader loader;
    private final Random random = new Random(11);
    private final FloatBuffer mesh = floats(4 * 2 * 64);
    private final FloatBuffer points = floats(8 * 700);
    private int count;
    private Program sky, paper, blob, point;
    private final int[] sprite = new int[SPRITES.length];
    private final float[][] lamps = new float[SCENES.length * 2][];
    private final Figure[] child = {new Figure(), new Figure()};
    private float[][] childSize;

    private int width = 1, height = 1;
    private float unit = 1;
    private Set shown, leaving, coming;
    private float pop = 9f;                                  // seconds since the current set began to rise
    private float out = 9f;                                  // seconds since the leaving set began to sink
    private int wanted;
    private double clock;
    private float hour = 12f, realHour = 12f, hourShift, holdHour;
    private final float[] light = new float[11];
    private float dark, darkTarget;                          // 1 = the car is in a tunnel or garage
    private float kmh, pace;                                 // speed from GPS, smoothed 0..1
    private boolean moving;
    private boolean parked;                                  // known to stand still; false when the speed is unknown
    private float awake = 60f;                               // seconds of livelier play left after a touch
    private float nextHop = 9f;
    private int hopper;
    private float side, push;                                // smoothed sideways and forward acceleration
    private float camera, cameraTarget;
    private float wind;
    private float swing, swingSpeed;
    private double flow;                                     // how far the ribbon has run
    private float dance;
    private float pulse;
    private boolean dragSky;

    private final float[] petal = new float[PETALS * 4];     // x, y, size, phase
    private final float[] fly = new float[FLIES * 3];
    private final float[] star = new float[STARS * 3];
    private final float[] cloud = {.08f, .13f, .9f, .42f, .07f, .62f, .74f, .19f, 1.05f, 1.02f, .29f, .55f};
    private final float[] spark = new float[SPARKS * 12];    // x y vx vy life span size kind rot r g b
    private int nextSpark;

    Scene(Loader loader) {
        this.loader = loader;
        fill(petal);
        fill(fly);
        fill(star);
    }

    /** Creates all GL objects. Call once for each new context. */
    void load() {
        sky = new Program(Shaders.QUAD_VS, Shaders.SKY_FS);
        paper = new Program(Shaders.QUAD_VS, Shaders.PAPER_FS);
        blob = new Program(Shaders.QUAD_VS, Shaders.BLOB_FS);
        point = new Program(Shaders.POINT_VS, Shaders.POINT_FS);
        for (String name : SPRITES) loader.request(name);
        childSize = new float[2][];
        for (String line : loader.text("children.txt").split("\n")) {
            String[] part = line.trim().split(" ");
            float[] v = new float[4];
            for (int i = 0; i < 4; i++) v[i] = Float.parseFloat(part[i + 1]);
            childSize[part[0].equals("boy") ? BOY : GIRL] = v;
        }
        for (int s = 0; s < SCENES.length; s++) {
            String list = loader.text("lamps_" + SCENES[s] + ".txt");
            lamps[s * 2] = lampList(list, "land");
            lamps[s * 2 + 1] = lampList(list, "port");
        }
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
        GLES20.glBlendFunc(GLES20.GL_ONE, GLES20.GL_ONE_MINUS_SRC_ALPHA);
    }

    void resize(int w, int h) {
        width = Math.max(1, w);
        height = Math.max(1, h);
        unit = Math.min(width, height) / 1080f;
        float k = height * (portrait() ? .475f : .655f) / PHOTO_BOY;
        k = Math.min(k, width * (portrait() ? .86f : .40f) / 800f);
        for (int i = 0; i < 2; i++) {
            Figure c = child[i];
            c.w = childSize[i][0] * k;
            c.h = childSize[i][1] * k;
            c.px = childSize[i][2];
            c.py = childSize[i][3];
            c.x = width / 2f + (i == BOY ? -186 : 176) * k;
            c.y = height * (portrait() ? .80f : .875f) + (i == BOY ? 6 : -2) * unit;
        }
        if ((shown != null && shown.portrait != portrait()) || (coming != null && coming.portrait != portrait())) {
            free(shown);
            free(leaving);
            free(coming);
            shown = leaving = coming = null;
        }
        if (shown == null && coming == null) ask(wanted);
    }

    // ---- input -------------------------------------------------------------------------------------------------

    int scene() {
        return wanted;
    }

    /** The scene to open with. Call before {@link #resize}. */
    void setScene(int value) {
        wanted = ((value % SCENES.length) + SCENES.length) % SCENES.length;
    }

    /** Local time as a decimal hour. */
    void setHour(float value) {
        realHour = value;
    }

    /** 1 when the light sensor sees a dark place. */
    void setDark(float value) {
        darkTarget = value;
    }

    /** Speed in km/h, or -1 when unknown; whether the car counts as moving; acceleration in m/s2 (right, forward). */
    void setCar(float speed, boolean isMoving, float right, float forward) {
        kmh = Math.max(0f, speed);
        moving = isMoving;
        parked = speed >= 0 && !isMoving;
        side += (clamp(right, -4, 4) - side) * .12f;
        push += (clamp(forward, -4, 4) - push) * .12f;
    }

    /** The wallpaper has just come back on screen. */
    void wake() {
        awake = 60f;
    }

    void press(float x, float y) {
        awake = 60f;
        dragSky = y < height * (portrait() ? .30f : .36f) && who(x, y) < 0 && !onGarland(x, y);
        emit(x, y, 0, 0, .7f, 130, 4, 1);
        int n = moving ? 6 : 14;
        for (int i = 0; i < n; i++) {
            float a = TAU * (i + random.nextFloat() * .7f) / n, v = (80 + 210 * random.nextFloat()) * unit;
            int kind = i % 3 == 0 ? 5 : i % 3 == 1 ? 0 : 2;
            emit(x, y, (float) Math.cos(a) * v, (float) Math.sin(a) * v - 50 * unit, 1f + .8f * random.nextFloat(),
                    (kind == 2 ? 26 : 30) * (.7f + .6f * random.nextFloat()), kind, kind == 5 ? 1 : random.nextInt(4));
        }
    }

    /** Sliding across the sky moves the sun; anywhere else it blows petals and turns the pop-up book. */
    void drag(float x, float y, float dx, float dy) {
        if (moving) return;
        if (dragSky) {
            hourShift = clamp(hourShift + dx / width * 16f, -20f, 20f);
            holdHour = 5f;
            emit(x, y, spread(30), spread(30), .9f, 22, 2, 2);
            return;
        }
        int n = Math.min(6, 1 + (int) (Math.hypot(dx, dy) / (26 * unit)));
        for (int i = 0; i < n; i++) {
            float f = random.nextFloat();
            emit(x - dx * f, y - dy * f, dx * .8f + spread(40), dy * .8f + spread(40), .9f + .7f * random.nextFloat(),
                    18 + 20 * random.nextFloat(), i % 2 == 0 ? 0 : 2, random.nextInt(4));
        }
        cameraTarget = clamp(cameraTarget + dx / width * 2.4f, -1f, 1f);
        wind = clamp(wind + dx / width * 2f, -1.4f, 1.4f);
        if (onGarland(x, y)) swingSpeed -= dx / width * 9f;
    }

    void tap(float x, float y) {
        if (moving) return;
        int i = who(x, y);
        if (i >= 0) {
            hop(child[i], 1f);
            child[i].turn = 0f;
            hearts(child[i]);
        } else if (onGarland(x, y)) {
            swingSpeed += x < garlandX() ? -3.2f : 3.2f;
            for (int k = 0; k < 14; k++) {
                emit(garlandX() + spread(70), garlandLength() * (.45f + .4f * random.nextFloat()), spread(60), 30 * unit,
                        1.8f + random.nextFloat(), 26 + 12 * random.nextFloat(), k % 3 == 0 ? 0 : 5, k % 3 == 0 ? 3 : 1);
            }
        } else {
            pulse = 1f;
        }
    }

    /** Next page of the pop-up book; the children jump while it opens. */
    void doubleTap(float x, float y) {
        if (moving) return;
        nextScene();
    }

    void nextScene() {
        show(wanted + 1);
    }

    void show(int index) {
        ask(index % SCENES.length);
    }

    private void ask(int index) {
        wanted = index;
        free(coming);
        coming = new Set(index, portrait());
        for (int i = 0; i < 4; i++) loader.request(coming.file(i));
    }

    private int who(float x, float y) {
        for (int i = 1; i >= 0; i--) {
            Figure c = child[i];
            if (Math.abs(x - c.x) < c.w * .42f && y > c.y - c.up - c.h && y < c.y - c.up + 20 * unit) return i;
        }
        return -1;
    }

    private boolean onGarland(float x, float y) {
        return Math.abs(x - garlandX()) < garlandLength() * .30f && y < garlandLength() * 1.02f;
    }

    // ---- frame -------------------------------------------------------------------------------------------------

    void draw(float dt) {
        dt = clamp(dt, 0f, .1f);
        for (int i = 0; i < sprite.length; i++) {
            if (sprite[i] != 0 || (sprite[i] = loader.take(SPRITES[i])) == 0 || i != BAND) continue;
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, sprite[i]);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_REPEAT);
        }
        receive();
        step(dt);
        GLES20.glViewport(0, 0, width, height);
        drawSky();
        GLES20.glEnable(GLES20.GL_BLEND);
        stars();
        flush();
        clouds();
        layer(0);
        layer(1);
        lampsOf(1);
        layer(2);
        glitter();
        flush();
        for (Figure c : child) shadow(c);
        drawChild(BOY);
        drawChild(GIRL);
        ribbon();
        layer(3);
        lampsOf(3);
        flush();
        garland();
        petals();
        fireflies();
        sparks();
        flush();
    }

    /** Takes at most one finished layer per frame so nothing stutters, then opens the page. */
    private void receive() {
        if (coming == null) return;
        if (coming.ready < 4) {
            int id = loader.take(coming.file(coming.ready));
            if (id == 0) return;
            coming.texture[coming.ready++] = id;
            if (coming.ready < 4) return;
        }
        if (pop < 1.2f && shown != null) return;             // let the last page finish opening
        free(leaving);
        leaving = shown;
        shown = coming;
        coming = null;
        out = leaving == null ? 9f : 0f;
        pop = leaving == null ? 0f : -.55f;
        if (leaving != null) {
            dance = 3.2f;
            for (Figure c : child) {
                hop(c, 1.55f);
                c.turn = 0f;
            }
        }
    }

    private void step(float dt) {
        clock = (clock + dt) % CLOCK_WRAP;
        out += dt;
        pop += dt;
        if (out > 1.2f && leaving != null) {
            free(leaving);
            leaving = null;
        }

        if ((holdHour -= dt) <= 0) hourShift -= hourShift * Math.min(1f, dt * 1.1f);
        hour = ((realHour + hourShift) % 24f + 24f) % 24f;
        lightAt(hour);
        dark += (darkTarget - dark) * Math.min(1f, dt * .8f);
        light[9] = Math.max(light[9], dark * .85f);
        light[10] *= 1f - .24f * dark;

        pace += (clamp(kmh / 100f, 0f, 1f) - pace) * Math.min(1f, dt * .5f);
        flow = (flow + dt * (.05 + pace * .55)) % 1000;
        wind -= wind * Math.min(1f, dt * .8f);
        awake = Math.max(0f, awake - dt);
        boolean lively = !moving && (parked || awake > 0);
        if (lively && (nextHop -= dt) <= 0) {                // now and then one of the children hops
            nextHop = 8f + 7f * random.nextFloat();
            hopper = 1 - hopper;
            hop(child[hopper], .38f);
            if (random.nextInt(3) == 0) child[hopper].turn = 0f;
        }
        float calm = lively ? 1f : moving ? .35f : .6f;
        cameraTarget -= cameraTarget * Math.min(1f, dt * .5f);
        float aim = cameraTarget + calm * .28f * sin(clock * .23) - side * .16f;
        camera += (clamp(aim, -1f, 1f) - camera) * Math.min(1f, dt * 3f);

        // The garland is a real pendulum: braking and turning push it.
        float force = -side * 1.4f - push * .45f + calm * .30f * sin(clock * .9) + wind * .8f;
        swingSpeed += dt * (-15f * (float) Math.sin(swing) - .75f * swingSpeed + force);
        swingSpeed = clamp(swingSpeed, -3.6f, 3.6f);
        swing = clamp(swing + dt * swingSpeed, -.85f, .85f);

        dance = Math.max(0f, dance - dt);
        pulse = Math.max(0f, pulse - dt / 3f);
        for (int i = 0; i < 2; i++) {
            Figure c = child[i];
            float target = calm * .020f * sin(clock * 1.1 + i * 1.9) + side * .025f - wind * .03f
                    + Math.min(1f, dance) * .075f * sin(clock * 7 + i * Math.PI);
            c.leanSpeed += dt * ((target - c.lean) * 70f - c.leanSpeed * 7f);
            c.lean = clamp(c.lean + dt * c.leanSpeed, -.16f, .16f);
            if (c.up > 0 || c.speed > 0) {
                c.up += c.speed * dt;
                c.speed -= 1500 * unit * dt;
                if (c.up <= 0) {
                    boolean again = dance > .3f && !moving;
                    c.up = 0;
                    c.speed = 0;
                    dust(c);
                    if (again) hop(c, .42f);
                }
            }
            c.turn = Math.min(1f, c.turn + dt / .85f);
        }

        float breeze = .012f + wind * .35f + pace * .30f + .010f * sin(clock * .31);
        for (int i = 0; i < PETALS; i++) {
            int o = i * 4;
            float s = .6f + petal[o + 2];
            petal[o] += dt * s * (breeze + .012f * sin(clock * .8 + petal[o + 3] * TAU));
            petal[o + 1] += dt * s * .034f;
            if (petal[o + 1] > 1.04f) {
                petal[o + 1] = -.04f;
                petal[o] = random.nextFloat();
            }
            petal[o] -= (float) Math.floor(petal[o]);
        }
        for (int i = 0; i < cloud.length / 3; i++) {
            cloud[i * 3] += dt * (.0035f + pace * .02f + wind * .01f) * (1.4f - cloud[i * 3 + 2] * .5f);
            if (cloud[i * 3] > 1.2f) cloud[i * 3] = -.2f;
            if (cloud[i * 3] < -.2f) cloud[i * 3] = 1.2f;
        }
        for (int i = 0; i < SPARKS; i++) {
            int o = i * 12;
            if (spark[o + 4] <= 0) continue;
            spark[o + 4] -= dt;
            float drag = Math.max(0f, 1 - dt * 1.7f);
            spark[o] += spark[o + 2] * dt;
            spark[o + 1] += spark[o + 3] * dt;
            spark[o + 2] = spark[o + 2] * drag + pace * 160 * unit * dt;
            spark[o + 3] = spark[o + 3] * drag + (spark[o + 7] == 3 ? -30 : 60) * unit * dt;
        }
    }

    private void lightAt(float h) {
        int i = 1;
        while (DAY[i][0] < h && i < DAY.length - 1) i++;
        float f = smooth((h - DAY[i - 1][0]) / (DAY[i][0] - DAY[i - 1][0]));
        for (int k = 0; k < 11; k++) light[k] = DAY[i - 1][k + 1] + (DAY[i][k + 1] - DAY[i - 1][k + 1]) * f;
    }

    private void hop(Figure c, float power) {
        if (c.up > 2 * unit) return;
        c.speed = 620 * unit * (float) Math.sqrt(power);
        c.up = .01f;
    }

    // ---- parts of the picture ----------------------------------------------------------------------------------

    private void drawSky() {
        GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glUseProgram(sky.id);
        GLES20.glUniform2f(sky.at("uRes"), width, height);
        GLES20.glUniform3f(sky.at("uTop"), light[0], light[1], light[2]);
        GLES20.glUniform3f(sky.at("uLow"), light[3], light[4], light[5]);
        GLES20.glUniform1f(sky.at("uDim"), light[10]);
        float land = height * (portrait() ? .57f : .61f), high = height * (portrait() ? .16f : .15f), r = (portrait() ? 66 : 60) * unit;
        float s = (hour - 5.7f) / 12.6f;                                     // sunrise 5:42, sunset 18:18
        float sy = land + r - (float) Math.sin(Math.PI * clamp(s, -.2f, 1.2f)) * (land + r - high);
        float warm = 1f - clamp((float) Math.sin(Math.PI * clamp(s, 0f, 1f)) * 1.7f, 0f, 1f);
        GLES20.glUniform3f(sky.at("uSun"), width * (.06f + .88f * s) + camera * width * .006f, s < -.2f || s > 1.2f ? height * 3f : sy, r);
        GLES20.glUniform3f(sky.at("uSunColor"), 1f, .90f - .32f * warm, .62f - .30f * warm);
        float m = ((hour - 18.4f + 24f) % 24f) / 11.2f;
        float my = land + r - (float) Math.sin(Math.PI * clamp(m, 0f, 1f)) * (land + r - high);
        GLES20.glUniform3f(sky.at("uMoon"), width * (.10f + .80f * m) + camera * width * .006f, m > 1f ? height * 3f : my, r * .85f);
        begin();
        put(0, 0, 0, 0);
        put(0, height, 0, 1);
        put(width, 0, 1, 0);
        put(width, height, 1, 1);
        end(sky);
    }

    private void stars() {
        float a = clamp((light[9] - .55f) * 2.2f, 0f, 1f) * (1 - dark);
        if (a <= 0) return;
        for (int i = 0; i < STARS; i++) {
            float t = a * (.45f + .45f * sin(clock * (.5 + (i % 5) * .17) + i * 2.1));
            if (t > 0) add(star[i * 3] * width, star[i * 3 + 1] * height * .5f, (10 + 20 * star[i * 3 + 2]) * unit, 2, t, t * .96f, t * .85f, 0);
        }
    }

    private void clouds() {
        if (sprite[CLOUD] == 0) return;
        for (int i = 0; i < cloud.length / 3; i++) {
            float w = (portrait() ? 380 : 400) * unit * cloud[i * 3 + 2];
            float x = cloud[i * 3] * width + camera * width * .008f, y = cloud[i * 3 + 1] * height * (portrait() ? .9f : 1f);
            usePaper(sprite[CLOUD], light[6], light[7], light[8], .30f, .88f);
            rect(paper, x - w / 2, y - w / 4, w, w / 2, 0, 0, 0, 1);
        }
    }

    /** Draws one layer of the current page and, while the page turns, of the one that folds away. */
    private void layer(int i) {
        if (leaving != null) page(leaving, i, sink(i));
        if (shown != null) page(shown, i, rise(i));
    }

    private float sink(int i) {
        float t = clamp((out - (3 - i) * .06f) / .5f, 0f, 1f);
        return t * t;
    }

    private float rise(int i) {
        float t = clamp((pop - i * .10f) / .8f, 0f, 1f) - 1f;
        return -t * t * (1.7f * t + .7f);                    // 1 = folded, 0 = up, with a small overshoot
    }

    private void page(Set set, int i, float folded) {
        float w = width, h = height, alpha = 1f, down = folded * h;
        if (i == 3) {
            alpha = clamp(1f - folded * 1.4f, 0f, 1f);
            down = folded * h * .25f;
        }
        if (alpha <= 0 || folded >= .999f) return;
        usePaper(set.texture[i], light[6], light[7], light[8], FOG[i], alpha);
        rect(paper, -.05f * w + shift(i), down, 1.1f * w, 1.06f * h, 0, 0, 0, 1);
    }

    private float shift(int i) {
        return camera * DEPTH[i] * width * .030f;
    }

    private void lampsOf(int layer) {
        if (shown == null || rise(layer) > .02f || light[9] <= .02f) return;
        float[] at = lamps[shown.index * 2 + (shown.portrait ? 1 : 0)];
        for (int i = 0; i < at.length; i += 4) {
            if ((int) at[i] != layer) continue;
            float a = light[9] * (.62f + .10f * sin(clock * 1.3 + i) + pulse * .35f * (.5f + .5f * sin(clock * 9 + i)));
            float x = at[i + 1] * width + shift(layer), y = at[i + 2] * height, s = at[i + 3] * unit;
            boolean lamp = at[i + 3] < 2f;                  // the large ones are only light on a wall
            add(x, y, 210 * s, lamp ? 1 : 6, a, a * .66f, a * .28f, 0);
            if (lamp) add(x, y, 90 * s, 1, a * .9f, a * .70f, a * .38f, 0);
        }
        flush();
    }

    /** Sun or moon glints on the water scenes. */
    private void glitter() {
        if (shown == null || shown.index % 2 != 0 || rise(2) > .02f) return;
        for (int i = 0; i < 22; i++) {
            float a = sin(clock * (.7 + (i % 6) * .13) + i * 1.7);
            a = a * a * a * .75f;
            if (a < .03f) continue;
            float x = star[i * 3] * width, y = height * ((portrait() ? .59f : .645f) + star[i * 3 + 1] * .13f);
            add(x + shift(1), y, (16 + 16 * star[i * 3 + 2]) * unit, 2, a, a * .96f, a * .82f, 0);
        }
    }

    private void shadow(Figure c) {
        GLES20.glUseProgram(blob.id);
        GLES20.glUniform2f(blob.at("uRes"), width, height);
        float far = 1f / (1f + c.up / (260 * unit));
        GLES20.glUniform1f(blob.at("uAlpha"), .42f * far);
        float w = c.w * (.62f + .25f * far);
        rect(blob, c.x - w / 2 + shift(2), c.y - 16 * unit, w, 34 * unit, 0, 0, 0, 1);
    }

    private void drawChild(int i) {
        if (sprite[i] == 0) return;
        Figure c = child[i];
        float wide = (float) Math.cos(1.15 * Math.sin(TAU * smooth(c.turn)));      // as seen while the card swings round
        float x = c.x + shift(2), y = c.y - c.up, left = x - c.w * c.px, top = y - c.h * c.py;
        float d = light[10], r = d * (1 - .34f * (1 - light[6])), g = d * (1 - .34f * (1 - light[7])), b = d * (1 - .34f * (1 - light[8]));
        usePaper(sprite[i], 0, 0, .05f, 0, .22f);
        rect(paper, left + 9 * unit, top + 8 * unit, c.w, c.h, c.lean, x, y, wide);
        usePaper(sprite[i], r, g, b, 0, 1);
        rect(paper, left, top, c.w, c.h, c.lean, x, y, wide);
    }

    /** A strip of Thai silk along the front. It runs with the speed of the car. */
    private void ribbon() {
        if (sprite[BAND] == 0) return;
        float h = 40 * unit, y = height * (portrait() ? .915f : .962f), step = width / 30f, tile = h * 5f;
        for (int pass = 0; pass < 2; pass++) {
            if (pass == 0) usePaper(sprite[BAND], 0, 0, .05f, 0, .25f);
            else usePaper(sprite[BAND], light[6], light[7], light[8], 0, 1);
            begin();
            for (int i = 0; i <= 30; i++) {
                float x = i * step, wave = (9 + 5 * pace) * unit * sin(x / width * 9 - clock * 1.1) - pass * 5 * unit;
                float u = (float) (x / tile + flow * 1.6 % 1);
                put(x, y - h / 2 + wave, u, 0);
                put(x, y + h / 2 + wave, u, 1);
            }
            end(paper);
        }
    }

    private float garlandX() {
        return width * (portrait() ? .50f : .665f);
    }

    private float garlandLength() {
        return height * (portrait() ? .235f : .345f);
    }

    private void garland() {
        if (sprite[GARLAND] == 0) return;
        float h = garlandLength(), w = h * 220 / 490, x = garlandX();
        usePaper(sprite[GARLAND], 0, 0, .05f, 0, .22f);
        rect(paper, x - w / 2 + 8 * unit, 4 * unit, w, h, -swing, x, -h * .1f, 1);
        float k = light[10];
        usePaper(sprite[GARLAND], k * (.35f + .65f * light[6]), k * (.35f + .65f * light[7]), k * (.35f + .65f * light[8]), 0, 1);
        rect(paper, x - w / 2, -2 * unit, w, h, -swing, x, -h * .1f, 1);
    }

    private void petals() {
        float k = light[10];
        for (int i = 0; i < PETALS; i++) {
            int o = i * 4, q = i % 4 * 3;
            float x = petal[o] * width, y = petal[o + 1] * height, a = .92f * face(x, y);
            add(x, y, (13 + 17 * petal[o + 2]) * unit, frac(petal[o + 3] + (float) clock * (.05f + .05f * petal[o + 2])),
                    PETAL[q] * a * k * (.4f + .6f * light[6]), PETAL[q + 1] * a * k * (.4f + .6f * light[7]), PETAL[q + 2] * a * k * (.4f + .6f * light[8]), a);
        }
    }

    private void fireflies() {
        float night = clamp((light[9] - .4f) * 1.8f, 0f, 1f);
        if (night <= 0) return;
        for (int i = 0; i < FLIES; i++) {
            float p = fly[i * 3 + 2] * TAU;
            float x = (fly[i * 3] + .035f * sin(clock * .37 + p) + .02f * sin(clock * .83 + p * 3)) * width;
            float y = height * (.45f + .5f * fly[i * 3 + 1] + .03f * sin(clock * .51 + p * 2));
            float a = Math.max(0f, sin(clock * (.9 + (i % 4) * .2) + p * 5)) * night * face(x, y) * (.8f + .4f * pulse);
            add(x, y, (30 + 18 * fly[i * 3 + 2]) * unit, 1, a * .92f, a, a * .42f, 0);
        }
    }

    private void sparks() {
        for (int i = 0; i < SPARKS; i++) {
            int o = i * 12;
            float life = spark[o + 4];
            if (life <= 0) continue;
            float f = life / spark[o + 5], kind = spark[o + 7], size = spark[o + 6] * unit, a = Math.min(1f, f * 2.2f);
            if (kind == 4) {
                size *= 1.15f - f * f;
                a = f * .7f;
            }
            a *= face(spark[o], spark[o + 1]);
            a *= .55f + .45f * light[10];
            add(spark[o], spark[o + 1], size, kind + frac(spark[o + 8] + life * .2f),
                    spark[o + 9] * a, spark[o + 10] * a, spark[o + 11] * a, kind == 2 ? a * .3f : a);
        }
    }

    /** Fades whatever would cross the children's faces. */
    private float face(float x, float y) {
        for (Figure c : child) {
            float top = c.y - c.up - c.h;
            if (Math.abs(x - c.x) < c.w * .30f && y > top && y < top + c.h * .24f) return .12f;
        }
        return 1f;
    }

    private void hearts(Figure c) {
        for (int k = 0; k < 9; k++) {
            emit(c.x + spread(60), c.y - c.h * (c == child[BOY] ? .66f : .60f), spread(170), (-150 - 130 * random.nextFloat()) * unit,
                    1.5f + .8f * random.nextFloat(), 26 + 20 * random.nextFloat(), 3, 4 + k % 2);
        }
    }

    private void dust(Figure c) {
        for (int k = 0; k < 6; k++) {
            emit(c.x + spread(60), c.y, spread(150), -40 * unit, .6f + .3f * random.nextFloat(), 20, k % 2 == 0 ? 0 : 5, 1);
        }
    }

    private static final float[] INK = {1f, .72f, .80f, 1f, .98f, .92f, 1f, .84f, .45f, .96f, .60f, .74f, .92f, .26f, .36f, .98f, .55f, .66f};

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
        System.arraycopy(INK, color * 3, spark, o + 9, 3);
    }

    // ---- drawing helpers ---------------------------------------------------------------------------------------

    private void usePaper(int texture, float r, float g, float b, float fog, float alpha) {
        GLES20.glUseProgram(paper.id);
        GLES20.glUniform2f(paper.at("uRes"), width, height);
        GLES20.glUniform1i(paper.at("uTex"), 0);
        float d = r + g + b > .1f ? 1f : 0f;
        float k = texture == sprite[BOY] || texture == sprite[GIRL] || texture == sprite[GARLAND] ? 1f : light[10];
        GLES20.glUniform3f(paper.at("uTint"), r * k, g * k, b * k);
        GLES20.glUniform3f(paper.at("uHaze"), light[3] * light[10] * d, light[4] * light[10] * d, light[5] * light[10] * d);
        GLES20.glUniform1f(paper.at("uFog"), fog);
        GLES20.glUniform1f(paper.at("uAlpha"), alpha);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, texture);
    }

    /** A picture turned by angle around (px, py) and squeezed sideways, as a card seen while it turns over. */
    private void rect(Program p, float x, float y, float w, float h, float angle, float px, float py, float wide) {
        float c = (float) Math.cos(angle), s = (float) Math.sin(angle);
        begin();
        for (int i = 0; i < 4; i++) {
            float u = i & 1, v = i >> 1, dx = (x + u * w - px) * wide, dy = y + v * h - py;
            put(px + dx * c - dy * s, py + dx * s + dy * c, u, v);
        }
        end(p);
    }

    private void begin() {
        mesh.clear();
    }

    private void put(float x, float y, float u, float v) {
        mesh.put(x).put(y).put(u).put(v);
    }

    private void end(Program p) {
        int n = mesh.position() / 4;
        attribute(p.first, mesh, 0, 2, 16);
        attribute(p.second, mesh, 2, 2, 16);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, n);
    }

    private void add(float x, float y, float size, float kind, float r, float g, float b, float a) {
        if (points.remaining() < 8) return;
        points.put(x).put(y).put(size).put(kind).put(r).put(g).put(b).put(a);
        count++;
    }

    private void flush() {
        if (count > 0) {
            GLES20.glUseProgram(point.id);
            GLES20.glUniform2f(point.at("uRes"), width, height);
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

    private void free(Set set) {
        if (set == null) return;
        for (int i = set.ready; i < 4; i++) loader.drop(set.file(i));
        if (set.ready > 0) GLES20.glDeleteTextures(set.ready, set.texture, 0);
        set.ready = 0;
    }

    private boolean portrait() {
        return height > width;
    }

    private void fill(float[] a) {
        for (int i = 0; i < a.length; i++) a[i] = random.nextFloat();
    }

    private float spread(float range) {
        return (random.nextFloat() * 2 - 1) * range * unit;
    }

    private static float smooth(float t) {
        t = clamp(t, 0f, 1f);
        return t * t * (3 - 2 * t);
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

    private static FloatBuffer floats(int n) {
        return ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
    }

    private static float[] lampList(String list, String orientation) {
        List<Float> found = new ArrayList<>();
        for (String line : list.split("\n")) {
            String[] part = line.trim().split(" ");
            if (part.length != 6 || !part[2].equals(orientation)) continue;
            found.add(part[1].equals("mid") ? 1f : 3f);
            for (int i = 3; i < 6; i++) found.add(Float.parseFloat(part[i]));
        }
        float[] out = new float[found.size()];
        for (int i = 0; i < out.length; i++) out[i] = found.get(i);
        return out;
    }
}
