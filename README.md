# Family Christmas live wallpaper

Android live wallpaper for a car head unit with a rotating 1920x1080 screen (built for the BYD Atto 3).
Four outfits (original, Santa, elf, reindeer). Double-tap the home screen to change; it also changes
by itself about every 30 seconds.

The photo, rendered clips, thumbnail and APK are **not** in this repository because it is public.

## How it works
- `android/`: no-dependency Java app. `Player` loops `idle_N` and plays `change_N` between outfits.
  Clips are H.264 Main 4.1, 1080p, 24 fps, no audio, with separate `_land` and `_port` files.
  The decoder is released whenever the wallpaper is hidden. No permissions are requested.
- `art/scene.py`: cutout, room, hats and outfit colours. Only the adults are changed; the children's
  pixels are locked.
- `art/render.py`: renders one clip.

## Build
    ART_DIR=/path/to/art python3 art/render.py land idle 0 android/assets/idle_0_land.mp4   # etc.
    ANDROID_HOME=... KEYSTORE=... KEYSTORE_PASS=... ./build.sh

`android/res/drawable-nodpi/` needs `icon.png` and `thumb.jpg`. Keep the same keystore between
versions, otherwise the old app must be uninstalled first.

## Second wallpaper
`snowglobe/` holds a touch-reactive snow globe wallpaper. See its README.

## Third wallpaper
`thaipop/` holds a Thai pop-up book that follows the time, light and speed. See its README.

## Fourth wallpaper
`arena/` holds a 3D block arena with cartoon bots and a crystal blaster. See its README.

## Fifth wallpaper
`journey/` holds a family snow trip through five painted places. See its README.

## Sixth wallpaper
`kawaii/` holds a trip of five plush friends through five sweet places. See its README.

## Seventh wallpaper
`malaysia/` holds a cartoon family road trip from Songkhla to Kuala Lumpur. See its README.
