# Plush Trip live wallpaper

A sixth wallpaper for 1920x1080 car screens (built for the BYD Atto 3, also works in portrait).
Five plush friends drive an open pink car through five sweet places: a strawberry village, a milk lake with donuts,
a moon castle, a rainbow cloud hill and a tulip field with a candy train. Everything is an original design.
Drawn live with OpenGL ES 2.0. No internet permission, no libraries.

The friends: Plumi (plum kitten with wings), Berry (cream kitten with a strawberry hat), Nimbus (lilac cloud lamb),
Minty (mint baby dragon) and Maple (caramel red panda). Each one has five postures: waving, cheering, sitting, dancing, riding.

| Touch | What happens |
|---|---|
| Tap a friend | A hop, smiling eyes, waving arms and a small gift; every fourth tap everybody joins in |
| Tap the cloud sled (rainbow hill) | It runs down the hill and comes in again from the top |
| Tap the sky | A heart or a star opens in the sky |
| Tap the ground | A puff of sugar, the lamps shine brighter |
| Slide | Looks around; a ribbon of stars and petals follows the finger |
| Double-tap | Everybody gets in, the car drives to the next place |
| Tap the car, or double-tap, on the way | Horn and headlights; a double-tap also drives faster |

By itself: the friends breathe, nod, blink and hop; petals fall; the light follows the clock (soft day, sunset, dim calm
night); the trip goes on every 4 minutes. With "Car speed" switched on, the pink car drives as long as the real one does.

## Staying after the car is switched off, no turning screen
The same as in the arena wallpaper: `Keeper.java` and `screenOrientation="locked"`. See `../arena/README.md`.

## Code
- `android/`: the same engine as `../journey`, with its own `Scene.java`, `Group.java` (arms, riders) and `Shaders.java`.
- `art/friends.py`: models the friends with real fur and renders postures and eyes (Blender Cycles, `pip install bpy==5.2.6 numpy pillow`).
- `art/places.py`: the five places, day and lamp light apart. `art/props.py`: car, wheel, cat balloon, train, cloud sled.
- `art/pictures.py`: turns the renders into textures (needs OpenCV and Chromium). A private figure of a child is optional input.
- `build.sh`: builds and signs `dist/PlushTrip_v1.0.apk`.
- Textures, icon and APK are not in this repository because it is public.
