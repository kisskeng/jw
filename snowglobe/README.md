# Christmas Snow Globe live wallpaper

A second wallpaper for 1920x1080 car screens (built for the BYD Atto 3, also works in portrait).
The photo sits in a snow globe in a Christmas forest. It is drawn live with OpenGL ES 2.0, so it answers
where the finger touches. No permissions, no network, no libraries.

| Touch | What happens |
|---|---|
| Any touch | Snowflakes and stars burst from the finger |
| Tap the globe | The globe rocks and its snow swirls |
| Tap outside it | The fairy lights dance for 6 seconds |
| Slide | Stardust follows the finger and the wind blows the snow |
| Double-tap | Next colour mood (gold, colourful, aurora, rose) and Santa's sleigh |

The sleigh also passes every 90 seconds. From 19:00 to 6:00 the picture is 30% dimmer.
Drawing runs at up to 30 frames a second and stops completely while the wallpaper is hidden.

- `android/src/.../Scene.java`, `Shaders.java`: the picture. Only GLES20 calls, so it can also run on a desktop.
- `Renderer.java`: GL thread, EGL, retry after driver errors. `Gestures.java`: tap, double-tap, slide.
- `art/globe.py`, `art/backgrounds.py`: make the textures in `android/assets/` from the photo and the forest pictures.
- `build.sh`: builds and signs `dist/ChristmasSnowGlobe_v1.0.apk`.

The textures, thumbnail and icon show the photo, so they are git-ignored: this repository is public.
