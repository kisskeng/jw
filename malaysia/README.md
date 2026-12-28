# Family Malaysia Trip live wallpaper

A seventh wallpaper for 1920x1080 car screens (built for the BYD Atto 3, also works in portrait).
A cartoon family drives from Songkhla to Kuala Lumpur with seven stops: Songkhla, Penang, Ipoh, Cameron Highlands,
Genting Highlands, Batu Caves, Kuala Lumpur. New outfits at every stop. The people are invented cartoon figures, drawn in
code; no photo is used. The places are simplified drawings without logos. OpenGL ES 2.0, no internet permission, no libraries.

| Touch | What happens |
|---|---|
| Tap a person | A hop, a laugh, hearts; every fourth tap everybody joins in |
| Tap the sky | Fireworks at night; flowers and a rainbow by day |
| Tap the ground | A local friend looks out: dolphin, cat, white coffee, strawberry, hornbill, monkey, tiger |
| Slide | Looks around; petals follow the finger |
| Double-tap | The car comes, everybody jumps in, and it drives to the next place |
| Tap the car, or double-tap, on the way | Horn and headlights; a double-tap also drives faster |

By itself: people wave, nod and blink; the ferris wheel, cable cars and the train move; butterflies and petals by day,
fireflies, lamps and lit windows at night; a name plate shows each stop. The trip goes on every 4 minutes.
With "Car speed" switched on, the painted car drives as long as the real one does.

## Staying after the car is switched off, no turning screen
`Keeper.java` and `screenOrientation="locked"`, the same as in the arena wallpaper. See `../arena/README.md`.
The place is remembered, so the trip goes on from there.

## Code
- `android/src/.../Scene.java`, `Person.java`, `Draw.java`, `Shaders.java`, `Program.java`: the picture. Only GLES20 calls.
- `Renderer.java`, `Textures.java`, `Car.java`, `Motion.java`: GL thread, decoding in the background, sensors and speed.
- `art/`: every picture as SVG. `python -X utf8 art/build_art.py` renders them all (needs Chrome and Pillow);
  `kit.py` tools, `people.py` figures, `places.py` the seven stops, `sprites.py` car, friends, name plates, effects.
- `build.sh`: builds and signs `dist/MalaysiaTrip_v1.0.apk`.
