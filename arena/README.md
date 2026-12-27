# Golden Arena live wallpaper

A fourth wallpaper for 1920x1080 car screens (built for the BYD Atto 3, also works in portrait).
A 3D block arena with cartoon bots, flying targets and a crystal blaster in the player's hands.
All shapes, figures and pictures are original. No game files, names, logos or video frames are used.
Drawn live with OpenGL ES 2.0. No internet permission, no libraries.

| Touch | What happens |
|---|---|
| Tap a bot | A beam of light; the bot pops into its blocks and builds itself again |
| Tap a target | It bursts and comes back |
| 5 hits in a row | Party: confetti, the bots dance |
| Slide | Looks around, the blaster turns over |
| Double-tap | The next look rolls over the arena: golden day, ruby sunset, neon night, candy |

It plays by itself for a minute after the last touch, then only breathes, so that it does not distract the driver.
At night the picture is 30 % darker.

## Staying after the car is switched off
Android stores the chosen live wallpaper and starts it again. `Keeper.java` is the spare wheel: if the firmware has
removed it during a restart, a still picture of the arena is set and the app says "not set yet". An app may not start
a live wallpaper by itself. A wallpaper that the owner has chosen instead is left alone.

## No turning screen
`screenOrientation="locked"` keeps the screen the way it is turned while the app is open.
The system's own preview screen, with the final "set" button, belongs to the car and cannot be changed from here.

## Code
- `android/src/.../Scene.java`, `Bot.java`, `Effects.java`, `Shaders.java`, `Theme.java`, `M4.java`, `Program.java`:
  the picture. Only GLES20 calls, so it can also run on a desktop.
- `Renderer.java`: GL thread and EGL; drops smooth edges for good when the GPU is too slow. `Textures.java`: background decoding.
- `art/world.py`: all geometry, written to `world.bin`. `art/bake.py`: bakes the light of the four looks with Blender
  Cycles (`pip install bpy==5.2.6 numpy`). `art/light.py`: removes the grain and writes `light_*.webp`.
  `art/pictures.py`: faces, comic words and clouds (needs Chromium and the Luckiest Guy font, Apache License 2.0).
- `still_*.webp`, the icon and the thumbnail are frames of the running scene.
- `build.sh`: builds and signs `dist/BlockArena_v1.0.apk`.
