# Floating desk in a meadow, built in Blender by talking to Claude

A 5-second 3D shot made from one reference picture. No modelling by hand and no downloaded 3D models or textures (only the sound recordings are downloaded): about 1,400 lines of Python build the desk, laptop, plants, clock, cup, books, bubbles and roughly 936,000 blades of grass, then animate, light, render and grade them.

This repo has everything: the code, the prompts, the mistakes and the timings.

<p align="center"><img src="media/comparison.webp" width="400" alt="Split screen: final render on top, grey mesh preview below, with wireframe, clay and plain-colour stages sweeping across"></p>

[Final video](media/final.mp4) · [Comparison video](media/comparison.mp4) (both with sound) · [Still](media/still.jpg)

![Wireframe, clay, plain colours, final](media/stages.jpg)

## Run it

You need [Blender 5.3 or newer](https://www.blender.org/download/), [FFmpeg](https://ffmpeg.org/download.html) and Python 3.10+. A GPU helps a lot.

```bash
git clone https://github.com/anubhavcore/floating-desk-blender.git
cd floating-desk-blender
pip install -r requirements.txt

python make.py check       # movement test, renders nothing
python make.py preview     # grey mesh video
python make.py blend       # floating_desk.blend, to open and explore in Blender
```

When you like the movement:

```bash
python make.py frames      # final-quality frames, can be stopped and resumed
python make.py video       # glow, colour grade and MP4, no new render
python make.py comparison  # the vertical split-screen above
python make.py sound       # adds the sound design to both
```

If Blender isn't found, add `--blender /path/to/blender`. For a quick look, add `--res 960 --samples 24` to `frames`. Frames that exist are skipped, so delete `renders/final` before changing size or quality.

**Tested on** Windows 11, Blender 5.3.1, RTX 4050 Laptop (6 GB). An earlier version of the same scene scripts also rendered on Linux in Google Colab. macOS and AMD/Intel GPUs are untested; please open an issue if something breaks.

## How long it takes

Same two frames, 1920×1080, 64 samples:

| Machine | Per frame | 120 frames |
|---|---|---|
| RTX 4050 Laptop | 12.2 s | 26 min (measured) |
| Google Colab, free T4 | 43.75 s | about 88 min (estimated from two frames) |

The grey preview takes about 1 second per frame. That is why we always check movement there first.

## How it works

1. **Match the camera.** `match_camera.py` turns pixel positions measured in the reference picture into real 3D positions. Average error was under 1 pixel for all five solved objects.
2. **Build.** `scene_props.py` makes the objects at real-world sizes. `scene_meadow.py` grows the grass, one curve per blade, combed by a wind field.
3. **Animate.** `motion.py` uses springs for the jumping objects and one easing curve for the camera.
4. **Render plain.** `shoot.py` renders without glow or sparkle and also saves depth.
5. **Finish afterwards.** `post.py` and `post_anim.py` add glow, haze, dust and colour in seconds, so changing the look never needs a new render.

6. **Add sound.** `sound_mix.py` places soft, public-domain recordings on the exact frames where things move.

The full story is in [How it was made](docs/HOW_IT_WAS_MADE.md). The problems we hit, with fixes you can reuse, are in [Lessons](docs/LESSONS.md). The exact words typed are in [Prompts](docs/PROMPTS.md).

## Make it yours

| Change | Where |
|---|---|
| When the camera starts, when things jump, how close it ends | `START`, `KICK`, `D1` in `scripts/motion.py` |
| Camera feel | `CAM_CURVE` in `scripts/motion.py` |
| How each object jumps and floats | `ITEMS` in `scripts/motion.py` |
| Grass colour, height, density | `palette`, `flow`, `grass_data` in `scripts/scene_meadow.py` |
| Sun direction and strength | `SUN_AZ`, `SUN_EL`, `sd.energy` in `scripts/shoot.py` |
| Sounds, volume, timing | `jump` and `build` in `scripts/sound_mix.py` |
| Glow, haze, dust | `finish` in `scripts/post.py`, `MOTES` in `scripts/post_anim.py` |

Good first contributions: a macOS or AMD test, a screen that shows your own image or video, or a new object for the desk.

## Credits

- Made by [anubhavcore](https://github.com/anubhavcore) with Claude Opus 5.6 in Claude Code, and [Blender](https://www.blender.org/).
- The comparison layout follows [a post by @Shat_o0](https://x.com/Shat_o0/status/2137201918988489176).
- The scene recreates a reference picture whose maker we haven't identified, so the picture itself isn't included. If it's yours, please open an issue and we'll credit you.

- Sounds are public-domain (CC0) recordings from Freesound. Every author is listed in [assets/sfx/CREDITS.md](assets/sfx/CREDITS.md).

Code and media in this repo are under the [MIT License](LICENSE), except the recordings in `assets/sfx`, which are CC0.
