package com.jw.thaipop;

import android.Manifest;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.hardware.display.DisplayManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.SystemClock;
import android.util.Log;
import android.view.Display;
import android.view.Surface;

/**
 * What the wallpaper knows about the car: light and movement sensors when the screen has them, and speed from GPS
 * only when the owner has switched it on. Positions are never kept. Everything runs on the GL thread and only while visible.
 */
final class Car implements SensorEventListener, LocationListener {
    static final String SPEED = "speed";
    private static final String TAG = "ThaiPopUp";

    private final Context context;
    private final Handler handler;
    private final SharedPreferences prefs;
    private final SensorManager sensors;
    private final Display display;
    private final Motion motion = new Motion();
    private boolean running;
    private boolean accelerometer;
    private boolean hasLight;
    private boolean lightWorks;              // some units report 0 for ever: trust it only after it has seen light
    private float dark;

    private final float[] gravity = new float[3];
    private boolean gravityKnown;
    private float right;
    private float forward;

    Car(Context context, Handler handler, SharedPreferences prefs) {
        this.context = context;
        this.handler = handler;
        this.prefs = prefs;
        sensors = (SensorManager) context.getSystemService(Context.SENSOR_SERVICE);
        display = ((DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE)).getDisplay(Display.DEFAULT_DISPLAY);
    }

    static boolean allowed(Context context) {
        return context.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    void start() {
        if (running) return;
        running = true;
        gravityKnown = false;
        accelerometer = listen(Sensor.TYPE_ACCELEROMETER, SensorManager.SENSOR_DELAY_GAME);
        hasLight = listen(Sensor.TYPE_LIGHT, SensorManager.SENSOR_DELAY_NORMAL);
        if (!prefs.getBoolean(SPEED, false) || !allowed(context)) return;
        try {
            LocationManager gps = (LocationManager) context.getSystemService(Context.LOCATION_SERVICE);
            gps.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000, 0, this, handler.getLooper());
        } catch (RuntimeException e) {          // no GPS in this unit, or blocked by its firmware
            Log.w(TAG, "No speed", e);
        }
    }

    void stop() {
        if (!running) return;
        running = false;
        if (sensors != null) sensors.unregisterListener(this);
        try {
            ((LocationManager) context.getSystemService(Context.LOCATION_SERVICE)).removeUpdates(this);
        } catch (RuntimeException e) {
            Log.w(TAG, "GPS did not stop", e);
        }
        motion.forget();
        right = forward = 0;
    }

    /** Passes the latest values on; called before every frame. */
    void tell(Scene scene) {
        long now = SystemClock.elapsedRealtime();
        motion.age(now);
        scene.setDark(hasLight ? dark : 0f);
        if (accelerometer) scene.setCar(motion.kmh(), motion.moving(), right, forward);
        else scene.setCar(motion.kmh(), motion.moving(), motion.right(), motion.forward());
    }

    boolean parked() {
        return motion.kmh() >= 0 && !motion.moving();
    }

    private boolean listen(int type, int delay) {
        if (sensors == null) return false;
        Sensor sensor = sensors.getDefaultSensor(type);
        return sensor != null && sensors.registerListener(this, sensor, delay, handler);
    }

    @Override
    public void onSensorChanged(SensorEvent e) {
        if (e.sensor.getType() == Sensor.TYPE_LIGHT) {
            if (e.values[0] > 30f) {
                dark = 0f;
                lightWorks = true;
            } else if (e.values[0] < 10f && lightWorks) {
                dark = 1f;
            }
            return;
        }
        float follow = gravityKnown ? .01f : 1f;                 // what stays the same for seconds is gravity
        for (int i = 0; i < 3; i++) gravity[i] += (e.values[i] - gravity[i]) * follow;
        gravityKnown = true;
        float x = e.values[0] - gravity[0], y = e.values[1] - gravity[1];
        int turn = display == null ? Surface.ROTATION_0 : display.getRotation();
        float across = turn == Surface.ROTATION_90 ? -y : turn == Surface.ROTATION_180 ? -x : turn == Surface.ROTATION_270 ? y : x;
        right += (across - right) * .1f;
        forward += (gravity[2] - e.values[2] - forward) * .1f;
    }

    @Override
    public void onLocationChanged(Location l) {
        if (l.hasSpeed()) {
            motion.fix(SystemClock.elapsedRealtime(), l.getSpeed(), l.hasBearing() ? l.getBearing() : Float.NaN);
        }
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) { }

    @Override
    public void onStatusChanged(String provider, int status, Bundle extras) { }

    @Override
    public void onProviderEnabled(String provider) { }

    @Override
    public void onProviderDisabled(String provider) { }
}
