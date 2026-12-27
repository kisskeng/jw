# Family Snow Trip live wallpaper

A fifth wallpaper for 1920x1080 car screens (built for the BYD Atto 3, also works in portrait).
A family, painted as anime figures, drives through five invented snowy places: a log-cabin village, a frozen lake
with an igloo, an ice castle, a sledge hill, and a snow field with a viaduct, a steam train and balloons.
Drawn live with OpenGL ES 2.0. No internet permission, no libraries.

| Touch | What happens |
|---|---|
| Tap a person | A hop, smiling eyes, hearts; every fourth tap everybody joins in |
| Tap the snow tube (sledge hill) | It runs down the hill and comes in again from the top |
| Tap the sky | Fireworks at night, snow crystals by day |
| Tap the ground | A puff of snow, the lamps shine brighter |
| Slide | Looks around; snow swirls after the finger |
| Double-tap | Everybody gets in, the car drives to the next place |
| Tap the car, or double-tap, on the way | Horn and headlights; a double-tap also drives faster |

By itself: people breathe, nod, blink and hop; the light follows the clock (dawn, day, sunset, night with northern
lights); the trip goes on every 4 minutes. A minute after the last touch everything becomes calmer.
With "Car speed" switched on, the painted car drives as long as the real one does, faster or slower with it.

## Staying after the car is switched off, no turning screen
The same as in the arena wallpaper: `Keeper.java` and `screenOrientation="locked"`. See `../arena/README.md`.
The place is remembered, so the trip goes on from there.

## Code
- `android/src/.../Scene.java`, `Group.java`, `Draw.java`, `Shaders.java`, `Program.java`: the picture. Only GLES20 calls,
  so it can also run on a desktop. `Group.java` moves one flat picture of several people with a fine net.
- `Renderer.java`, `Textures.java`, `Car.java`, `Motion.java`: GL thread, decoding in the background, sensors and speed.
- `art/places.py`: builds and renders the five places with Blender Cycles (`pip install bpy==5.2.6 numpy`), day and lamp
  light apart. `art/sprites.py`: car, balloon, train and small effects as SVG (needs Chromium).
  `art/pictures.py`: gives the renders a painted look and writes the textures.
- The painted look uses the network of `bryandlee/animegan2-pytorch` (MIT licence).
- The scripts that turn the photos into figures hold details of the family's faces. They, the pictures, the icon and the
  APK are not in this repository because it is public.
- `build.sh`: builds and signs `dist/SnowTrip_v1.0.apk`.
