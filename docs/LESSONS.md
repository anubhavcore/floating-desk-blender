# Problems we hit, and the fixes

## Speed

**Two renders at once were about 10× slower.** On a 6 GB laptop GPU, one process took 1.9 s per preview frame. Two together took about 22 s each. Render one at a time.

**The denoiser was running on the CPU.** The GPU sat idle for about a quarter of every frame. `scene.cycles.denoising_use_gpu = True` took frames from 21 s to 17.5 s.

**Stepping through frames recalculated the wind.** We only needed the laptop's position, but every `frame_set` re-evaluated 936,000 blades. Turning the wind modifier off during that step cut setup from 36 s to 7 s, and saved minutes on Colab's 2 CPU cores.

**Cache what doesn't change.** Grass shape is saved to `assets/cache` and only rebuilt when the code that shapes it changes. Write to a temporary file and rename it, or a second process can read a half-written one.

## Blender 5.3

**Depth seems to be missing from the EXR.** Blender 5.3 writes each pass as a separate part. With the built-in `OpenEXR` module, loop over `file.parts` instead of reading only `file.channels()`.

**Relative output paths land in the drive root.** Pass absolute paths.

**Reflections bend on flat panels.** Smooth shading across bevels tilts the normals of big flat faces. Set `use_smooth = False` on those faces only.

**The sky sticks to the camera.** A background mapped to window coordinates is fine for a still but slides with a moving camera. Project it from a fixed direction instead (see the `--anim` part of `shoot.py`).

**A fill light flattened the grass.** Light linking lets it touch only the objects.

## Finishing

**Black squares around sparkles.** Values above 1 went into a power with a fractional exponent and became NaN. Clamp first.

**Sparkles on grass flicker in video.** Bright pixels change every frame. Place specks in 3D and project them through the camera.

**A dust speck looked like a dead pixel.** It sat in front of the dark screen for 20 frames. Check dark, flat areas.

**OpenCV may not read EXR.** Ours didn't, so Blender converts frames to NumPy files.

## Sound

**Measure before you mix.** One ceramic "cling" had 98% of its energy between 2.5 and 6 kHz, where ears are most sensitive. It never made the cut. The finished mix has under 1% there.

**A constant chord hides small sounds.** In the first mix the paper and cup touches were almost inaudible. Letting the chord start near silence and swell later fixed it.

**Birds hide in wind recordings.** Removing the bird track wasn't enough, because the grass recording had chirps too. Looking for narrow tones above the hiss found them.

## Google Colab

A free T4 can use its ray-tracing cores, but Colab's machine lacks the OptiX library. What worked for us (driver 580.82.07): download NVIDIA's `.run` installer for the *same* driver version, unpack it with `-x`, copy `libnvoptix.so.*`, `libnvidia-rtcore.so.*` and `libnvidia-gpucomp.so.*` into `/usr/lib/x86_64-linux-gnu`, copy `nvoptix.bin` into `/usr/share/nvidia`, link `libnvoptix.so.1` and run `ldconfig`. Blender then listed the T4 as an OptiX device.

It was still 3.6× slower than an RTX 4050 laptop.

## Working with an AI

- **Ask for a cheap preview, approve it, then render.** This is the one that saves the most time.
- **Measure instead of eyeballing.** Average colours per region against the reference showed the grass had a quarter of the contrast it needed.
- **Check the file you'll publish,** not only the frames that went into it.
