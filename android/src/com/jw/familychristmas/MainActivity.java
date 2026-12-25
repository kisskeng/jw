package com.jw.familychristmas;

import android.app.Activity;
import android.app.WallpaperManager;
import android.content.ComponentName;
import android.content.Intent;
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

/** Full-screen preview with two large buttons: change costume, set as wallpaper. */
public final class MainActivity extends Activity implements SurfaceHolder.Callback {
    private Player player;
    private SurfaceView video;
    private boolean resumed;
    private boolean surfaceReady;
    private boolean portrait;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        player = new Player(this, false);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);

        video = new SurfaceView(this);
        video.getHolder().addCallback(this);
        root.addView(video);

        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(20), dp(14), dp(20), dp(16));
        panel.setBackground(round(0xCC1A0E0E));
        TextView hint = new TextView(this);
        hint.setText(R.string.hint);
        hint.setTextColor(0xFFF3E9DC);
        hint.setTextSize(16);
        hint.setGravity(Gravity.CENTER);
        panel.addView(hint);
        LinearLayout row = new LinearLayout(this);
        row.addView(button(R.string.next, 0xFF1F6B3A, v -> player.change()), cell());
        row.addView(button(R.string.set, 0xFFB3202A, v -> openPicker()), cell());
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
        resumed = true;
        play();
    }

    @Override
    protected void onPause() {
        resumed = false;
        player.stop();
        super.onPause();
    }

    @Override
    public void surfaceCreated(SurfaceHolder holder) { }

    @Override
    public void surfaceChanged(SurfaceHolder holder, int format, int width, int height) {
        surfaceReady = true;
        portrait = height > width;
        play();
    }

    @Override
    public void surfaceDestroyed(SurfaceHolder holder) {
        surfaceReady = false;
        player.stop();
    }

    private void play() {
        if (resumed && surfaceReady) player.start(video.getHolder().getSurface(), portrait);
    }

    /** Opens the system preview for this wallpaper; falls back to the general live-wallpaper list. */
    private void openPicker() {
        Intent direct = new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER).putExtra(
                WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,
                new ComponentName(this, FamilyWallpaperService.class));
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
