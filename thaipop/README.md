# Thai Pop-Up live wallpaper

A third wallpaper for 1920x1080 car screens (built for the BYD Atto 3, also works in portrait).
Two children in Thai costume, cut from a photo, stand as paper figures in a pop-up book of four Thai scenes:
lotus pond, rice fields, sea, garden with lanterns. The scenes are invented; none is a real place.
Drawn live with OpenGL ES 2.0. No internet permission, no libraries.

| Touch | What happens |
|---|---|
| Tap a child | It hops and swings round, with hearts |
| Tap the garland | It swings and drops jasmine |
| Slide the sky | Moves the sun; it goes back by itself |
| Slide elsewhere | Petals and wind |
| Double-tap | The page turns to the next scene |

| Car | What the picture does |
|---|---|
| Time | Sun, moon, sky, lanterns, stars and fireflies follow the clock |
| Light | In a tunnel or garage the picture dims and the lanterns come on. Needs a light sensor in the screen |
| Speed | Petals, clouds and the silk ribbon run faster. Off until the owner switches it on and allows location |
| Bends and braking | The garland swings. Uses the accelerometer, or GPS when there is none |

With the speed on, moving means calm: the children stand still, no page turns, taps only give a small burst.
Without it the wallpaper cannot know that the car moves; it then calms down 60 seconds after the last touch.
A new scene opens after 10 minutes away from the home screen, or every 3 minutes while known to be parked.

The children move only as whole cards. Their faces, bodies and clothes are the pixels of the photo.

- `android/src/.../Scene.java`, `Shaders.java`: the picture. Only GLES20 calls, so it can also run on a desktop.
- `Renderer.java`: GL thread and EGL. `Textures.java`: background decoding. `Car.java`: sensors and GPS.
  `Motion.java`: moving, parked or unknown. `Gestures.java`: tap, double-tap, slide.
- `art/scenes.py`: draws the scenes as SVG and renders them with Chromium. `art/children.py`: cuts out the two figures.
- `build.sh`: builds and signs `dist/ThaiPopUp_v1.1.apk`.

The textures, thumbnail and icon are git-ignored because they show the photo: this repository is public.
