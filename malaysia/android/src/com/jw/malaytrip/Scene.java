package com.jw.malaytrip;

import android.opengl.GLES20;
import java.util.Random;

/**
 * A road trip from Songkhla to Kuala Lumpur: seven cartoon places, the family as puppets, and the car that takes them on.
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

    static final int PLACES = 7;
    private static final int SONGKHLA = 0, PENANG = 1, IPOH = 2, CAMERON = 3, GENTING = 4, BATU = 5, KL = 6;
    private static final int STAY = 0, LEAVE = 1, RIDE = 2, ARRIVE = 3;
    private static final String[] COMMON = {"bits.webp", "road.webp", "car.webp", "car_empty.webp", "wheel.webp", "signs.webp", "friends.webp", "ferris.webp", "cloud_0.webp", "cloud_1.webp"};
    private static final int BITS = 0, ROAD = 1, CAR = 2, EMPTY = 3, WHEEL = 4, SIGNS = 5, FRIENDS = 6, FERRIS = 7, CLOUD = 8;
    private static final int FAR = 0, MID = 1, GLOW = 2, NEAR = 3, PEOPLE = 4, FAR_GLOW = 5;
    private static final float WIDE = 2400f, HIGH = 1080f, NEAR_HIGH = 330f;     // pixels of a rendered place
    private static final float ROAD_W = 1200f, ROAD_H = 170f, ROAD_Y = 940f, LANE = 1042f, FEET = 925f;
    private static final float NEXT = .90f, NEAR_NEXT = 1.4f;                     // distance to the next place, in widths
    private static final float CAR_W = 1150f, CAR_H = 540f, AXLE_Y = 456f, REAR = 248f, FRONT = 904f, TYRE = 84f;
    private static final float TAU = (float) (2 * Math.PI);
    private static final int DRIFT = 46, STARS = 70, SPARKS = 420;
    private static final float AUTO_TRIP = 240f;                                   // seconds at one place, then the trip goes on by itself
    private static final double CLOCK_WRAP = 400 * Math.PI;

    /** Light of the day: hour, sky top rgb, sky low rgb, tint rgb, lamps, rainbow. */
    private static final float[][] DAY = {
            {0f, .05f, .06f, .24f, .22f, .20f, .47f, .40f, .42f, .72f, 1f, 0f},
            {5.0f, .07f, .08f, .28f, .32f, .25f, .52f, .43f, .43f, .72f, 1f, 0f},
            {6.2f, .38f, .46f, .80f, 1f, .72f, .62f, .88f, .77f, .86f, .60f, 0f},
            {7.6f, .30f, .66f, .95f, 1f, .90f, .76f, 1f, .97f, .92f, .12f, .10f},
            {12f, .22f, .62f, .95f, .72f, .92f, .98f, 1f, 1f, 1f, .04f, .10f},
            {15.8f, .28f, .62f, .94f, 1f, .90f, .74f, 1f, .98f, .93f, .12f, .10f},
            {17.4f, .42f, .40f, .78f, 1f, .64f, .44f, 1f, .83f, .74f, .60f, 0f},
            {18.6f, .20f, .16f, .47f, .96f, .46f, .50f, .70f, .57f, .77f, .95f, 0f},
            {19.7f, .07f, .08f, .28f, .30f, .24f, .53f, .43f, .43f, .72f, 1f, 0f},
            {24f, .05f, .06f, .24f, .22f, .20f, .47f, .40f, .42f, .72f, 1f, 0f}};

    /** Where each of the family stands and how large: picture x and size, then for an upright screen x as part of the width and size. */
    private static final float[][] STAND = {{850, .86f, .155f, .97f}, {1095, .84f, .385f, .94f}, {1335, .75f, .615f, .86f}, {1555, .70f, .835f, .80f}};
    private static final float HUB_X = 1960f, HUB_Y = 590f, RIM = 203f;            // the ferris wheel of Genting
    private static final float[][] ROPE = {{-10, 520, 280, 520, 560, 474}, {560, 474, 800, 400, 1000, 264}, {1000, 264, 1080, 230, 1180, 214}};

    /** The pictures of one place. n counts all places passed, so it can grow without end. */
    private final class Set {
        final int n, place;
        final String[] file;
        final int[] texture;
        int ready;
        float shown;

        Set(int n) {
            this.n = n;
            place = ((n % PLACES) + PLACES) % PLACES;
            String[] layer = {"far_", "mid_", "glow_", "near_", "family_", "farglow_"};
            file = new String[place == GENTING || place == KL ? 6 : 5];         // two of them have lit windows far away
            texture = new int[file.length];
            for (int i = 0; i < file.length; i++) file[i] = layer[i] + place + ".webp";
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
    private final Person[] family = {new Person(0), new Person(1), new Person(2), new Person(3)};
    private Draw draw;
    private final int[] common = new int[COMMON.length];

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
    private boolean aboard;                                        // the family sits in the car
    private float sign;                                            // seconds the name plate still shows
    private float friend, friendSpeed, friendTime, friendHop, friendHopSpeed;   // 0 = behind the flowers, 1 = up
    private boolean friendRight;
    private float rainbow;
    private float nextFun = 8f, nextStar = 14f, nextFriend = 16f, nextShow = 6f;
    private int cheers;
    private float speedPx;                                         // how fast the ground passes, screen pixels per second

    private final float[] drift = new float[DRIFT * 4];            // x, y, size, phase
    private final float[] star = new float[STARS * 3];
    private final float[] cloud = {.10f, .17f, .95f, .46f, .09f, .62f, .78f, .21f, 1.15f, 1.08f, .30f, .55f};
    private final float[] spark = new float[SPARKS * 13];          // x y vx vy life span size kind turn r g b light
    private int nextSpark;

    Scene(Loader loader) {
        this.loader = loader;
        fill(drift);
        fill(star);
        light();
    }

    /** Creates all GL objects. Call once for each new context. */
    void load() {
        draw = new Draw();
        for (String name : COMMON) loader.request(name);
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
        arrive();
        carX = 1e6f;                                               // the car has gone, the family is already here
        aboard = false;
        for (Person p : family) p.board = 0;
        since = 3;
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
                    14 + 22 * random.nextFloat(), random.nextInt(3) == 0 ? 2 : random.nextInt(4) == 0 ? 1 : 6, WHITE, false);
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
            for (int i = family.length - 1; i >= 0; i--) {
                if (family[i].at(x, y)) {
                    touch(family[i]);
                    return;
                }
            }
            if (friend > .5f && Math.abs(x - friendX()) < 130 * friendScale() && y > floor - (HIGH - ROAD_Y) * zoom - 330 * friendScale()) {
                friendHopSpeed = 620;
                friendTime = Math.max(friendTime, 3);
                hearts(friendX(), floor - (HIGH - ROAD_Y) * zoom - 260 * friendScale(), 7);
                return;
            }
        }
        if (y < floor - zoom * HIGH * .42f) {
            firework(x, y);
            rainbow = 1f;
        } else {
            burst(x, y, 12);
            party = 1f;
            if (state == STAY || state == ARRIVE) callFriend(x > width / 2f);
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

    private void touch(Person p) {
        p.jump(105);
        hearts(p.x, p.headY() - 60 * p.scale, 9);
        if (++cheers % 4 == 0) {                                    // everyone joins in
            for (Person o : family) if (o != p) o.jump(70 + 45 * random.nextFloat());
            firework(width * .20f, height * .22f);
            firework(width * .80f, height * .18f);
            rainbow = 1f;
        }
    }

    private void hearts(float x, float y, int n) {
        for (int k = 0; k < n; k++) {
            emit(x + spread(50), y, spread(190), (-190 - 150 * random.nextFloat()) * unit, 1.4f + .7f * random.nextFloat(),
                    34 + 26 * random.nextFloat(), k % 3 == 2 ? 2 : 3, k % 3 == 2 ? GOLD : WHITE, k % 3 == 2);
        }
    }

    /** Somebody who lives here looks out from behind the flowers. */
    private void callFriend(boolean right) {
        if (friend < .05f) {
            friendRight = right;
            friendSpeed = 0;
        } else {
            friendHopSpeed = 480;
        }
        friendTime = 5.5f;
        nextFriend = 45 + 30 * random.nextFloat();
    }

    private float friendScale() {
        return (portrait() ? .60f : 1.02f) * zoom;
    }

    private float friendX() {
        return width * (friendRight ? portrait() ? .725f : .905f : portrait() ? .27f : .095f);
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
        friendTime = 0;
        sign = Math.min(sign, .4f);
        aboard = false;
        for (Person p : family) {
            p.jump(60);
            p.joy = 3;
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
        rainbow = Math.max(0, rainbow - dt * .16f);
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
            for (Person p : family) p.step(dt);
            fun(dt, lively);
        } else if (state == LEAVE) {
            for (Person p : family) p.step(dt);
        }
        if (here.shown >= 1) sign = Math.max(0, sign - dt);
        friendTime -= dt;
        friendSpeed += ((friendTime > 0 ? 1 : 0) - friend) * 90 * dt - friendSpeed * 10 * dt;
        friend = clamp(friend + friendSpeed * dt, 0, 1.15f);
        friendHopSpeed -= 1700 * dt;
        friendHop = Math.max(0, friendHop + friendHopSpeed * dt);
        place();
        air(dt);
    }

    private float carOwnSpeed;

    private void journey(float dt) {
        float home = width * (portrait() ? .50f : .46f), off = CAR_W * carScale() * .62f, before = carX;
        boolean cruise = known && moving;
        if (state == STAY) {
            if (here.complete() && since > 3 && (cruise || since > AUTO_TRIP)) depart();
        } else if (state == LEAVE) {
            float t = clamp((since - .55f) / 1.7f, 0, 1);
            carX = -off + (home + off) * (1 - (1 - t) * (1 - t) * (1 - t));
            for (int i = 0; i < family.length; i++) {               // they jump in one after the other
                Person p = family[i];
                float was = p.board;
                p.board = clamp((since - 1.75f - i * .20f) / .60f, 0, 1);
                if (was < 1 && p.board >= 1) burst(carX, carFoot() - 330 * carScale(), 7);
            }
            if (!aboard && since > 2.95f) {
                aboard = true;
                honk();
            }
            if (since > 3.3f && next.complete()) {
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
            for (int i = 0; i < family.length; i++) {               // out of the car, the driver last
                float was = family[i].board;
                family[i].board = 1 - clamp((since - .35f - (family.length - 1 - i) * .20f) / .60f, 0, 1);
                if (was > 0 && family[i].board <= 0) family[i].jump(26);
            }
            aboard = since < .35f;
            float t = since - 2f;
            if (t > 0) carX += (60 + 1500 * t) * unit * dt;
            if (since > 4) {
                state = STAY;
                since = 0;
            }
        }
        carOwnSpeed = dt > 0 ? (carX - before) / dt : 0;
    }

    private void arrive() {
        state = ARRIVE;
        since = 0;
        pace = 0;
        party = 1;
        sign = 7.5f;
        aboard = true;
        friend = friendSpeed = friendTime = 0;
        for (Person p : family) {
            p.board = 1;
            p.hop = p.hopSpeed = 0;
            p.joy = 3.5f;
        }
    }

    /** Small surprises: somebody hops, a friend looks in, stars fall, fireworks over the big city. */
    private void fun(float dt, float lively) {
        nextFun -= dt;
        nextStar -= dt;
        nextFriend -= dt * lively;
        nextShow -= dt * lively;
        if (state != STAY || !here.complete()) return;
        if (nextFun < 0) {
            nextFun = (awake > 0 ? 5 : 12) + 6 * random.nextFloat();
            Person p = family[random.nextInt(family.length)];
            if (random.nextInt(3) == 0) p.joy = 1.8f;
            else p.jump(48);
            if (awake > 0) emit(p.x + spread(30), p.headY() - 80 * p.scale, spread(40), -110 * unit, 1.6f, 44, 3, WHITE, false);
        }
        if (nextFriend < 0) callFriend(random.nextBoolean());
        boolean night = light[9] > .85f;
        if (nextShow < 0) {
            nextShow = here.place == KL ? 7 + 6 * random.nextFloat() : 30 + 20 * random.nextFloat();
            if (night) firework(width * (random.nextBoolean() ? .10f + .16f * random.nextFloat() : .74f + .16f * random.nextFloat()), height * (.10f + .16f * random.nextFloat()));
        }
        if (nextStar < 0) {
            nextStar = 11 + 14 * random.nextFloat();
            if (!night) return;
            float x = width * (.2f + .7f * random.nextFloat()), y = height * (.04f + .12f * random.nextFloat());
            for (int k = 0; k < 16; k++) emit(x + k * 11 * unit, y - k * 4 * unit, -760 * unit, 270 * unit, .55f + .03f * k, 26 - k * 1.3f, 0, ICE, true);
        }
    }

    /** Petals, flowers and gold sparkles. */
    private void burst(float x, float y, int n) {
        for (int k = 0; k < n; k++) {
            emit(x + spread(24), y + spread(14), spread(250), (-110 - 260 * random.nextFloat()) * unit, .9f + .7f * random.nextFloat(),
                    30 + 34 * random.nextFloat(), k % 3 == 0 ? 1 : k % 3 == 1 ? 2 : 6, k % 3 == 1 ? GOLD : WHITE, k % 3 == 1);
        }
    }

    private void firework(float x, float y) {
        int a = random.nextInt(4), n = light[9] > .5f ? 44 : 26;
        for (int k = 0; k < n; k++) {
            float t = TAU * k / n * 2, v = (k < n / 2 ? 330 : 190) * (.86f + .28f * random.nextFloat()) * unit;
            boolean night = light[9] > .5f;
            emit(x, y, v * (float) Math.cos(t), v * (float) Math.sin(t) - 40 * unit, 1.2f + .6f * random.nextFloat(),
                    night ? 26 + 18 * random.nextFloat() : 26 + 30 * random.nextFloat(), night ? k % 3 == 0 ? 2 : 0 : k % 4 == 0 ? 1 : k % 4 == 2 ? 6 : 2, night ? a * 3 : k % 2 == 0 ? WHITE : GOLD, night || k % 2 == 1);
        }
        emit(x, y, 0, 0, .5f, 420, 0, a * 3, true);
    }

    private void place() {
        if (here == null) return;
        for (int i = 0; i < family.length; i++) {
            Person p = family[i];
            float[] s = STAND[i];
            boolean up = portrait();
            float size = up ? s[3] * width / 1080f : s[1] * zoom, e = smooth(p.board), c = carScale();
            float x = up ? width * s[2] - pan(1) : midX(here.n) + s[0] * zoom + side * 4 * unit;
            float seat = carX + (i == 0 ? 130 : i == 1 ? 50 : i == 2 ? -110 : -270) * c, seatY = carFoot() - 215 * c;
            p.x = x + (seat - x) * e;
            p.foot = floor - (HIGH - FEET) * zoom + (seatY - floor + (HIGH - FEET) * zoom) * e - 230 * unit * (float) Math.sin(Math.PI * p.board);
            p.scale = size * (1 - .55f * e);
        }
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
        return portrait() ? .86f * width / 1080f : .88f * Math.min(height / HIGH, width / 1920f);
    }

    private float carFoot() {
        return floor - (HIGH - LANE) * zoom;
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
        mid(here, false);
        if (next != null) mid(next, true);
        moving(here);
        if (next != null) moving(next);
        draw.flush();
        if (here.shown >= 1 && state != RIDE) people(false);
        friend();
        near(here);
        if (next != null) near(next);
        road();
        butterflies();
        drift(0, DRIFT / 2);
        draw.flush();
        if (state != STAY) car();
        if (here.shown >= 1 && (state == LEAVE || state == ARRIVE)) people(true);
        sparks();
        drift(DRIFT / 2, DRIFT);
        draw.flush();
        sign();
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
        GLES20.glUniform1f(p.at("uRainbow"), (1 - light[9]) * (light[10] * (here.place == CAMERON ? 2.4f : 0) + .40f * smooth(Math.min(1, rainbow * 1.6f))) * (1 - dark));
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
        draw.fog(light[3], light[4], light[5], .16f + .10f * light[9]);
        float x = width / 2f - span / 2 + d * width * .42f - pan(.35f);
        draw.quad(x, floor - HIGH * zoom, span, HIGH * zoom);
        if (s.ready <= FAR_GLOW || light[9] < .05f) return;
        float k = .8f * light[9];
        draw.use(s.texture[FAR_GLOW], k, k * .95f, k * .82f, a);
        draw.lamp();
        draw.quad(x, floor - HIGH * zoom, span, HIGH * zoom);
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
        draw.use(s.texture[GLOW], k, k * .97f, k * .88f, a);
        draw.lamp();
        if (soft) draw.soft(1 - NEXT);
        draw.quad(x, y, span, HIGH * zoom);
        twinkle(s, x, y);
    }

    /** Little sparkles: on the sea by day, on roofs and towers. */
    private void twinkle(Set s, float x, float y) {
        int n = s.place == SONGKHLA ? 26 : s.place == KL ? 18 : 9;
        for (int i = 0; i < n; i++) {
            float u = frac(i * .618f + .13f), v = frac(i * .755f + .31f), t = (float) Math.sin(clock * (1.1 + i % 4 * .3) + i * 2.4);
            float a = Math.max(0, t * 4 - 3) * .9f;
            if (a <= 0) continue;
            float py = s.place == SONGKHLA ? .595f + .075f * v : .30f + .45f * v;
            draw.add(x + (.12f + .76f * u) * span, y + py * HIGH * zoom, (34 + 20 * v) * unit, 2, .02f * i, a, a, a, 0);
        }
    }

    private void near(Set s) {
        if (s.ready <= NEAR) return;
        float x = nearX(s.n);
        if (x > width || x + span < 0) return;
        draw.use(s.texture[NEAR], light[6], light[7], light[8], s == here ? s.shown : 1);
        draw.quad(x, floor - NEAR_HIGH * zoom, span, NEAR_HIGH * zoom);
    }

    /** One picture, side by side as often as needed; it goes on without a seam from place to place. */
    private void road() {
        if (common[ROAD] == 0) return;
        float w = ROAD_W * zoom, y = floor - (HIGH - ROAD_Y) * zoom, h = ROAD_H * zoom;
        double run = at * span * NEAR_NEXT + pan(1.25f);
        float x = (float) -(run - Math.floor(run / w) * w), l = light[9];
        draw.use(common[ROAD], light[6] + .06f * l, light[7] + .04f * l, light[8], 1);
        for (; x < width; x += w) {
            draw.quad(x, y, w + 1, h);
            if (y + h < height) draw.quad(x, y + h - 1, w + 1, height - y - h + 1, 0, .985f, 1, .985f);
        }
    }

    /** What moves in a place: the wheel and cable cars of Genting, the train of Ipoh. */
    private void moving(Set s) {
        if (s.ready <= GLOW || common[BITS] == 0) return;
        float left = midX(s.n), top = floor - HIGH * zoom, a = s == here ? s.shown : 1, n = light[9];
        if (left > width || left + span < 0) return;
        float r = lit(6, 1, n), g = lit(7, .95f, n), b = lit(8, .92f, n);
        if (s.place == GENTING && common[FERRIS] != 0) {
            float x = left + HUB_X * zoom, y = top + HUB_Y * zoom, turn = (float) (clock * .10) + party * .4f, d = 460 * zoom;
            if (n > .1f) glow(x, y, 640 * zoom, 640 * zoom, .34f * n, .16f * n, .42f * n);
            draw.use(common[FERRIS], r, g, b, a);
            draw.turned(x - d / 2, y - d / 2, d, d, turn, x, y);
            draw.use(common[BITS], r, g, b, a);
            for (int i = 0; i < 12; i++) {
                float t = turn + i * TAU / 12, cx = x + RIM * zoom * (float) Math.sin(t), cy = y - RIM * zoom * (float) Math.cos(t), u = 30 + (i % 6) * 52;
                draw.turned(cx - 24 * zoom, cy - 8 * zoom, 48 * zoom, 62 * zoom, .10f * (float) Math.sin(clock * .9 + i), cx, cy,
                        (u - 24) / 1024f, 412 / 512f, (u + 24) / 1024f, 474 / 512f);
            }
            for (int i = 0; i < 5; i++) {
                float t = frac((float) (clock / 62.0) + i / 5f) * 3;
                float[] q = ROPE[Math.min(2, (int) t)];
                float f = t - Math.min(2, (int) t), e = 1 - f;
                float gx = left + (e * e * q[0] + 2 * e * f * q[2] + f * f * q[4]) * zoom, gy = top + (e * e * q[1] + 2 * e * f * q[3] + f * f * q[5]) * zoom;
                float u = 760 + (i % 3) * 88;
                draw.turned(gx - 34 * zoom, gy - 2 * zoom, 68 * zoom, 92 * zoom, .07f * (float) Math.sin(clock * 1.1 + i * 2), gx, gy, (u - 34) / 1024f, 256 / 512f, (u + 34) / 1024f, 348 / 512f);
            }
        } else if (s.place == IPOH) {
            float t = (float) (clock % 30) / 17f;
            if (t > 1) return;
            float w = 655 * 1.02f * zoom, h = 84 * 1.02f * zoom, x = left - w + (span + w) * t, y = top + 862 * zoom - h;
            a *= clamp(1.8f - 9 * Math.abs((float) (s.n - at)), 0, 1);       // not before we are nearly there
            if (a <= 0) return;
            draw.use(common[BITS], r, g, b, a);
            draw.quad(x, y, w, h, 270 / 1024f, 2 / 512f, 925 / 1024f, 86 / 512f);
            if (n > .4f && a > .9f) glow(x + w, y + h * .62f, 260 * zoom, 130 * zoom, .7f * n, .6f * n, .35f * n);
        }
    }

    /** The friend of this place: dolphin, cat, coffee, strawberry, hornbill, monkey, tiger. */
    private void friend() {
        if (friend <= .01f || common[FRIENDS] == 0) return;
        float s = friendScale(), x = friendX(), base = floor - (HIGH - ROAD_Y) * zoom + 12 * zoom, h = 320 * s, n = light[9];
        float up = Math.min(friend, 1.15f), y = base - h * up - friendHop * .5f * s, tilt = .05f * (float) Math.sin(clock * 3.2) * Math.min(1, up);
        draw.use(common[FRIENDS], lit(6, 1, n), lit(7, .96f, n), lit(8, .94f, n), 1);
        draw.turned(x - 150 * s, y, 300 * s, h, tilt, x, base, here.place / 7f + .0005f, 0, (here.place + 1) / 7f - .0005f, 1);
    }

    /** The gold name plate comes down from the top after each arrival. */
    private void sign() {
        if (sign <= 0 || common[SIGNS] == 0 || state == RIDE) return;
        float t = smooth(Math.min(1, Math.min(sign / .5f, (7.5f - sign) / .6f)));
        float w = (portrait() ? .80f * width : 640 * unit), h = w * 210 / 760;
        float x = (width - w) / 2, y = -h + (h + (portrait() ? .13f * height : 118 * unit)) * t;
        draw.use(common[SIGNS], 1, 1, 1, t);
        draw.quad(x, y, w, h, 0, here.place / 7f, 1, (here.place + 1) / 7f);
        float shine = frac((7.5f - sign) * .4f);
        draw.add(x + w * (.06f + .88f * shine), y + h * .04f, 70 * unit * t, 2, shine * .3f, .9f * t, .8f * t, .5f * t, 0);
        draw.flush();
    }

    /** By day three butterflies visit the flowers. */
    private void butterflies() {
        float day = clamp(1.2f - light[9] * 2, 0, 1);
        if (day <= 0 || common[BITS] == 0 || state == RIDE) return;
        for (int i = 0; i < 3; i++) {
            float t = (float) clock * (.5f + .1f * i) + i * 2.1f, wing = .25f + .75f * Math.abs((float) Math.sin(clock * (9 + i)));
            float x = width * (i == 0 ? .13f : i == 1 ? .86f : .24f) + 90 * unit * (float) Math.sin(t) - pan(1.2f), y = floor - (250 + 46 * (float) Math.sin(t * 1.7) + 40 * i) * zoom;
            float s = (52 - 6 * i) * zoom;
            draw.use(common[BITS], i == 1 ? .75f : 1, i == 2 ? .8f : 1, 1, day);
            draw.turned(x - s * wing, y - s, 2 * s * wing, 2 * s, .25f * (float) Math.cos(t), x, y, 528 / 1024f, 250 / 512f, 652 / 1024f, 366 / 512f);
        }
    }

    /** Those who stand on the promenade, or those in the air between promenade and car. */
    private void people(boolean flying) {
        float n = light[9], r = lit(6, .99f, n), g = lit(7, .94f, n), b = lit(8, .92f, n), lively = awake > 0 ? 1 : .7f;
        for (Person p : family) {
            if (p.board >= 1 || p.board > 0 != flying) continue;
            if (!flying) {
                float w = 230 * p.scale * (1 - Math.min(.5f, p.hop / 300));
                shadow(p.x, p.foot - 2 * unit, w, 40 * p.scale, .42f, 0);
            }
            p.draw(draw, here.texture[PEOPLE], (float) clock, lively, r, g, b);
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
        if (common[CAR] == 0 || common[EMPTY] == 0 || common[WHEEL] == 0) return;
        float s = carScale(), foot = carFoot();
        if (carX > width + CAR_W * s * .6f || carX < -CAR_W * s * .6f) return;
        float slope = 0;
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
        draw.use(common[aboard ? CAR : EMPTY], r, g, b, 1);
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
        int spray = (int) (run * 1.7f);
        for (int k = 0; k < spray; k++) {
            int w = random.nextInt(3) == 0 ? 2 : 0;
            emit(wheelAt[w] - 40 * s, foot - 14 * unit, -(120 + 380 * random.nextFloat()) * unit * run - speedPx * .35f, (-50 - 230 * random.nextFloat()) * unit * run,
                    .4f + .4f * random.nextFloat(), 24 + 40 * random.nextFloat(), 4, WHITE, false);
        }
        if (run > .4f && random.nextInt(3) == 0) {
            emit(carX - 540 * s, foot - (80 + 320 * random.nextFloat()) * s, -(200 + 200 * random.nextFloat()) * unit - speedPx * .2f, spread(50), 1 + random.nextFloat(), 26 + 24 * random.nextFloat(), 2, GOLD, true);
        }
    }

    private final float[] wheelAt = new float[4];

    private void balloons() {
        if (common[BITS] == 0) return;
        for (int i = 0; i < 3; i++) {
            Set s = find(i < 2 ? CAMERON : SONGKHLA);
            if (s == null || s.ready <= MID) continue;
            float size = (i == 1 ? 190 : 300) * unit, a = s == here ? s.shown : 1;
            float x = midX(s.n) + span * (i == 0 ? .74f : i == 1 ? .28f : .72f) + 26 * unit * (float) Math.sin(clock * .13 + i * 2);
            if (portrait()) x = width * (i == 1 ? .17f : .80f) + (float) (s.n - at) * span * NEXT + 20 * unit * (float) Math.sin(clock * .13 + i * 2);
            float y = floor - HIGH * zoom * (i == 0 ? .93f : i == 1 ? .86f : .90f) + 16 * unit * (float) Math.sin(clock * .31 + i);
            float n = light[9];
            draw.use(common[BITS], lit(6, 1, n), lit(7, .92f, n), lit(8, .88f, n), a);
            draw.turned(x - size * .37f, y, size * .74f, size, .03f * (float) Math.sin(clock * .4 + i), x, y + size * .5f, 0, 0, 256 / 1024f, 350 / 512f);
            float fire = n * (.30f + .12f * (float) Math.sin(clock * 2.3 + i) + .3f * party);
            if (n > .1f) glow(x, y + size * .45f, size * .95f, size * 1.05f, fire, .55f * fire, .22f * fire);
        }
    }

    private Set find(int place) {
        return here.place == place ? here : next != null && next.place == place ? next : null;
    }

    // ---- petals, fireflies and sparks ----------------------------------------------------------------------------

    private void air(float dt) {
        for (int i = 0; i < DRIFT; i++) {
            int o = i * 4;
            float s = drift[o + 2], p = drift[o + 3] * TAU, night = light[9] > .6f ? 1 : 0;
            drift[o + 1] += dt * (night > 0 ? .012f * (float) Math.sin(clock * .5 + p) : .022f + .030f * s);
            drift[o] += dt * (.010f + .016f * (float) Math.sin(clock * .6 + p) - side * .02f) - dt * speedPx / width * .55f * (.45f + .9f * s);
            drift[o] -= (float) Math.floor(drift[o]);
            drift[o + 1] -= (float) Math.floor(drift[o + 1]);
        }
        for (int i = 0; i < SPARKS; i++) {
            int o = i * 13;
            if (spark[o + 4] <= 0) continue;
            spark[o + 4] -= dt;
            int kind = (int) spark[o + 7];
            float drag = 1 - dt * (kind == 4 ? 1.5f : 1.1f), fall = kind == 3 || kind == 5 ? -10 : kind == 4 ? 210 : kind == 6 ? 90 : 130;
            spark[o + 2] *= drag;
            spark[o + 3] = spark[o + 3] * drag + fall * unit * dt;
            spark[o] += spark[o + 2] * dt;
            spark[o + 1] += spark[o + 3] * dt;
        }
    }

    /** By day petals, by night fireflies near the ground and gold dust above. */
    private void drift(int from, int to) {
        float night = smooth(clamp((light[9] - .45f) * 3, 0, 1));
        for (int i = from; i < to; i++) {
            int o = i * 4;
            float s = drift[o + 2], p = drift[o + 3], x = drift[o] * (width + 60 * unit) - 30 * unit, y = drift[o + 1] * (height + 40 * unit) - 20 * unit;
            float seen = clear(x, y);
            if (night < 1 && i % 2 == 0) {
                float a = (1 - night) * .85f * seen, l = .35f + .65f * light[7];
                draw.add(x, y, (20 + 18 * s) * unit, i % 12 == 0 ? 1 : 6, p + (float) clock * (.04f + .05f * s), l * a, l * a, l * a, a);
            }
            if (night > 0) {
                float a = night * seen * (.30f + .60f * Math.max(0, (float) Math.sin(clock * (.8 + s) + p * TAU))), fy = height * (.42f + .50f * drift[o + 1]);
                draw.add(x, fy, (15 + 15 * s) * unit, 0, 0, a, .82f * a, .36f * a, 0);
            }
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
            float turn = kind == 3 ? .02f * (float) Math.sin(clock * 3 + i) : kind == 5 ? .02f * (float) Math.sin(clock * 5 + i) : spark[o + 8] + life * (kind == 6 || kind == 1 ? .5f : .15f);
            draw.add(spark[o], spark[o + 1], size, kind, turn, spark[o + 9] * a * (kind == 4 ? .3f + .7f * light[6] : 1),
                    spark[o + 10] * a * (kind == 4 ? .3f + .7f * light[7] : 1), spark[o + 11] * a * (kind == 4 ? .3f + .7f * light[8] : 1), spark[o + 12] > 0 ? 0 : a);
        }
    }

    /** Fades flakes that would cross a face. */
    private float clear(float x, float y) {
        if (state == RIDE) return 1;
        for (Person p : family) {
            float r = 130 * p.scale;
            if (Math.abs(x - p.x) < r && Math.abs(y - p.headY()) < r) return .1f;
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
