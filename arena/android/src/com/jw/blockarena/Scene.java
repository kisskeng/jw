package com.jw.blockarena;

import android.opengl.GLES20;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.Random;

/**
 * A block arena with cartoon bots, flying targets and a crystal blaster in the player's hands, in four looks.
 * Real 3D with baked light. Only GLES20 is used, so it also runs on a desktop.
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

        ByteBuffer bytes(String name);
    }

    private static final int ARENA = 0, CLUSTERS = 1, BLASTER = 2, BOTS = 3, ARM = 7, TARGET = 8;
    private static final float[][] TARGETS = {{-3.4f, 4.3f, -3.0f}, {-.6f, 5.0f, -7.5f}, {3.5f, 4.4f, -4.4f}, {-6.6f, 6.3f, -5.6f}, {5.9f, 6.0f, -6.6f}, {.9f, 7.6f, -12.0f}, {-2.1f, 2.5f, -7.4f}};
    private static final float TAU = (float) (2 * Math.PI);
    private static final double CLOCK_WRAP = 200 * Math.PI;
    private static final int SHOTS = 5, STAR_COUNT = 70;
    private static final float AWAKE = 60;

    /** A shot on its way out: a beam, then a ring, a pillar of light and a comic word where it landed. */
    private static final class Shot {
        float age = 9;
        float[] from, to, normal;
        int word = -1, points;
        boolean pillar;
        float tilt;
    }

    private final Loader loader;
    private final Random random = new Random(7);
    private final Effects fx = new Effects();
    private final Bot[] bots = {
            new Bot(0, -1.35f, 0, .6f, 1.12f, .12f, random), new Bot(1, -4.75f, .9f, -3.1f, 1.0f, .45f, random),
            new Bot(2, 2.15f, 3.6f, -9.6f, 1.25f, -.12f, random), new Bot(3, 4.95f, .7f, -1.5f, 1.0f, -.5f, random)};
    private final float[] targetGone = new float[TARGETS.length], targetSpin = new float[TARGETS.length];
    private final Shot[] shots = new Shot[SHOTS];
    private final float[] stars = new float[STAR_COUNT * 4];
    private final float[] clouds = {-30, 17, -62, 15, 0, 6, 24, -66, 19, 1, 38, 15, -60, 13, 2, -58, 25, -70, 20, 3, 66, 28, -72, 18, 0};

    private Program sky, arena, wave, crystal, toon;
    private final int[] buffer = new int[10], count = new int[9];
    private int floorVertices;
    private float[] solids;
    private int faces, art, light, newLight;
    private int width = 1, height = 1;
    private float lensX = 1, lensY = 1;

    private int theme, wanted = -1;                          // wanted: the look that is being loaded or spreading
    private float spread = -1;                               // radius of the new look, -1 when none is spreading
    private float[] colours, newColours, sun;
    private float night, nightHere, dim = 1;
    private double clock;
    private float yaw, pitch, yawAim, pitchAim;
    private float aimX, aimY, gunX, gunY, kick, kickSpeed, inspect = 9, flash, cool;
    private float awake = AWAKE, nextShow = 5;
    private int combo;
    private float comboTime;
    private int nextShot;
    private float[] eye = {0, 1.9f, 9}, camera, view, muzzle = {0, 1, 5};
    private float[] gun;

    Scene(Loader loader) {
        this.loader = loader;
        for (int i = 0; i < SHOTS; i++) shots[i] = new Shot();
        for (int i = 0; i < stars.length; i++) stars[i] = random.nextFloat();
    }

    /** Creates all GL objects. Call once for each new context. */
    void load() {
        sky = new Program(Shaders.SKY_VS, Shaders.SKY_FS, "aPos:2");
        String[] a = {"aPos:3", "aNormal:3", "aUv:2", "aLocal:2", "aSize:2", "aKind:1"};
        arena = new Program(Shaders.ARENA_VS, Shaders.arena(false), a);
        wave = new Program(Shaders.ARENA_VS, Shaders.arena(true), a);
        crystal = new Program(Shaders.CRYSTAL_VS, Shaders.CRYSTAL_FS, "aPos:3", "aNormal:3", "aShade:2");
        toon = new Program(Shaders.TOON_VS, Shaders.TOON_FS, "aPos:3", "aNormal:3", "aColour:3", "aBone:1", "aUv:2");
        fx.load();
        GLES20.glGenBuffers(10, buffer, 0);
        ByteBuffer data = loader.bytes("world.bin").order(ByteOrder.LITTLE_ENDIAN);
        int parts = data.getInt();
        int[] fields = new int[parts];
        for (int i = 0; i < parts; i++) {
            count[i] = data.getInt();
            fields[i] = data.getInt();
        }
        for (int i = 0; i < parts; i++) {
            float[] v = new float[count[i] * fields[i]];
            for (int k = 0; k < v.length; k++) v[k] = data.getFloat();
            upload(buffer[i], v);
            if (i == ARENA) while (v[floorVertices * 13 + 12] == 3) floorVertices++;        // the floor comes first
        }
        solids = new float[data.getInt() * 6];
        for (int k = 0; k < solids.length; k++) solids[k] = data.getFloat();
        upload(buffer[9], new float[]{-1, -1, 1, -1, -1, 1, 1, 1});
        loader.request("faces.webp");
        loader.request("art.webp");
        loader.request(lightName(theme));
        colours = Theme.colours(theme);
        sun = Theme.sun(theme);
        night = theme == 2 ? 1 : 0;
        GLES20.glDepthFunc(GLES20.GL_LEQUAL);
        GLES20.glBlendFunc(GLES20.GL_ONE, GLES20.GL_ONE_MINUS_SRC_ALPHA);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
    }

    private static void upload(int buffer, float[] v) {
        FloatBuffer b = ByteBuffer.allocateDirect(v.length * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
        b.put(v).flip();
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, buffer);
        GLES20.glBufferData(GLES20.GL_ARRAY_BUFFER, v.length * 4, b, GLES20.GL_STATIC_DRAW);
    }

    private static String lightName(int theme) {
        return "light_" + theme + ".webp";
    }

    void resize(int w, int h) {
        width = Math.max(1, w);
        height = Math.max(1, h);
        float aspect = (float) width / height;
        lensY = aspect > 1 ? .47f : .80f;
        lensX = lensY * aspect;
    }

    private boolean portrait() {
        return height > width;
    }

    // ---- input -------------------------------------------------------------------------------------------------

    int theme() {
        return wanted >= 0 ? wanted : theme;
    }

    /** The look to start with. Call before {@link #load}. */
    void setTheme(int value) {
        theme = Math.floorMod(value, Theme.COUNT);
    }

    void setBrightness(float value) {
        dim = value;
    }

    /** The wallpaper has just come back on screen. */
    void wake() {
        awake = AWAKE;
        nextShow = 2.5f;
    }

    /** Sliding looks around and turns the blaster over. */
    void drag(float x, float y, float dx, float dy) {
        awake = AWAKE;
        yawAim = clamp(yawAim - dx / width * 1.1f, -.34f, .34f);
        pitchAim = clamp(pitchAim + dy / height * .5f, -.10f, .16f);
        if (Math.abs(dx) > width * .02f && inspect > 1.6f) inspect = 0;
    }

    void tap(float x, float y) {
        awake = AWAKE;
        nextShow = 9;
        shoot(x / width * 2 - 1, 1 - y / height * 2);
    }

    void doubleTap() {
        awake = AWAKE;
        nextTheme();
    }

    void nextTheme() {
        show(theme() + 1);
    }

    void show(int index) {
        index = Math.floorMod(index, Theme.COUNT);
        if (spread >= 0) finishWave();
        if (wanted >= 0) loader.drop(lightName(wanted));
        wanted = -1;
        if (index == theme) return;
        wanted = index;
        loader.request(lightName(index));
    }

    /** Fires at a point of the picture, -1..1 in both directions. */
    private void shoot(float sx, float sy) {
        if (cool > 0 || camera == null) return;
        cool = .16f;
        aimX = sx;
        aimY = sy;
        gunX += (sx - gunX) * .6f;
        gunY += (sy - gunY) * .6f;
        inspect = 9;
        float[] far = M4.point(camera, sx * lensX, sy * lensY, -1);
        float[] d = {far[0] - eye[0], far[1] - eye[1], far[2] - eye[2]};
        float n = (float) Math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
        for (int k = 0; k < 3; k++) d[k] /= n;

        float best = 60;
        int target = -1, bot = -1;
        float[] normal = {0, 0, 1};
        for (int i = 0; i < solids.length; i += 6) {
            float[] hit = box(d, i);
            if (hit != null && hit[0] < best) {
                best = hit[0];
                normal = new float[]{hit[1], hit[2], hit[3]};
            }
        }
        if (d[1] < 0 && -eye[1] / d[1] < best) {
            best = -eye[1] / d[1];
            normal = new float[]{0, 1, 0};
        }
        for (int i = 0; i < TARGETS.length; i++) {
            if (targetGone[i] > 0) continue;
            float t = near(d, TARGETS[i][0], targetHeight(i), TARGETS[i][2], .75f);
            if (t > 0 && t < best) {
                best = t;
                target = i;
            }
        }
        for (int i = 0; i < bots.length; i++) {
            if (!bots[i].whole()) continue;
            for (int k = 0; k < 3; k++) {
                float t = near(d, bots[i].x, bots[i].y + bots[i].height() + (.4f + k * .6f) * bots[i].size, bots[i].z, .58f * bots[i].size);
                if (t > 0 && t < best) {
                    best = t;
                    bot = i;
                    target = -1;
                }
            }
        }
        float[] at = {eye[0] + d[0] * best, eye[1] + d[1] * best, eye[2] + d[2] * best};
        Shot s = shots[nextShot];
        nextShot = (nextShot + 1) % SHOTS;
        s.age = 0;
        s.from = muzzle.clone();
        s.to = at;
        s.normal = target >= 0 || bot >= 0 ? new float[]{0, 0, 1} : normal;
        s.word = -1;
        s.points = 0;
        s.pillar = bot >= 0;
        s.tilt = (random.nextFloat() - .5f) * .3f;
        kickSpeed += 5.5f;
        flash = 1;
        fx.burst(at, 12, 3.2f, .7f, .20f, Effects.STAR, colours, Theme.SHINE * 3, 3);
        fx.burst(muzzle, 6, 1.4f, .4f, .10f, Effects.STAR, colours, Theme.SHINE * 3, 0);
        if (target < 0 && bot < 0) {
            fx.burst(at, 7, 2.4f, .9f, .13f, Effects.SHARD, colours, Theme.MID * 3, 7);
            return;
        }
        combo = comboTime > 0 ? combo + 1 : 1;
        comboTime = 3.2f;
        boolean great = combo % 5 == 0;
        s.points = great ? 7 : 6;
        s.word = great ? 5 : random.nextInt(5);
        if (target >= 0) {
            targetGone[target] = 2.6f;
            fx.burst(at, 16, 4f, 1.2f, .20f, Effects.SHARD, new float[]{1f, .30f, .22f}, 0, 7);
            fx.burst(at, 12, 3f, 1.2f, .15f, Effects.CONFETTI, colours, Theme.GLOW0 * 3, 3);
        } else {
            Bot b = bots[bot];
            b.pop();
            float[] c = {b.x, b.y + b.size, b.z};
            fx.burst(c, 22, 4.4f, 1.5f, .19f, Effects.BLOCK, BOT_COLOUR[b.kind], 0, 8);
            fx.burst(c, 14, 3.5f, 1.4f, .16f, Effects.CONFETTI, colours, Theme.GLOW0 * 3, 3);
            for (Bot o : bots) if (o != b) o.surprise();
        }
        if (great) {
            for (Bot b : bots) {
                b.party(4);
                b.hop(.8f);
            }
            for (int i = 0; i < 90; i++) {
                int c = (Theme.GLOW0 + random.nextInt(2)) * 3;
                fx.emit(-6 + 12 * random.nextFloat(), 5 + 3 * random.nextFloat(), -5 + 8 * random.nextFloat(), (random.nextFloat() - .5f), -.4f, 0, 3.4f, .17f, Effects.CONFETTI,
                        colours[c], colours[c + 1], colours[c + 2], .9f);
            }
        }
    }

    private static final float[][] BOT_COLOUR = {{.95f, .24f, .24f}, {.22f, .52f, 1f}, {1f, .78f, .15f}, {.62f, .34f, .98f}};

    /** Distance to a ball along the line of sight, -1 when it is missed. */
    private float near(float[] d, float x, float y, float z, float radius) {
        float ox = x - eye[0], oy = y - eye[1], oz = z - eye[2], t = ox * d[0] + oy * d[1] + oz * d[2];
        float m = ox * ox + oy * oy + oz * oz - t * t;
        return t > 0 && m < radius * radius ? t : -1;
    }

    /** Distance and normal where the line of sight enters a box, null when it is missed. */
    private float[] box(float[] d, int i) {
        float in = 0, out = 1e9f;
        int axis = -1;
        for (int k = 0; k < 3; k++) {
            float inv = 1 / (Math.abs(d[k]) < 1e-6f ? 1e-6f : d[k]);
            float a = (solids[i + k * 2] - eye[k]) * inv, b = (solids[i + k * 2 + 1] - eye[k]) * inv;
            if (Math.min(a, b) > in) {
                in = Math.min(a, b);
                axis = k;
            }
            out = Math.min(out, Math.max(a, b));
        }
        if (axis < 0 || in > out) return null;
        return new float[]{in, axis == 0 ? -Math.signum(d[0]) : 0, axis == 1 ? -Math.signum(d[1]) : 0, axis == 2 ? -Math.signum(d[2]) : 0};
    }

    private float targetHeight(int i) {
        return TARGETS[i][1] + .16f * sin(clock * 1.1 + i * 1.9);
    }

    // ---- time --------------------------------------------------------------------------------------------------

    void draw(float dt) {
        dt = clamp(dt, 0, .1f);
        receive();
        step(dt);
        render();
    }

    private void receive() {
        if (faces == 0 && (faces = loader.take("faces.webp")) != 0) smoothFar(faces);
        if (art == 0 && (art = loader.take("art.webp")) != 0) smoothFar(art);
        if (light == 0) light = loader.take(lightName(theme));
        else if (wanted >= 0 && spread < 0 && (newLight = loader.take(lightName(wanted))) != 0) {
            newColours = Theme.colours(wanted);
            spread = 0;
            for (Bot b : bots) b.hop(.7f);
            if (inspect > 1.6f) inspect = 0;
        }
    }

    private static void smoothFar(int texture) {
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, texture);
        GLES20.glGenerateMipmap(GLES20.GL_TEXTURE_2D);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR_MIPMAP_LINEAR);
    }

    private void finishWave() {
        GLES20.glDeleteTextures(1, new int[]{light}, 0);
        light = newLight;
        newLight = 0;
        theme = wanted;
        colours = newColours;
        sun = Theme.sun(theme);
        night = theme == 2 ? 1 : 0;
        wanted = -1;
        spread = -1;
    }

    private void step(float dt) {
        clock = (clock + dt) % CLOCK_WRAP;
        awake = Math.max(0, awake - dt);
        boolean lively = awake > 0;
        cool -= dt;
        flash = Math.max(0, flash - dt * 4);
        if ((comboTime -= dt) <= 0) combo = 0;
        if (spread >= 0) {
            spread += dt * (6 + spread * 1.6f);
            if (spread > 55) finishWave();
        }
        if (lively && (nextShow -= dt) <= 0 && spread < 0) {              // plays by itself for a minute, then rests
            nextShow = 6 + 4 * random.nextFloat();
            if (random.nextInt(3) == 0) inspect = 0;
            else showShot();
        }
        for (int i = 0; i < bots.length; i++) {
            Bot b = bots[i];
            int event = b.step(dt, lively, clock);
            if (event == 1) fx.burst(new float[]{b.x, b.y + .05f, b.z}, 5, 1.1f, .5f, .13f, Effects.DUST, colours, Theme.CLOUD * 3, 0);
            if (event == 2) fx.burst(new float[]{b.x, b.y + b.size, b.z}, 14, 2.6f, .8f, .24f, Effects.STAR, colours, Theme.SHINE * 3, 0);
        }
        for (int i = 0; i < TARGETS.length; i++) {
            boolean was = targetGone[i] > 0;
            targetGone[i] = Math.max(0, targetGone[i] - dt);
            if (was && targetGone[i] == 0) targetSpin[i] = 1;
            targetSpin[i] = Math.max(0, targetSpin[i] - dt * 1.2f);
        }
        yawAim -= yawAim * Math.min(1, dt * .35f);
        pitchAim -= pitchAim * Math.min(1, dt * .35f);
        yaw += (yawAim - yaw) * Math.min(1, dt * 6);
        pitch += (pitchAim - pitch) * Math.min(1, dt * 6);
        float ease = Math.min(1, dt * (cool > -.5f ? 14 : 1.2f));
        gunX += ((cool > -.9f ? aimX : 0) - gunX) * ease;
        gunY += ((cool > -.9f ? aimY : 0) - gunY) * ease;
        for (float left = dt; left > 0; left -= .008f) {                  // small steps: a stiff spring blows up in large ones
            float t = Math.min(left, .008f);
            kickSpeed += t * (-190 * kick - 17 * kickSpeed);
            kick += kickSpeed * t;
        }
        inspect += dt;

        // sparkles rise from the crystals, fewer when resting
        if (random.nextFloat() < dt * (lively ? 16 : 7)) {
            float[] at = M4.point(gun == null ? M4.identity() : M4.times(camera, gun), (random.nextFloat() - .5f) * .4f, (random.nextFloat() - .5f) * .4f, .5f - 2.6f * random.nextFloat());
            fx.emit(at[0], at[1], at[2], (random.nextFloat() - .5f) * .25f, .10f + .2f * random.nextFloat(), 0, 1.3f, .035f + .05f * random.nextFloat(), Effects.STAR,
                    colours[Theme.SHINE * 3], colours[Theme.SHINE * 3 + 1], colours[Theme.SHINE * 3 + 2], -.05f);
        }
        if (random.nextFloat() < dt * 8) {
            int c = (Theme.GLOW0 + random.nextInt(2)) * 3;
            fx.emit(-8 + 16 * random.nextFloat(), .2f + 3 * random.nextFloat(), -10 + 14 * random.nextFloat(), .1f, .12f + .15f * random.nextFloat(), 0, 5f, .07f + .08f * random.nextFloat(),
                    Effects.DUST, colours[c], colours[c + 1], colours[c + 2], -.01f);
        }
        for (Shot s : shots) s.age += dt;
        fx.step(dt);

        float swayX = .16f * sin(clock * .21), swayY = .05f * sin(clock * .33);
        eye = new float[]{swayX + yaw * -2.2f, 1.9f + swayY + (portrait() ? .25f : 0), 9f};
        camera = M4.times(M4.move(eye[0], eye[1], eye[2]), M4.times(M4.turnY(yaw - swayX * .06f), M4.turnX((portrait() ? .10f : .115f) + pitch + kick * .012f)));
        view = M4.times(M4.perspective(lensY, (float) width / height, .2f, 120), M4.back(camera));
        aimGun();
    }

    /** Shoots at a target nobody has touched for a while. */
    private void showShot() {
        int i = random.nextInt(TARGETS.length);
        if (targetGone[i] > 0) return;
        float[] p = M4.point(M4.back(camera), TARGETS[i][0], targetHeight(i), TARGETS[i][2]);
        float x = p[0] / -p[2] / lensX, y = p[1] / -p[2] / lensY;
        if (Math.abs(x) < .95f && Math.abs(y) < .9f) shoot(x, y);
    }

    /** Places the blaster in view space, pointing where the last shot went. */
    private void aimGun() {
        boolean p = portrait();
        float t = Bot.smooth(inspect / 1.5f), show = (float) Math.sin(Math.PI * Bot.smooth(inspect / 1.5f));
        float x = (p ? .40f : .86f) - .30f * show, y = (p ? -.92f : -.60f) + .015f * sin(clock * 1.3) + .06f * show, z = -2.05f + kick * .30f - .1f * show;
        float turnY = (p ? .20f : .22f) - gunX * lensX * .30f + .012f * sin(clock * .9) + .5f * show, turnX = (p ? .18f : .13f) + gunY * lensY * .30f + kick * .20f + .25f * show;
        gun = M4.times(M4.move(x, y, z), M4.times(M4.turnY(turnY), M4.times(M4.turnX(turnX), M4.turnZ(-TAU * t + .05f * sin(clock * .7)))));
        gun = M4.times(gun, M4.scale(p ? .62f : .76f, p ? .62f : .76f, p ? .62f : .76f));
        muzzle = M4.point(M4.times(camera, gun), 0, .02f, -2.3f);
    }

    // ---- picture -----------------------------------------------------------------------------------------------

    private void render() {
        GLES20.glViewport(0, 0, width, height);
        GLES20.glDepthMask(true);
        GLES20.glClearColor(0, 0, 0, 1);
        GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT | GLES20.GL_DEPTH_BUFFER_BIT);
        if (light == 0 || faces == 0 || art == 0) return;                 // a moment of black while the pictures are decoded
        float pixels = height / lensY * .5f;
        float far = spread < 0 ? 0 : Bot.smooth((spread - 8) / 34), close = spread < 0 ? 0 : Bot.smooth(spread / 7);
        float[] here = spread < 0 ? colours : Theme.mix(colours, newColours, close), there = spread < 0 ? colours : Theme.mix(colours, newColours, far);
        float[] hereSun = sun;
        if (spread >= 0) hereSun = Theme.mix(sun, Theme.sun(wanted), close);
        nightHere = spread < 0 ? night : night + ((wanted == 2 ? 1 : 0) - night) * far;

        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        GLES20.glDisable(GLES20.GL_BLEND);
        sky.use(buffer[9]);
        sky.vectors("uT", there);
        sky.set("uSun", hereSun[0], hereSun[1], hereSun[2]);
        sky.matrix("uEye", turnOnly(camera));
        sky.set("uLens", lensX, lensY, 0);
        sky.set("uNight", nightHere);
        sky.set("uDim", dim);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
        GLES20.glEnable(GLES20.GL_BLEND);
        farAway(there, nightHere, pixels);

        // floor, then upside-down copies as reflections, then the floor's depth again
        GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glDepthMask(false);
        GLES20.glEnable(GLES20.GL_DEPTH_TEST);
        useArena();
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, floorVertices);
        GLES20.glDepthMask(true);
        GLES20.glEnable(GLES20.GL_BLEND);
        float mirror = .20f + .16f * nightHere;
        float[] flip = M4.scale(1, -1, 1);
        useCrystal(buffer[CLUSTERS], flip, view, here, hereSun, eye, mirror, 0, 0, 1);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, count[CLUSTERS]);
        useToon(view, here, hereSun, eye);
        drawBot(bots[0], mirror, true);
        drawBot(bots[1], mirror, true);
        drawBot(bots[3], mirror, true);
        GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glClear(GLES20.GL_DEPTH_BUFFER_BIT);
        useArena();
        GLES20.glColorMask(false, false, false, false);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, floorVertices);
        GLES20.glColorMask(true, true, true, true);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, floorVertices, count[ARENA] - floorVertices);

        useCrystal(buffer[CLUSTERS], M4.identity(), view, here, hereSun, eye, 1, 0, 0, 1);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, count[CLUSTERS]);
        GLES20.glEnable(GLES20.GL_BLEND);
        GLES20.glDepthMask(false);
        for (Bot b : bots) shadow(b);
        fx.flushQuads(view, 1);
        GLES20.glDepthMask(true);
        GLES20.glDisable(GLES20.GL_BLEND);
        useToon(view, here, hereSun, eye);
        for (Bot b : bots) drawBot(b, 1, false);
        for (int i = 0; i < TARGETS.length; i++) drawTarget(i);

        GLES20.glEnable(GLES20.GL_BLEND);
        GLES20.glDepthMask(false);
        glows(here, nightHere);
        for (Shot s : shots) shot(s, here);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, art);
        fx.flushQuads(view, .55f + .45f * dim);
        fx.collect(camera);
        fx.flushPoints(view, pixels, .4f + .6f * dim);

        blaster(here, hereSun);
        GLES20.glDepthMask(false);
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        for (Shot s : shots) words(s);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, art);
        fx.flushQuads(view, .55f + .45f * dim);
    }

    private void useArena() {
        Program p = spread >= 0 ? wave : arena;
        p.use(buffer[ARENA]);
        p.matrix("uView", view);
        p.vectors("uT", colours);
        p.set("uCam", eye[0], eye[1], eye[2]);
        p.set("uTime", (float) clock);
        p.set("uNight", nightHere);
        p.set("uDim", dim);
        p.unit("uLight", 0);
        if (spread >= 0) {
            p.vectors("uN", newColours);
            p.set("uWave", spread);
            p.unit("uNew", 1);
            GLES20.glActiveTexture(GLES20.GL_TEXTURE1);
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, newLight);
        }
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, light);
    }

    private void useCrystal(int vertices, float[] model, float[] v, float[] c, float[] s, float[] from, float alpha, float grow, float hot, float far) {
        crystal.use(vertices);
        crystal.matrix("uView", v);
        crystal.matrix("uModel", model);
        crystal.vectors("uT", c);
        crystal.set("uCam", from[0], from[1], from[2]);
        crystal.set("uSun", s[0], s[1], s[2]);
        crystal.set("uTime", (float) clock);
        crystal.set("uAlpha", alpha);
        crystal.set("uGrow", grow);
        crystal.set("uFlash", hot);
        crystal.set("uFar", far);
        crystal.set("uSpin", yaw * 2);
        crystal.set("uDim", dim);
    }

    private void useToon(float[] v, float[] c, float[] s, float[] from) {
        toon.use(buffer[BOTS]);
        toon.matrix("uView", v);
        toon.vectors("uT", c);
        toon.set("uCam", from[0], from[1], from[2]);
        toon.set("uSun", s[0], s[1], s[2]);
        toon.set("uDim", dim);
        toon.set("uFace", 0);
        toon.unit("uFaces", 0);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, faces);
    }

    private void drawBot(Bot b, float alpha, boolean mirrored) {
        float[] bones = b.bones;
        if (mirrored) {
            bones = bones.clone();
            for (int i = 1; i < bones.length; i += 4) bones[i] = -bones[i];
        }
        int n = count[BOTS + b.kind];
        toon.use(buffer[BOTS + b.kind]);
        toon.matrix("uBone", bones);
        toon.set("uAlpha", alpha);
        toon.set("uFlash", b.flash);
        toon.set("uFace", b.face(clock));
        if (!mirrored) outline(n, .012f + .0016f * Math.abs(b.z - 9));
        toon.set("uGrow", 0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, n);
    }

    /** An ink line: the back faces of a slightly larger copy. */
    private void outline(int n, float width) {
        toon.set("uGrow", width);
        GLES20.glEnable(GLES20.GL_CULL_FACE);
        GLES20.glCullFace(GLES20.GL_FRONT);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, n);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
    }

    private void drawTarget(int i) {
        if (targetGone[i] > 0) return;
        float grow = 1 - targetSpin[i] * targetSpin[i], a = .28f * sin(clock * .8 + i) + targetSpin[i] * TAU * 1.5f;
        float s = 1.05f * Math.max(.02f, grow);
        float[] face = M4.turnY((float) Math.atan2(eye[0] - TARGETS[i][0], eye[2] - TARGETS[i][2]) + a);
        float[] m = M4.times(M4.move(TARGETS[i][0], targetHeight(i), TARGETS[i][2]), M4.times(face, M4.times(M4.turnX(-.12f), M4.scale(s, s, s))));
        float[] bones = new float[96];
        System.arraycopy(m, 0, bones, 0, 16);
        toon.use(buffer[TARGET]);
        toon.matrix("uBone", bones);
        toon.set("uAlpha", 1);
        toon.set("uFlash", targetSpin[i] * .3f);
        outline(count[TARGET], .016f + .0016f * Math.abs(TARGETS[i][2] - 9));
        toon.set("uGrow", 0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, count[TARGET]);
    }

    private void shadow(Bot b) {
        float k = 1 / (1 + b.height() * .9f), s = .62f * b.size * (b.whole() ? 1 : 1.35f);
        fx.quad(Effects.SHADOW, new float[]{b.x, b.y + .012f, b.z}, new float[]{s, 0, 0}, new float[]{0, 0, -s * .75f}, 0, 0, .02f, (b.whole() ? .55f : .3f) * k);
    }

    /** Clouds or stars behind everything. */
    private void farAway(float[] c, float dark, float pixels) {
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, art);
        int k = Theme.CLOUD * 3;
        for (int i = 0; i < clouds.length; i += 5) {
            float x = (clouds[i] + (float) clock * .22f + 400) % 150 - 75, s = clouds[i + 3], a = (1 - .45f * dark) * clamp((75 - Math.abs(x)) / 14, 0, 1);
            fx.picture(Effects.CLOUD, 8 + (int) clouds[i + 4], new float[]{x, clouds[i + 1], clouds[i + 2]}, new float[]{s, 0, 0}, new float[]{0, s * .5f, 0}, c[k] * a, c[k + 1] * a, c[k + 2] * a, a);
        }
        fx.flushQuads(view, dim);
        if (dark > .02f) {
            for (int i = 0; i < stars.length; i += 4) {
                float a = dark * (.4f + .6f * Math.max(0, sin(clock * (.6 + stars[i + 2]) + i)));
                fx.point(-70 + 140 * stars[i], 6 + 52 * stars[i + 1], -80, .6f + 1.1f * stars[i + 3] * stars[i + 3], Effects.STAR, a * .9f, a * .95f, a, 0);
            }
            fx.flushPoints(view, pixels, dim);
        }
    }

    private static final float[][] LAMPS = {{-6.4f, .7f, -.9f, 2.2f, 0}, {6.9f, .8f, -1.2f, 2.4f, 0}, {-3.9f, .5f, -8.4f, 1.8f, 0}, {4.6f, .6f, -8.6f, 2.0f, 0}, {0, .8f, -16.5f, 2.6f, 0}, {8f, 8.1f, -8.4f, 1.7f, 0},
            {-4.7f, .8f, -1.95f, 1.5f, 0}, {5.1f, .6f, -.55f, 1.4f, 1}, {-7.4f, 6f, -4.55f, 2.2f, 1}, {6.4f, 5.5f, -2.15f, 2.2f, 1}, {.4f, 5.5f, -13.7f, 3.0f, 0}, {2.2f, 3.5f, -8.5f, 1.6f, 1}};

    private void glows(float[] c, float dark) {
        float[] right = {camera[0], camera[1], camera[2]}, up = {camera[4], camera[5], camera[6]};
        for (int i = 0; i < LAMPS.length; i++) {
            float[] l = LAMPS[i];
            int k = i < 6 ? Theme.MID * 3 : (Theme.GLOW0 + (int) l[4]) * 3;
            float a = (.13f + .34f * dark) * (1 + .15f * sin(clock * 1.4 + i)), s = l[3];
            fx.quad(Effects.GLOW, new float[]{l[0], l[1], l[2] + .3f}, times(right, s), times(up, s), c[k] * a, c[k + 1] * a, c[k + 2] * a, 0);
        }
        int k = Theme.SUN * 3;
        for (int i = 0; i < 4; i++) {                                     // broad shafts of light between the towers
            float a = (.050f + .02f * sin(clock * .3 + i * 2)) * (1 - .4f * dark), x = -5 + i * 3.6f, lean = sun[0] * 9;
            fx.beam(Effects.SHAFT, eye, new float[]{x - lean * .3f, 0, -5 - i}, new float[]{x + lean, 13, -8 - i}, .9f + .3f * (i % 2), c[k] * a, c[k + 1] * a, c[k + 2] * a);
        }
    }

    private void shot(Shot s, float[] c) {
        if (s.age > 1) return;
        int m = Theme.MID * 3, w = Theme.SHINE * 3;
        float a = Math.max(0, 1 - s.age / .38f), thin = a * a;
        if (a > 0) {
            fx.beam(Effects.BEAM, eye, s.from, s.to, .05f + .16f * thin, c[m] * a * .9f, c[m + 1] * a * .9f, c[m + 2] * a * .9f);
            fx.beam(Effects.BEAM, eye, s.from, s.to, .02f + .05f * thin, c[w] * a, c[w + 1] * a, c[w + 2] * a);
        }
        float[] right = {camera[0], camera[1], camera[2]}, up = {camera[4], camera[5], camera[6]};
        float g = Math.max(0, 1 - s.age / .5f), q = .5f + 1.2f * s.age;
        fx.quad(Effects.GLOW, s.to, times(right, q), times(up, q), c[m] * g * .7f, c[m + 1] * g * .7f, c[m + 2] * g * .7f, 0);
        float r = Bot.smooth(s.age / .6f) * (s.pillar ? 2.0f : 1.1f), f = Math.max(0, 1 - s.age / .6f);
        float[] n = s.normal, u = Math.abs(n[1]) > .5f ? new float[]{1, 0, 0} : new float[]{n[2], 0, -n[0]}, v = Math.abs(n[1]) > .5f ? new float[]{0, 0, 1} : new float[]{0, 1, 0};
        float[] at = {s.to[0] + n[0] * .04f, s.to[1] + n[1] * .04f, s.to[2] + n[2] * .04f};
        fx.quad(Effects.RING, at, times(u, r), times(v, r), c[w] * f * .8f, c[w + 1] * f * .8f, c[w + 2] * f * .8f, 0);
        if (s.pillar) {                                                   // the column of light from the clip, softer
            float p = Bot.smooth(s.age / .08f) * Math.max(0, 1 - s.age / .75f);
            float[] low = {s.to[0], 0, s.to[2]}, high = {s.to[0], 16, s.to[2]};
            fx.beam(Effects.BEAM, eye, low, high, .5f + .5f * p, c[m] * p * .55f, c[m + 1] * p * .55f, c[m + 2] * p * .55f);
            fx.beam(Effects.BEAM, eye, low, high, .2f + .25f * p, c[w] * p * .5f, c[w + 1] * p * .5f, c[w + 2] * p * .5f);
            fx.quad(Effects.RING, new float[]{s.to[0], .05f, s.to[2]}, new float[]{r * 1.3f, 0, 0}, new float[]{0, 0, r * 1.3f}, c[m] * f, c[m + 1] * f, c[m + 2] * f, 0);
        }
    }

    private void words(Shot s) {
        if (s.word < 0 || s.age > 1.25f) return;
        float dist = Math.abs(s.to[2] - eye[2]), size = dist * .13f * (portrait() ? 1.25f : 1);
        float in = Math.min(1, s.age / .16f), pop = in < 1 ? in * 1.18f : 1 + .18f * Math.max(0, 1 - (s.age - .16f) / .12f), a = clamp((1.25f - s.age) / .25f, 0, 1);
        float[] right = {camera[0], camera[1], camera[2]}, up = {camera[4], camera[5], camera[6]};
        float cs = (float) Math.cos(s.tilt), sn = (float) Math.sin(s.tilt);
        float[] u = new float[3], v = new float[3], c = new float[3], d = new float[3];
        for (int k = 0; k < 3; k++) {
            u[k] = (right[k] * cs + up[k] * sn) * size * pop;
            v[k] = (up[k] * cs - right[k] * sn) * size * pop * .5f;
            c[k] = s.to[k] + up[k] * size * (.55f + .25f * s.age);
            d[k] = s.to[k] + right[k] * size * .55f + up[k] * size * (.05f + .55f * s.age);
        }
        fx.picture(Effects.PICTURE, s.word, c, u, v, a, a, a, a);
        fx.picture(Effects.PICTURE, s.points, d, times(u, .55f), times(v, .55f), a, a, a, a);
    }

    /** Drawn last with a fresh depth buffer, so it never cuts into the arena. */
    private void blaster(float[] c, float[] s) {
        GLES20.glDepthMask(true);
        GLES20.glClear(GLES20.GL_DEPTH_BUFFER_BIT);
        GLES20.glDisable(GLES20.GL_BLEND);
        float[] m = M4.times(camera, gun), hands = M4.times(camera, M4.times(M4.move(0, 0, 0), withoutRoll()));
        useCrystal(buffer[BLASTER], m, view, c, s, eye, 1, .011f, 0, 0);
        GLES20.glEnable(GLES20.GL_CULL_FACE);
        GLES20.glCullFace(GLES20.GL_FRONT);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, count[BLASTER]);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
        useCrystal(buffer[BLASTER], m, view, c, s, eye, 1, 0, flash * .55f, 0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, count[BLASTER]);
        useToon(view, c, s, eye);
        toon.use(buffer[ARM]);
        float[] bones = new float[96];
        System.arraycopy(hands, 0, bones, 0, 16);
        toon.matrix("uBone", bones);
        toon.set("uAlpha", 1);
        toon.set("uFlash", 0);
        outline(count[ARM], .010f);
        toon.set("uGrow", 0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, count[ARM]);

        // a ribbon of light winds round the barrel, as in the clip
        GLES20.glEnable(GLES20.GL_BLEND);
        GLES20.glDepthMask(false);
        int w = Theme.SHINE * 3, g = Theme.MID * 3;
        float[] last = null;
        for (int i = 0; i <= 26; i++) {
            float t = i / 26f, a = t * 9.5f - (float) (clock * 1.8 % TAU), r = .24f + .10f * (float) Math.sin(t * Math.PI);
            float[] p = M4.point(m, r * (float) Math.cos(a), r * (float) Math.sin(a) * .9f, .35f - 2.7f * t);
            if (last != null) {
                float f = (float) Math.sin(t * Math.PI) * (.30f + .5f * flash) * (.6f + .4f * sin(clock * 2 - t * 9));
                float[] from = {last[0] * 1.35f - p[0] * .35f, last[1] * 1.35f - p[1] * .35f, last[2] * 1.35f - p[2] * .35f}, to = {p[0] * 1.35f - last[0] * .35f, p[1] * 1.35f - last[1] * .35f, p[2] * 1.35f - last[2] * .35f};
                fx.beam(Effects.BEAM, eye, from, to, .022f, c[w] * f, c[w + 1] * f, c[w + 2] * f);
            }
            last = p;
        }
        float[] right = {camera[0], camera[1], camera[2]}, up = {camera[4], camera[5], camera[6]};
        float glow = .16f + .05f * sin(clock * 2.2) + .75f * flash, size = .30f + .35f * flash;
        fx.quad(Effects.GLOW, muzzle, times(right, size), times(up, size), c[g] * glow, c[g + 1] * glow, c[g + 2] * glow, 0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, art);
        fx.flushQuads(view, .5f + .5f * dim);
    }

    /** The hand follows the blaster but lets it spin. */
    private float[] withoutRoll() {
        float[] m = gun.clone();
        if (inspect > 1.6f) return m;
        float t = Bot.smooth(inspect / 1.5f);
        return M4.times(m, M4.times(M4.turnZ(TAU * t), M4.move(0, -.5f * (float) Math.sin(Math.PI * t), .1f)));
    }

    // ---- helpers -----------------------------------------------------------------------------------------------

    private static float[] turnOnly(float[] m) {
        float[] r = m.clone();
        r[12] = r[13] = r[14] = 0;
        return r;
    }

    private static float[] times(float[] v, float s) {
        return new float[]{v[0] * s, v[1] * s, v[2] * s};
    }

    private static float sin(double x) {
        return (float) Math.sin(x);
    }

    private static float clamp(float x, float low, float high) {
        return Math.max(low, Math.min(high, x));
    }
}
