package com.jw.malaytrip;

import android.Manifest;
import android.app.Activity;
import android.app.WallpaperManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Full-screen preview that can be touched, with three large buttons: drive on, use the car's speed, set as wallpaper.
 * It keeps the screen the way it is turned; see screenOrientation in the manifest.
 */
public final class MainActivity extends Activity implements SurfaceHolder.Callback {
    private Renderer renderer;
    private SharedPreferences prefs;
    private TextView speed;
    private TextView status;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        renderer = new Renderer(this);
        prefs = createDeviceProtectedStorageContext().getSharedPreferences(Renderer.PREFS, MODE_PRIVATE);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);

        SurfaceView picture = new SurfaceView(this);
        picture.getHolder().addCallback(this);
        picture.setOnTouchListener((v, event) -> {
            renderer.touch(event);
            return true;
        });
        root.addView(picture);

        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(16), dp(10), dp(16), dp(12));
        panel.setBackground(round(0xC02B1B45));
        status = new TextView(this);
        status.setTextSize(18);
        status.setGravity(Gravity.CENTER);
        panel.addView(status);
        TextView hint = new TextView(this);
        hint.setText(R.string.hint);
        hint.setTextColor(0xFFFFF3DC);
        hint.setTextSize(16);
        hint.setGravity(Gravity.CENTER);
        panel.addView(hint);
        LinearLayout row = new LinearLayout(this);
        row.addView(button(R.string.next, 0xFF13807C, v -> renderer.nextScene()), cell());
        speed = button(R.string.speed_off, 0xFF6A5496, v -> toggleSpeed());
        row.addView(speed, cell());
        row.addView(button(R.string.set, 0xFFD8456A, v -> openPicker()), cell());
        panel.addView(row);

        FrameLayout.LayoutParams place = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.BOTTOM);
        place.setMargins(dp(16), dp(16), dp(16), dp(16));
        root.addView(panel, place);
        setContentView(root);
    }

    @Override
    protected void onResume() {
        super.onResume();
        showSpeed();
        boolean on = Keeper.running(this);
        status.setText(on ? R.string.status_on : R.string.status_off);
        status.setTextColor(on ? 0xFF8CF5A8 : 0xFFFFD36B);
        renderer.visible(true);
    }

    @Override
    protected void onPause() {
        renderer.visible(false);
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        renderer.release();
        super.onDestroy();
    }

    @Override
    public void surfaceCreated(SurfaceHolder holder) { }

    @Override
    public void surfaceChanged(SurfaceHolder holder, int format, int width, int height) {
        renderer.surface(holder.getSurface(), width, height);
    }

    @Override
    public void surfaceDestroyed(SurfaceHolder holder) {
        renderer.surfaceGone();
    }

    /** Speed is off until the owner switches it on here and allows location. */
    private void toggleSpeed() {
        if (!speedOn() && !Car.allowed(this)) {
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
        } else {
            setSpeed(!speedOn());
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] names, int[] results) {
        if (results.length == 0) return;                // the question was interrupted
        setSpeed(Car.allowed(this));
        if (!Car.allowed(this)) Toast.makeText(this, R.string.speed_denied, Toast.LENGTH_LONG).show();
    }

    private boolean speedOn() {
        return prefs.getBoolean(Car.SPEED, false) && Car.allowed(this);
    }

    private void setSpeed(boolean on) {
        prefs.edit().putBoolean(Car.SPEED, on).apply();
        showSpeed();
        renderer.speedChanged();
    }

    private void showSpeed() {
        speed.setText(speedOn() ? R.string.speed_on : R.string.speed_off);
    }

    /** Opens the system preview for this wallpaper; falls back to the general live-wallpaper list. */
    private void openPicker() {
        Intent direct = new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER).putExtra(
                WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,
                new ComponentName(this, TripWallpaperService.class));
        if (!open(direct) && !open(new Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER))) {
            Toast.makeText(this, R.string.no_picker, Toast.LENGTH_LONG).show();
        }
    }

    private boolean open(Intent intent) {
        try {
            startActivity(intent);
            return true;
        } catch (RuntimeException e) { // not found, or blocked by the car's firmware
            return false;
        }
    }

    private TextView button(int text, int color, View.OnClickListener action) {
        TextView b = new TextView(this);
        b.setText(text);
        b.setTextColor(Color.WHITE);
        b.setTextSize(20);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dp(64));
        b.setBackground(round(color));
        b.setOnClickListener(action);
        return b;
    }

    private LinearLayout.LayoutParams cell() {
        LinearLayout.LayoutParams p =
                new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        p.setMargins(dp(8), dp(12), dp(8), 0);
        return p;
    }

    private GradientDrawable round(int color) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(16));
        return d;
    }

    private int dp(int v) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }
}
