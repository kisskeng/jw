package com.jw.snowtrip;

import android.opengl.GLES20;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * A winter journey: five painted places, the family as anime figures, and the car that takes them from one place to the next.
 * The light follows the clock; the journey follows the car. Only GLES20 is used, so it also runs on a desktop.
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

    static final int PLACES = 5;
    private static final int VILLAGE = 0, LAKE = 1, CASTLE = 2, SLIDE = 3, FIELD = 4;
    private static final int STAY = 0, LEAVE = 1, RIDE = 2, ARRIVE = 3;
    private static final String[] COMMON = {"bits.webp", "car.webp", "wheel.webp", "eyes.webp", "cloud_0.webp", "cloud_1.webp"};
    private static final int BITS = 0, CAR = 1, WHEEL = 2, EYES = 3, CLOUD = 4;
    private static final int FAR = 0, MID = 1, GLOW = 2, NEAR = 3, NEAR_GLOW = 4, PEOPLE = 5;
    private static final float WIDE = 2400f, HIGH = 1080f, NEAR_HIGH = 330f;     // pixels of a rendered place
    private static final float NEXT = .90f, NEAR_NEXT = 1.4f;                     // distance to the next place, in widths
    private static final float CAR_W = 1150f, CAR_H = 540f, AXLE_Y = 456f, REAR = 248f, FRONT = 904f, TYRE = 84f;
    private static final float TAU = (float) (2 * Math.PI);
    private static final int FLAKES = 120, STARS = 70, SPARKS = 420, CREST = 65;
    private static final float AUTO_TRIP = 240f;                                   // seconds at one place, then the trip goes on by itself
    private static final double CLOCK_WRAP = 400 * Math.PI;

    /** Light of the day: hour, sky top rgb, sky low rgb, tint rgb, lamps, northern lights. */
    private static final float[][] DAY = {
            {0f, .035f, .065f, .22f, .13f, .23f, .47f, .31f, .39f, .70f, 1f, 1f},
            {5.0f, .05f, .08f, .25f, .20f, .27f, .52f, .34f, .40f, .70f, 1f, .8f},
            {6.2f, .33f, .43f, .77f, 1f, .72f, .66f, .84f, .74f, .88f, .60f, 0f},
            {7.6f, .30f, .62f, .95f, 1f, .89f, .78f, 1f, .96f, .92f, .22f, 0f},
            {12f, .20f, .55f, .94f, .74f, .91f, 1f, 1f, 1f, 1f, .14f, 0f},
            {15.8f, .27f, .59f, .93f, 1f, .90f, .76f, 1f, .975f, .93f, .22f, 0f},
            {17.3f, .36f, .40f, .77f, 1f, .66f, .46f, 1f, .81f, .74f, .65f, 0f},
            {18.4f, .17f, .16f, .45f, .92f, .48f, .52f, .62f, .53f, .77f, .95f, .1f},
            {19.6f, .05f, .08f, .26f, .18f, .26f, .54f, .33f, .40f, .70f, 1f, .9f},
            {24f, .035f, .065f, .22f, .13f, .23f, .47f, .31f, .39f, .70f, 1f, 1f}};

    /** Middle of each group as part of the width, how deep it stands, and its size: landscape, then portrait. */
    private static final float[][] STAND = {
            {.50f, .78f, .50f, 1.18f}, {.255f, .80f, .235f, 1.12f}, {.755f, .80f, .735f, 1.12f},
            {.50f, .77f, .50f, 1.20f}, {.47f, .74f, .50f, .97f}, {.50f, .76f, .50f, .88f}};
    /** Chimneys: place, x and y as part of the picture. */
    private static final float[][] SMOKE = {
            {0, 0.204f, 0.328f}, {0, 0.418f, 0.425f}, {0, 0.651f, 0.422f}, {0, 0.886f, 0.309f}, {1, 0.242f, 0.378f}, {3, 0.342f, 0.370f}, {4, 0.177f, 0.360f}};
    private static final float TRACK = .40f;                                       // height of the railway on the viaduct

    /** The pictures of one place. n counts all places passed, so it can grow without end. */
    private final class Set {
        final int n, place;
        final Group[] group;
        final String[] file;
        final int[] texture;
        int ready;
        float shown;

        Set(int n) {
            this.n = n;
            place = ((n % PLACES) + PLACES) % PLACES;
            group = groups.get(place).toArray(new Group[0]);
            file = new String[PEOPLE + group.length];
            texture = new int[file.length];
            String[] layer = {"far_", "mid_", "mid_glow_", "near_", "near_glow_"};
            for (int i = 0; i < PEOPLE; i++) file[i] = layer[i] + place + ".webp";
            for (int i = 0; i < group.length; i++) file[PEOPLE + i] = group[i].file;
            for (String f : file) loader.request(f);
        }

        void load() {
            if (ready < file.length && (texture[ready] = loader.take(file[ready])) != 0) ready++;     // one a frame: no hitch
        }

        boolean complete() {
            return ready == file.length;
        }

        void free() {
            for (int i = ready; i < file.length; i++) loader.drop(file[i]);
            if (ready > 0) GLES20.glDeleteTextures(ready, texture, 0);
            ready = 0;
        }
    }

    private final Loader loader;
    private final Random random = new Random(12);
    private final List<List<Group>> groups = new ArrayList<>();
    private final float[][] crest = new float[PLACES][CREST];     // height of the snow in front, picture rows
    private Draw draw;
    private final int[] common = new int[COMMON.length];
    private float eyesW = 1, eyesH = 1;

    private int width = 1, height = 1;
    private float unit = 1, zoom = 1, floor = 1, span = 1;         // zoom: screen pixels per picture pixel; floor: bottom of the pictures
    private Set here, next;
    private double at;                                             // where we are on the journey, in places
    private float pace;                                            // places per second
    private int state = STAY;
    private float since;                                           // seconds in this state
    private boolean boost;
    private double clock;
    private float hour = 12f;
    private final float[] light = new float[11];
    private float dark, darkTarget;                                // 1 = the car is in a tunnel or garage
    private float kmh;
    private boolean moving, known;                                 // of the real car; known = GPS tells the speed
    private float side, push;
    private float awake = 40f;                                     // seconds of livelier play left after a touch
    private float look, lookTarget;                                // -1..1
    private float party;                                           // lamps shine brighter
    private float beam;                                            // headlights
    private float carX, carHop, carHopSpeed, wheel;
    private float slide, slideSpeed;                               // the snow tube: 0 = home, 1 = gone down to the left, -1 = still up on the right
    private boolean sliding;
    private float nextFun = 8f, nextStar = 14f, nextSmoke;
    private int cheers;
    private float speedPx;                                         // how fast the ground passes, screen pixels per second

    private final float[] flake = new float[FLAKES * 4];           // x, y, size, phase
    private final float[] star = new float[STARS * 3];
    private final float[] cloud = {.10f, .17f, .95f, .46f, .09f, .62f, .78f, .21f, 1.15f, 1.08f, .30f, .55f};
    private final float[] spark = new float[SPARKS * 13];          // x y vx vy life span size kind turn r g b light
    private int nextSpark;

    Scene(Loader loader) {
        this.loader = loader;
        fill(flake);
        fill(star);
        light();
    }

    /** Creates all GL objects. Call once for each new context. */
    void load() {
        draw = new Draw();
        for (String name : COMMON) loader.request(name);
        for (int i = 0; i < PLACES; i++) groups.add(new ArrayList<>());
        Group last = null;
        for (String line : loader.text("family.txt").split("\n")) {
            String[] p = line.trim().split(" ");
            if (p[0].equals("sprite")) {
                last = new Group(p[2] + ".webp", num(p[3]), num(p[4]), random);
                groups.get(Integer.parseInt(p[1])).add(last);
            } else if (p[0].equals("face") && last != null) {
                Group.Face f = new Group.Face();
                f.who = p[1];
                f.cx = num(p[2]);
                f.cy = num(p[3]);
                f.size = num(p[4]);
                f.px = num(p[5]);
                f.py = num(p[6]);
                f.pw = num(p[7]);
                f.ph = num(p[8]);
                f.bx = num(p[9]);
                f.by = num(p[10]);
                f.jx = num(p[11]);
                f.jy = num(p[12]);
                f.phase = random.nextFloat() * TAU;
                f.wait = 1 + 3 * random.nextFloat();
                last.faces.add(f);
            } else if (p[0].equals("eyes")) {
                eyesW = num(p[1]);
                eyesH = num(p[2]);
            }
        }
        String[] rows = loader.text("crest.txt").trim().split("\n");
        for (int i = 0; i < PLACES; i++) {
            String[] v = rows[i].trim().split(" ");
            for (int k = 0; k < CREST; k++) crest[i][k] = num(v[k]);
        }
    }

    void resize(int w, int h) {
        width = Math.max(1, w);
        height = Math.max(1, h);
        unit = Math.min(width, height) / 1080f;
        zoom = portrait() ? 1.30f * width / 1080f : Math.max(height / HIGH, width / 2130f);
        floor = height * (portrait() ? .865f : 1f);
        span = WIDE * zoom;
        draw.size(width, height);
        place();
    }

    // ---- what the owner and the car do -------------------------------------------------------------------------

    /** Goes to a place at once, without a journey. */
    void setScene(int place) {
        if (here != null) here.free();
        if (next != null) next.free();
        next = null;
        here = new Set(((place % PLACES) + PLACES) % PLACES);
        at = here.n;
        pace = 0;
        carX = 1e6f;                                               // the car has just left; the family comes out of the snow
        arrive();
        since = .9f;
        place();
    }

    /** The place on the screen, or the one we are driving to. */
    int scene() {
        return next != null && state != STAY && state != ARRIVE ? next.place : here.place;
    }

    void show(int place) {
        if (place != scene()) setScene(place);
    }

    void nextScene() {
        if (state == STAY || state == ARRIVE) depart();
    }

    void setHour(float h) {
        hour = h;
    }

    void setDark(float d) {
        darkTarget = d;
    }

    /** Speed below 0 means unknown. right and forward are accelerations in m/s². */
    void setCar(float speed, boolean isMoving, float right, float forward) {
        known = speed >= 0;
        kmh = Math.max(0, speed);
        moving = isMoving;
        side = clamp(right, -4, 4);
        push = clamp(forward, -4, 4);
    }

    void wake() {
        awake = Math.max(awake, 25f);
    }

    void press(float x, float y) {
        awake = 60f;
    }

    void drag(float x, float y, float dx, float dy) {
        awake = 60f;
        lookTarget = clamp(lookTarget - dx / width * 2.2f, -1, 1);
        for (int i = 0; i < 2; i++) {
            emit(x + spread(46), y + spread(46), dx * 5 + spread(70), dy * 5 + spread(70) - 20 * unit, 1.0f + .7f * random.nextFloat(),
                    14 + 22 * random.nextFloat(), random.nextInt(3) == 0 ? 2 : 1, WHITE, false);
        }
    }

    void tap(float x, float y) {
        awake = 60f;
        if (state == RIDE || state == LEAVE || state == ARRIVE && since < 1.2f) {
            if (Math.abs(x - carX) < CAR_W * carScale() * .55f && y > carFoot() - CAR_H * carScale() * 1.1f) {
                honk();
                return;
            }
        } else {
            for (Group g : here.group) {
                Group.Face f = g.at(x, y);
                if (f != null) {
                    touch(g, f);
                    return;
                }
            }
        }
        if (y < floor - zoom * HIGH * .42f) {
            firework(x, y);
        } else {
            puff(x, y, 14);
            party = 1f;
        }
    }

    void doubleTap(float x, float y) {
        awake = 60f;
        if (state == STAY || state == ARRIVE) {
            depart();
        } else {                                                    // already on the road: faster
            boost = true;
            honk();
        }
    }

    private void touch(Group g, Group.Face f) {
        float x = g.screenX(f), y = g.screenY(f), s = f.size * g.scale;
        g.hop(f, f.size * .95f);
        for (int k = 0; k < 9; k++) {
            emit(x + spread(50), y - s * .6f, spread(190), (-190 - 150 * random.nextFloat()) * unit, 1.4f + .7f * random.nextFloat(),
                    34 + 26 * random.nextFloat(), k % 3 == 2 ? 2 : 3, k % 3 == 2 ? GOLD : WHITE, k % 3 == 2);
        }
        if (here.place == SLIDE) {
            sliding = true;
            slideSpeed = Math.max(slideSpeed, .22f);
        } else if (++cheers % 4 == 0) {                             // everyone joins in
            for (Group all : here.group) for (Group.Face o : all.faces) if (o != f) all.hop(o, o.size * (.7f + .3f * random.nextFloat()));
            firework(width * .28f, height * .22f);
            firework(width * .74f, height * .18f);
        }
    }

    private void honk() {
        beam = 1f;
        carHopSpeed = -330 * unit;
        for (int k = 0; k < 5; k++) {
            emit(carX + spread(150), carFoot() - CAR_H * carScale() * .95f, spread(120), (-170 - 110 * random.nextFloat()) * unit, 1.5f, 52 + 18 * random.nextFloat(), 5, WHITE, false);
        }
    }

    private void depart() {
        state = LEAVE;
        since = 0;
        boost = false;
        party = 1f;
        lookTarget = 0;
        carX = -CAR_W * carScale() * .6f;
        if (next != null) next.free();
        next = new Set(here.n + 1);
        if (here.place == SLIDE) {
            sliding = true;
            slideSpeed = Math.max(slideSpeed, .3f);
        } else {
            for (Group g : here.group) {
                g.downSpeed = -1.6f;                                // a jump first
                for (Group.Face f : g.faces) f.joy = 1.5f;
            }
        }
    }

    // ---- movement ----------------------------------------------------------------------------------------------

    void draw(float dt) {
        dt = clamp(dt, 0f, .1f);
        step(dt);
        paint();
    }

    private void step(float dt) {
        clock = (clock + dt) % CLOCK_WRAP;
        if (here.complete() && here.shown >= 1 || state != ARRIVE) since += dt;
        awake = Math.max(0, awake - dt);
        dark += (darkTarget - dark) * Math.min(1, dt * 1.5f);
        light();
        look += (lookTarget - look) * Math.min(1, dt * 4);
        if (awake < 50) lookTarget += (.35f * (float) Math.sin(clock * .11) - lookTarget) * Math.min(1, dt * .5f);
        party = Math.max(0, party - dt * .35f);
        beam = Math.max(0, beam - dt * .9f);
        carHopSpeed += (-carHop * 160 - carHopSpeed * 9) * dt;
        carHop += carHopSpeed * dt;
        for (int i = 0; i < common.length; i++) {
            if (common[i] == 0 && (common[i] = loader.take(COMMON[i])) != 0) break;
        }
        draw.atlas(common[BITS]);
        here.load();
        if (next != null && here.complete()) next.load();
        if (here.complete()) here.shown = Math.min(1, here.shown + dt * 2.5f);
        if (next != null && next.complete()) next.shown = 1;
        double before = at;
        journey(dt);
        speedPx = dt > 0 ? (float) (at - before) * span * NEAR_NEXT / dt : 0;
        wheel = (wheel + (speedPx + carOwnSpeed) * dt / (TYRE * carScale())) % TAU;
        float lively = awake > 0 ? 1f : .45f;
        if (state == STAY || state == ARRIVE) {
            slide(dt);
            for (Group g : here.group) g.step(dt, lively);
            fun(dt);
        } else if (state == LEAVE) {
            slide(dt);
            for (Group g : here.group) {
                if (g.down < 1 && here.place != SLIDE) {
                    g.downSpeed += 6.5f * dt;
                    boolean out = g.down < .25f;
                    g.down = Math.min(1, g.down + g.downSpeed * dt);
                    if (out && g.down >= .25f) burst(g);
                }
                g.step(dt, 1);
            }
        }
        place();
        air(dt);
    }

    private float carOwnSpeed;

    private void journey(float dt) {
        float home = width * (portrait() ? .50f : .47f), off = CAR_W * carScale() * .62f, before = carX;
        boolean cruise = known && moving;
        if (state == STAY) {
            if (here.complete() && since > 3 && (cruise || since > AUTO_TRIP)) depart();
        } else if (state == LEAVE) {
            float t = clamp((since - .55f) / 1.7f, 0, 1);
            carX = -off + (home + off) * (1 - (1 - t) * (1 - t) * (1 - t));
            if (t >= 1 && next.complete()) {
                state = RIDE;
                since = 0;
                pace = 0;
            }
        } else if (state == RIDE) {
            double goal = here.n + 1;
            float top = cruise ? .035f + .085f * clamp(kmh / 100f, 0, 1) : boost ? .40f : .235f;
            if (cruise && next != null && next.complete()) goal += 1;       // no stop while the real car is moving
            float left = (float) (goal - at);
            float want = Math.min(top, (float) Math.sqrt(Math.max(0, left) * .24f) + .004f);
            pace += clamp(want - pace, -.5f * dt, .13f * dt);
            at = Math.min(goal, at + pace * dt);
            carX += (home + width * (.05f * (float) Math.sin(clock * .5) + (cruise ? .012f * push : 0)) - carX) * Math.min(1, dt * 1.4f);
            if (at >= here.n + 1 && next != null && next.complete()) {
                here.free();
                here = next;
                next = null;
                if (cruise) {
                    next = new Set(here.n + 1);
                } else {
                    arrive();
                    if (light[9] > .8f) firework(width * .3f, height * .2f);
                }
            }
        } else if (state == ARRIVE) {
            float t = Math.max(0, since - .1f);
            carX += (60 + 1500 * t) * unit * dt;
            if (since > 1.0f) {
                for (Group g : here.group) {
                    if (here.place == SLIDE) continue;
                    if (g.down >= 1) burst(g);
                    g.downSpeed += (-g.down * 95 - g.downSpeed * 11) * dt;
                    g.down = Math.max(-.2f, g.down + g.downSpeed * dt);
                }
            }
            if (since > 3) {
                state = STAY;
                since = 0;
                for (Group g : here.group) g.down = g.downSpeed = 0;
            }
        }
        carOwnSpeed = dt > 0 ? (carX - before) / dt : 0;
    }

    private void arrive() {
        state = ARRIVE;
        since = 0;
        pace = 0;
        party = 1;
        for (Group g : here.group) {
            g.down = here.place == SLIDE ? 0 : 1;
            g.downSpeed = 0;
            for (Group.Face f : g.faces) f.joy = 3.2f;
        }
        slide = -1;
        slideSpeed = 0;
        sliding = here.place == SLIDE;
        if (!sliding) slide = 0;
    }

    /** The snow tube runs down to the left, and comes in again from the top right. */
    private void slide(float dt) {
        if (here.place != SLIDE || !sliding) return;
        if (state == ARRIVE && since < 1.1f) return;
        if (slide >= 0) {
            slideSpeed = Math.min(1.25f, slideSpeed + .9f * dt);
            slide += slideSpeed * dt;
            if (slide > 1) {
                slide = 1;
                if (state == LEAVE) return;
                slide = -1;
                slideSpeed = .95f;
            }
        } else {
            slideSpeed = Math.max(.05f, Math.min(1.05f, (float) Math.sqrt(-slide * 2.3f) + .03f));
            slide = Math.min(0, slide + slideSpeed * dt);
            if (slide > -.004f) {
                slide = 0;
                slideSpeed = 0;
                sliding = false;
            }
        }
        if (here.group.length > 0 && slide > -1) {
            Group g = here.group[0];
            float w = g.width * g.scale;
            for (int k = 0; k < (int) (1 + 3 * slideSpeed); k++) {
                emit(g.x + w * (.10f + .32f * random.nextFloat()), g.foot - 20 * unit, (160 + 260 * random.nextFloat()) * unit * slideSpeed, (-110 - 260 * random.nextFloat()) * unit * slideSpeed,
                        .7f + .4f * random.nextFloat(), 40 + 60 * random.nextFloat(), random.nextInt(4) == 0 ? 1 : 4, WHITE, false);
            }
            for (Group.Face f : g.faces) f.joy = Math.max(f.joy, .8f);
        }
    }

    /** Small surprises: somebody hops, stars fall, lights twinkle. */
    private void fun(float dt) {
        nextFun -= dt;
        nextStar -= dt;
        if (nextFun < 0 && state == STAY && here.complete()) {
            nextFun = (awake > 0 ? 5 : 12) + 6 * random.nextFloat();
            Group g = here.group[random.nextInt(here.group.length)];
            Group.Face f = g.faces.get(random.nextInt(g.faces.size()));
            if (random.nextInt(3) == 0) {
                f.joy = 1.6f;
            } else {
                g.hop(f, f.size * .5f);
            }
            if (awake > 0) emit(g.screenX(f) + spread(30), g.screenY(f) - f.size * g.scale * .8f, spread(40), -110 * unit, 1.6f, 44, 3, WHITE, false);
        }
        if (nextStar < 0) {
            nextStar = 11 + 14 * random.nextFloat();
            if (light[9] < .85f) return;
            float x = width * (.2f + .7f * random.nextFloat()), y = height * (.04f + .12f * random.nextFloat());
            for (int k = 0; k < 16; k++) emit(x + k * 11 * unit, y - k * 4 * unit, -760 * unit, 270 * unit, .55f + .03f * k, 26 - k * 1.3f, 0, ICE, true);
        }
    }

    private void burst(Group g) {
        for (int k = 0; k < 26; k++) {
            emit(g.x + spread(g.width * g.scale / unit * .42f), snowAt(g.x) + 10 * unit, spread(240), (-140 - 330 * random.nextFloat()) * unit,
                    .8f + .7f * random.nextFloat(), 40 + 70 * random.nextFloat(), k % 5 == 0 ? 1 : k % 5 == 1 ? 2 : 4, k % 5 == 1 ? GOLD : WHITE, k % 5 == 1);
        }
    }

    private void puff(float x, float y, int n) {
        for (int k = 0; k < n; k++) {
            emit(x + spread(24), y + spread(14), spread(230), (-90 - 260 * random.nextFloat()) * unit, .7f + .6f * random.nextFloat(),
                    30 + 50 * random.nextFloat(), k % 4 == 0 ? 1 : k % 4 == 1 ? 2 : 4, k % 4 == 1 ? GOLD : WHITE, k % 4 == 1);
        }
    }

    private void firework(float x, float y) {
        int a = random.nextInt(4), n = light[9] > .5f ? 44 : 26;
        for (int k = 0; k < n; k++) {
            float t = TAU * k / n * 2, v = (k < n / 2 ? 330 : 190) * (.86f + .28f * random.nextFloat()) * unit;
            boolean night = light[9] > .5f;
            emit(x, y, v * (float) Math.cos(t), v * (float) Math.sin(t) - 40 * unit, 1.2f + .6f * random.nextFloat(),
                    night ? 26 + 18 * random.nextFloat() : 26 + 30 * random.nextFloat(), night ? k % 3 == 0 ? 2 : 0 : k % 2 == 0 ? 1 : 2, night ? a * 3 : k % 2 == 0 ? WHITE : GOLD, night || k % 2 == 1);
        }
        emit(x, y, 0, 0, .5f, 420, 0, a * 3, true);
    }

    private void place() {
        if (here == null) return;
        int k = here.place == VILLAGE ? 0 : here.place + 1;         // place 1 has two groups
        for (int i = 0; i < here.group.length; i++) {
            Group g = here.group[i];
            float[] s = STAND[here.place == LAKE ? 1 + i : k];
            boolean p = portrait();
            g.scale = s[p ? 3 : 1] * (p ? width / 1080f : Math.min(height / HIGH, width / 1920f));
            g.x = width * s[p ? 2 : 0] - pan(1.15f) + side * 5 * unit;
            if (here.place == SLIDE) {
                float away = slide > 0 ? -slide * slide * .4f - slide * .6f : -slide;
                float reach = (width + g.width * g.scale) * .55f;
                g.x += away * reach;
                float ahead = 150 * zoom;
                float slope = (snowAt(g.x + ahead) - snowAt(g.x - ahead)) / (2 * ahead);
                g.turn += ((float) Math.atan(slope) * .75f - g.turn) * .25f;
                g.foot = snowAt(g.x) + 74 * zoom;
            } else {
                g.foot = floor - 48 * zoom;
            }
        }
    }

    /** The surface of the snow in front at a point of the screen. */
    private float snowAt(float x) {
        float left = nearX(here.n), u = (x - left) / span;
        int p = here.place;
        if (u > 1.2f && next != null) {
            p = next.place;
            u = (x - nearX(next.n)) / span;
        }
        float f = clamp(u, 0, 1) * (CREST - 1);
        int i = Math.min(CREST - 2, (int) f);
        return floor - (HIGH - (crest[p][i] + (crest[p][i + 1] - crest[p][i]) * (f - i))) * zoom;
    }

    private float midX(int n) {
        return width / 2f - span / 2 + (float) (n - at) * span * NEXT - pan(.85f);
    }

    private float nearX(int n) {
        return width / 2f - span / 2 + (float) (n - at) * span * NEAR_NEXT - pan(1.25f);
    }

    /** How far looking around moves a layer. */
    private float pan(float depth) {
        float room = Math.min((span - width) / 2 * .78f, width * .20f);
        return look * room * depth;
    }

    private float carScale() {
        return portrait() ? .86f * width / 1080f : .92f * Math.min(height / HIGH, width / 1920f);
    }

    private float carFoot() {
        return (snowAt(carX - 300 * carScale()) + snowAt(carX + 300 * carScale())) / 2 + 58 * zoom;
    }

    // ---- light -------------------------------------------------------------------------------------------------

    private void light() {
        int i = 1;
        while (i < DAY.length - 1 && DAY[i][0] < hour) i++;
        float f = smooth((hour - DAY[i - 1][0]) / (DAY[i][0] - DAY[i - 1][0]));
        for (int k = 0; k < 11; k++) {
            float v = DAY[i - 1][k + 1] + (DAY[i][k + 1] - DAY[i - 1][k + 1]) * f;
            light[k] = v + (DAY[0][k + 1] - v) * dark * .75f;
        }
    }

    // ---- painting ----------------------------------------------------------------------------------------------

    private void paint() {
        draw.begin();
        sky();
        clouds();
        GLES20.glBlendFunc(GLES20.GL_ONE, GLES20.GL_ONE_MINUS_SRC_ALPHA);
        far(here);
        if (next != null) far(next);
        balloons();
        train();
        mid(here, false);
        if (next != null) mid(next, true);
        smoke();
        snow(0, FLAKES / 2);
        draw.flush();
        if (here.shown >= 1 && here.place != SLIDE && state != RIDE) people();
        near(here);
        if (next != null) near(next);
        if (here.shown >= 1 && here.place == SLIDE && state != RIDE) people();
        if (state != STAY) car();
        sparks();
        snow(FLAKES / 2, FLAKES);
        draw.flush();
    }

    private void sky() {
        Program p = draw.sky;
        GLES20.glUseProgram(p.id);
        GLES20.glUniform2f(p.at("uRes"), width, height);
        GLES20.glUniform3f(p.at("uTop"), light[0], light[1], light[2]);
        GLES20.glUniform3f(p.at("uLow"), light[3], light[4], light[5]);
        float t = (hour - 6f) / 12.2f, r = 46 * unit;
        float sx = width * (.10f + .80f * t) - pan(.08f), sy = height * ((portrait() ? .30f : .38f) - (portrait() ? .20f : .27f) * (float) Math.sin(Math.PI * clamp(t, -.1f, 1.1f)));
        GLES20.glUniform3f(p.at("uSun"), sx, t < -.06f || t > 1.06f ? -height : sy, r);
        float warm = 1 - (float) Math.sin(Math.PI * clamp(t, 0, 1));
        GLES20.glUniform3f(p.at("uSunColor"), 1f, .95f - .22f * warm, .80f - .36f * warm);
        float m = ((hour + 24 - 18.3f) % 24) / 11.6f;
        float my = height * ((portrait() ? .20f : .26f) - .14f * (float) Math.sin(Math.PI * clamp(m, 0, 1)));
        GLES20.glUniform3f(p.at("uMoon"), width * (.90f - .72f * m) - pan(.08f), m > 1 ? -height : my, 40 * unit);
        GLES20.glUniform1f(p.at("uAurora"), light[10] * (.52f + .12f * (float) Math.sin(clock * .2) + .12f * party));
        GLES20.glUniform1f(p.at("uTime"), (float) clock);
        GLES20.glUniform1f(p.at("uWide"), 1.4f * width / 1920f / unit);
        draw.start();
        draw.put(0, 0, 0, 0);
        draw.put(0, height, 0, 1);
        draw.put(width, 0, 1, 0);
        draw.put(width, height, 1, 1);
        draw.strip(p);
        float night = clamp((light[9] - .75f) * 4, 0, 1) * (1 - .6f * dark);
        if (night <= 0) return;
        for (int i = 0; i < STARS; i++) {
            float a = night * (.45f + .55f * (float) Math.sin(clock * (.7 + i % 5 * .22) + star[i * 3 + 2] * TAU));
            if (a <= .02f) continue;
            float y = star[i * 3 + 1] * star[i * 3 + 1] * .50f;
            boolean big = i % 9 == 0;
            draw.add(star[i * 3] * width, y * height, (big ? 26 : 9 + 6 * star[i * 3 + 2]) * unit, big ? 2 : 0, 0, a * .92f, a * .95f, a, 0);
        }
        draw.flush();
    }

    private void clouds() {
        for (int i = 0; i < 4; i++) {
            int t = common[CLOUD + i % 2];
            if (t == 0) continue;
            float w = 640 * cloud[i * 3 + 2] * unit * (portrait() ? .8f : 1), room = width + w;
            float x = (float) ((cloud[i * 3] * room + clock * (4 + i) * unit * 1.2 - at * width * .22) % room);
            if (x < 0) x += room;
            float day = 1 - light[9];
            draw.use(t, .5f * light[3] + .5f * light[6], .5f * light[4] + .5f * light[7], .5f * light[5] + .5f * light[8], .25f + .60f * day);
            draw.quad(x - w, height * cloud[i * 3 + 1] - w * .18f, w, w * .36f);
        }
    }

    private void far(Set s) {
        if (s.ready <= FAR) return;
        float d = (float) (s.n - at), a = clamp(1.25f - Math.abs(d) * 1.3f, 0, 1) * (s == here ? s.shown : 1);
        if (a <= 0) return;
        draw.use(s.texture[FAR], light[6], light[7], light[8], a);
        draw.fog(light[3], light[4], light[5], .20f + .10f * light[9]);
        draw.quad(width / 2f - span / 2 + d * width * .42f - pan(.35f), floor - HIGH * zoom, span, HIGH * zoom);
    }

    private void mid(Set s, boolean soft) {
        if (s.ready <= GLOW) return;
        float x = midX(s.n), y = floor - HIGH * zoom;
        if (x > width || x + span < 0) return;
        float a = s == here ? s.shown : 1;
        draw.use(s.texture[MID], light[6], light[7], light[8], a);
        draw.fog(light[3], light[4], light[5], .035f);
        if (soft) draw.soft(1 - NEXT);
        draw.quad(x, y, span, HIGH * zoom);
        float k = light[9] * (.80f + .03f * (float) Math.sin(clock * 5.1) + .03f * (float) Math.sin(clock * 3.3) + .18f * party);
        boolean ice = s.place == CASTLE;
        draw.use(s.texture[GLOW], k, ice ? k : k * .95f, ice ? k : k * .82f, a);
        draw.lamp();
        if (soft) draw.soft(1 - NEXT);
        draw.quad(x, y, span, HIGH * zoom);
        twinkle(s, x, y);
    }

    /** Little sparkles on ice and snow. */
    private void twinkle(Set s, float x, float y) {
        int n = s.place == CASTLE ? 26 : s.place == LAKE ? 14 : 8;
        for (int i = 0; i < n; i++) {
            float u = frac(i * .618f + .13f), v = frac(i * .755f + .31f), t = (float) Math.sin(clock * (1.1 + i % 4 * .3) + i * 2.4);
            float a = Math.max(0, t * 4 - 3) * .9f;
            if (a <= 0) continue;
            float py = s.place == CASTLE ? .22f + .55f * v : .72f + .16f * v;
            draw.add(x + (.12f + .76f * u) * span, y + py * HIGH * zoom, (34 + 20 * v) * unit, 2, .02f * i, a, a, a, 0);
        }
    }

    private void near(Set s) {
        if (s.ready <= NEAR_GLOW) return;
        float x = nearX(s.n), y = floor - NEAR_HIGH * zoom, a = s == here ? s.shown : 1;
        for (int pass = 0; pass < 2; pass++) {
            float k = light[9] * .9f;
            if (pass == 0) draw.use(s.texture[NEAR], light[6], light[7], light[8], a);
            else draw.use(s.texture[NEAR_GLOW], k, k, k, a);
            if (pass == 1) draw.lamp();
            boolean below = floor < height - 1;                    // portrait: the snow goes on below the picture
            if (x < width && x + span > 0) {
                draw.quad(x, y, span, NEAR_HIGH * zoom);
                if (below && pass == 0) draw.quad(x, floor - 1, span, height - floor + 1, 0, .985f, 1, .985f);
            }
            if (pass == 1) break;
            float gap = span * (NEAR_NEXT - 1);                    // open snow between two places
            for (int e = 0; e < 2; e++) {
                float gx = e == 0 ? x + span : x - gap / 2 - 1, u = e == 0 ? .999f : .001f;
                if (gx > width || gx + gap / 2 + 1 < 0) continue;
                draw.quad(gx, y, gap / 2 + 1, NEAR_HIGH * zoom, u, 0, u, 1);
                if (below) draw.quad(gx, floor - 1, gap / 2 + 1, height - floor + 1, u, .985f, u, .985f);
            }
        }
    }

    private void people() {
        float n = light[9], r = lit(6, .98f, n), g = lit(7, .93f, n), b = lit(8, .92f, n);
        for (int i = 0; i < here.group.length; i++) {
            Group q = here.group[i];
            if (here.place == SLIDE) {
                if (slide >= 1 || slide <= -1) continue;
                shadow(q.x + q.width * q.scale * .13f, q.foot - 74 * zoom, q.width * q.scale * .80f, 92 * zoom, .74f, q.turn);
            }
            q.draw(draw, here.texture[PEOPLE + i], common[EYES], eyesW, eyesH, r, g, b);
        }
        if (here.place == LAKE && here.group.length > 1 && here.group[1].down < .05f) {       // she catches a snow crystal
            Group q = here.group[1];
            float x = q.x + q.width * q.scale * .455f, y = q.foot - q.height * q.scale * (.758f + .010f * (float) Math.sin(clock * 1.6));
            float w = light[9] * light[9];
            draw.add(x, y, 150 * unit, 0, 0, .30f * w, .42f * w, .55f * w, 0);
            draw.add(x, y, (62 + 6 * (float) Math.sin(clock * 2.1)) * unit, 1, (float) (clock * .05 % 1), .42f + .58f * w, .70f + .30f * w, 1, 1);
            draw.add(x + 22 * unit, y - 24 * unit, (30 + 14 * (float) Math.sin(clock * 3.3)) * unit, 2, 0, 1, .92f, .7f, 0);
            draw.flush();
        }
    }

    /** Faces stay easy to see at night. */
    private float lit(int k, float warm, float night) {
        return light[k] + (warm - light[k]) * (.40f + .36f * night);
    }

    private void shadow(float x, float y, float w, float h, float a, float slope) {
        if (common[BITS] == 0) return;
        draw.use(common[BITS], .10f, .16f, .34f, a);
        draw.turned(x - w / 2, y - h / 2, w, h, slope, x, y, 660 / 1024f, 110 / 512f, 780 / 1024f, 230 / 512f);
    }

    private void glow(float x, float y, float w, float h, float r, float g, float b) {
        if (common[BITS] == 0) return;
        draw.use(common[BITS], r, g, b, 1);
        draw.light();
        draw.quad(x - w / 2, y - h / 2, w, h, 660 / 1024f, 110 / 512f, 780 / 1024f, 230 / 512f);
    }

    private void car() {
        if (common[CAR] == 0 || common[WHEEL] == 0) return;
        float s = carScale(), foot = carFoot();
        if (carX > width + CAR_W * s * .6f || carX < -CAR_W * s * .6f) return;
        float slope = (float) Math.atan((snowAt(carX + 300 * s) - snowAt(carX - 300 * s)) / (600 * s));
        float run = clamp((Math.abs(speedPx) + Math.abs(carOwnSpeed)) / (900 * unit), 0, 1);
        float bob = carHop + run * 3.5f * unit * ((float) Math.sin(clock * 13) + .6f * (float) Math.sin(clock * 21));
        float x = carX - CAR_W * s / 2, y = foot - CAR_H * s;
        shadow(carX, foot - 6 * unit, CAR_W * s * 1.02f, 80 * s, .55f, slope);
        float n = light[9], r = lit(6, .97f, n), g = lit(7, .94f, n), b = lit(8, .95f, n);
        draw.use(common[WHEEL], r, g, b, 1);
        for (int k = 0; k < 2; k++) {
            float wx = (k == 0 ? REAR : FRONT) * s - CAR_W * s / 2, wy = (AXLE_Y - CAR_H) * s, c = (float) Math.cos(slope), q = (float) Math.sin(slope);
            float ax = carX + wx * c - wy * q, ay = foot + wx * q + wy * c, d = 180 * s;
            wheelAt[k * 2] = ax;
            wheelAt[k * 2 + 1] = ay;
        }
        draw.use(common[CAR], r, g, b, 1);
        draw.turned(x, y + bob, CAR_W * s, CAR_H * s, slope + .010f * run * (float) Math.sin(clock * 6), carX, foot);
        draw.use(common[WHEEL], r, g, b, 1);
        for (int k = 0; k < 2; k++) {
            float d = 180 * s;
            draw.turned(wheelAt[k * 2] - d / 2, wheelAt[k * 2 + 1] - d / 2, d, d, wheel, wheelAt[k * 2], wheelAt[k * 2 + 1]);
        }
        float head = Math.max(beam, clamp(n * 1.2f, 0, 1) * .8f), hx = carX + 470 * s, hy = foot + (340 - CAR_H) * s + bob + 470 * s * slope;
        if (head > .02f) {
            glow(hx, hy, 230 * s, 200 * s, head, .90f * head, .66f * head);
            glow(hx + 420 * s, hy + 70 * s, 1000 * s, 260 * s, .50f * head, .42f * head, .26f * head);
            glow(carX - 480 * s, hy, 150 * s, 130 * s, .6f * n, .10f * n, .10f * n);
        }
        if (n > .3f) glow(carX - 60 * s, foot - 320 * s + bob, 800 * s, 280 * s, .16f * n, .10f * n, .04f * n);
        int spray = (int) (run * 3.4f);
        for (int k = 0; k < spray; k++) {
            int w = random.nextInt(3) == 0 ? 2 : 0;
            emit(wheelAt[w] - 40 * s, foot - 14 * unit, -(120 + 380 * random.nextFloat()) * unit * run - speedPx * .35f, (-50 - 230 * random.nextFloat()) * unit * run,
                    .5f + .5f * random.nextFloat(), 34 + 66 * random.nextFloat(), 4, WHITE, false);
        }
        if (run > .4f && random.nextInt(3) == 0) {
            emit(carX - 540 * s, foot - (80 + 320 * random.nextFloat()) * s, -(200 + 200 * random.nextFloat()) * unit - speedPx * .2f, spread(50), 1 + random.nextFloat(), 26 + 24 * random.nextFloat(), 2, GOLD, true);
        }
    }

    private final float[] wheelAt = new float[4];

    private void balloons() {
        if (common[BITS] == 0) return;
        for (int i = 0; i < 3; i++) {
            Set s = i < 2 ? find(FIELD) : find(LAKE);
            if (s == null || s.ready <= MID) continue;
            float size = (i == 0 ? 330 : 190) * unit, a = s == here ? s.shown : 1;
            float x = midX(s.n) + span * (i == 0 ? .735f : i == 1 ? .235f : .50f) + 26 * unit * (float) Math.sin(clock * .13 + i * 2);
            if (portrait()) x = width * (i == 0 ? .80f : i == 1 ? .17f : .5f) + (float) (s.n - at) * span * NEXT + 20 * unit * (float) Math.sin(clock * .13 + i * 2);
            float y = floor - HIGH * zoom * (i == 0 ? .93f : i == 1 ? .86f : .93f) + 16 * unit * (float) Math.sin(clock * .31 + i);
            draw.use(common[BITS], .25f + .75f * light[6], .25f + .75f * light[7], .25f + .75f * light[8], a);
            draw.turned(x - size * .37f, y, size * .74f, size, .03f * (float) Math.sin(clock * .4 + i), x, y + size * .5f, 0, 0, 256 / 1024f, 350 / 512f);
            float fire = light[9] * (.45f + .25f * (float) Math.sin(clock * 2.3 + i) + .3f * party);
            glow(x, y + size * .45f, size * .95f, size * 1.05f, fire, .55f * fire, .22f * fire);
        }
    }

    private Set find(int place) {
        return here.place == place ? here : next != null && next.place == place ? next : null;
    }

    private void train() {
        Set s = find(FIELD);
        if (s == null || s.ready <= MID || common[BITS] == 0) return;
        float w = 655 * .62f * zoom, h = 84 * .62f * zoom, period = 34;
        float t = (float) (clock % period) / 17f;
        if (t > 1) return;
        float left = midX(s.n) + span * .05f, right = midX(s.n) + span * .95f;
        float x = left - w + (right - left + w) * t, y = floor - HIGH * zoom + TRACK * HIGH * zoom - h * .93f;
        draw.use(common[BITS], lit(6, 1, light[9]), lit(7, .95f, light[9]), lit(8, .9f, light[9]), s == here ? s.shown : 1);
        draw.quad(x, y, w, h, 270 / 1024f, 2 / 512f, 925 / 1024f, 86 / 512f);
        if (light[9] > .4f) glow(x + w, y + h * .6f, 170 * zoom, 90 * zoom, .7f * light[9], .6f * light[9], .35f * light[9]);
        if (random.nextInt(3) == 0) emit(x + w * .93f, y, spread(8) - 14 * unit, (-26 - 14 * random.nextFloat()) * unit, 2.2f, 34, 4, WHITE, false);
    }

    private void smoke() {
        for (float[] c : SMOKE) {
            Set s = find((int) c[0]);
            if (s == null || s.ready <= MID) continue;
            float x = midX(s.n) + c[1] * span, y = floor - HIGH * zoom + c[2] * HIGH * zoom;
            if (x < -60 || x > width + 60) continue;
            for (int k = 0; k < 7; k++) {
                float t = frac((float) (clock * .13) + k / 7f + c[1]);
                float a = .42f * (1 - t) * Math.min(1, t * 6) * (s == here ? s.shown : 1), l = .35f + .65f * light[6];
                draw.add(x + (46 * t * t + 9 * (float) Math.sin(clock * .7 + k + c[1] * 9)) * unit - speedPx * .02f * t, y - 150 * t * unit, (26 + 84 * t) * unit, 4, k * .13f, l * a, l * a, l * a * 1.05f, a);
            }
        }
    }

    // ---- snow in the air and sparks ----------------------------------------------------------------------------

    private void air(float dt) {
        for (int i = 0; i < FLAKES; i++) {
            int o = i * 4;
            float s = flake[o + 2], deep = .45f + .9f * s;
            flake[o + 1] += dt * (.035f + .075f * s);
            flake[o] += dt * (.010f + .012f * (float) Math.sin(clock * .6 + flake[o + 3] * TAU) - side * .02f) - dt * speedPx / width * .55f * deep;
            flake[o] -= (float) Math.floor(flake[o]);
            if (flake[o + 1] > 1) flake[o + 1] -= 1;
        }
        for (int i = 0; i < SPARKS; i++) {
            int o = i * 13;
            if (spark[o + 4] <= 0) continue;
            spark[o + 4] -= dt;
            int kind = (int) spark[o + 7];
            float drag = 1 - dt * (kind == 4 ? 1.5f : 1.1f), fall = kind == 3 || kind == 5 ? -10 : kind == 4 ? 210 : 130;
            spark[o + 2] *= drag;
            spark[o + 3] = spark[o + 3] * drag + fall * unit * dt;
            spark[o] += spark[o + 2] * dt;
            spark[o + 1] += spark[o + 3] * dt;
        }
    }

    private void snow(int from, int to) {
        float l = .45f + .55f * light[7];
        for (int i = from; i < to; i++) {
            int o = i * 4;
            float s = flake[o + 2], x = flake[o] * (width + 60 * unit) - 30 * unit, y = flake[o + 1] * (height + 40 * unit) - 20 * unit;
            boolean big = i % 12 == 0, star = i % 5 == 1 && from > 0;
            float a = (big ? .34f : .80f) * clear(x, y) * (from > 0 ? 1 : .8f);
            float size = (big ? 34 + 26 * s : star ? 20 + 18 * s : from > 0 ? 9 + 13 * s : 6 + 8 * s) * unit;
            draw.add(x, y, size, star ? 1 : 0, flake[o + 3] + (float) clock * .03f, l * a, l * a, a * (.6f + .4f * light[8]), a);
        }
    }

    private void sparks() {
        for (int i = 0; i < SPARKS; i++) {
            int o = i * 13;
            float life = spark[o + 4];
            if (life <= 0) continue;
            float f = life / spark[o + 5], a = Math.min(1, f * 2.2f), size = spark[o + 6] * unit;
            int kind = (int) spark[o + 7];
            if (kind == 4) {
                a = .62f * f;
                size *= 1.5f - .7f * f;
            } else {
                size *= Math.min(1, (1 - f) * 9 + .35f);
            }
            float turn = kind == 3 ? .02f * (float) Math.sin(clock * 3 + i) : kind == 5 ? .02f * (float) Math.sin(clock * 5 + i) : spark[o + 8] + life * .15f;
            draw.add(spark[o], spark[o + 1], size, kind, turn, spark[o + 9] * a * (kind == 4 ? .3f + .7f * light[6] : 1),
                    spark[o + 10] * a * (kind == 4 ? .3f + .7f * light[7] : 1), spark[o + 11] * a * (kind == 4 ? .3f + .7f * light[8] : 1), spark[o + 12] > 0 ? 0 : a);
        }
    }

    /** Fades flakes that would cross a face. */
    private float clear(float x, float y) {
        if (state != STAY || here.place == SLIDE && sliding) return 1;
        for (Group g : here.group) {
            for (Group.Face f : g.faces) {
                float fx = g.x + (f.cx - g.width / 2) * g.scale, fy = g.foot + (f.cy - g.height) * g.scale, r = f.size * g.scale * .62f;
                if (Math.abs(x - fx) < r && Math.abs(y - fy) < r) return .12f;
            }
        }
        return 1;
    }

    private static final int GOLD = 3, ICE = 9, WHITE = 12;           // pink, gold, mint, ice, white
    private static final float[] INK = {1f, .48f, .62f, 1f, .80f, .36f, .45f, 1f, .74f, .50f, .78f, 1f, 1f, 1f, 1f};

    private void emit(float x, float y, float vx, float vy, float life, float size, int kind, int ink, boolean glow) {
        int o = nextSpark * 13;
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
        System.arraycopy(INK, ink, spark, o + 9, 3);
        spark[o + 12] = glow ? 1 : 0;
    }

    // ---- small helpers -----------------------------------------------------------------------------------------

    private boolean portrait() {
        return height > width;
    }

    private void fill(float[] a) {
        for (int i = 0; i < a.length; i++) a[i] = random.nextFloat();
    }

    private float spread(float range) {
        return (random.nextFloat() * 2 - 1) * range * unit;
    }

    private static float num(String s) {
        return Float.parseFloat(s);
    }

    private static float smooth(float t) {
        t = clamp(t, 0f, 1f);
        return t * t * (3 - 2 * t);
    }

    private static float frac(float x) {
        return x - (float) Math.floor(x);
    }

    private static float clamp(float x, float low, float high) {
        return Math.max(low, Math.min(high, x));
    }
}
