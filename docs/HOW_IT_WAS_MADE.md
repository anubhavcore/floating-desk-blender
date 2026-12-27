# How it was made

## 1. Find the camera

Instead of guessing, we measured pixel positions of corners in the reference picture (laptop, clock, two books, desk) and solved for where each object must be in 3D. `scripts/match_camera.py` does this with a small solver in plain NumPy (`lm.py`).

| Object | Average error |
|---|---|
| Laptop | 0.55 px |
| Clock | 0.99 px |
| Book | 0.26 px |
| Booklet | 0.80 px |
| Desk | 0.00 px (four points, so it can fit exactly) |

The camera is a 50 mm lens tilted 15.5° down. Shadows on the desk in the picture showed the sun was straight to the right, about 34° up.

## 2. Build the objects

Everything is made in code at real sizes: a 14-inch laptop with separate keys and letters, a flip clock, a cactus with spines, a monstera with cut leaves, bubbles as thin glass shells.

## 3. Grow the grass

About 936,000 blades, each its own curve. A noise field sets wind direction, lean and length, and neighbouring blades clump into tufts. What made it look like grass instead of fur:

- dark roots and bright tips
- big differences between neighbouring blades
- slow light and dark bands across the hill
- shorter blades than you'd expect

Blades that would poke through the desk or cross the clock are removed.

## 4. Light it

One warm sun and a soft blue sky. The fronts of the objects get an extra soft light that only touches them (Blender's light linking), so the grass keeps its contrast.

## 5. Animate

- The desk dips and kicks. That gives the objects a reason to jump.
- Each object is a spring that overshoots a little and settles, with its own delay, weight and wobble.
- Height, sideways movement and rotation run 1–2 frames apart, so nothing moves in a straight line.
- Leaves whip and pens hop inside their holder.
- A Geometry Nodes breeze moves the grass.

**The camera** took three tries:

| Version | What it did | Verdict |
|---|---|---|
| [v1](../media/camera_v1.mp4) | Waited for the jump, then a smooth push | Should start before the jump |
| [v2](../media/camera_v2.mp4) | Started early, sped up, dived into the screen | Worse: far too close, no keyboard |
| [v3](../media/camera_v3.mp4) | Starts first and fast, then a long slow settle on the whole laptop | Approved |

Two details make v3 smooth. Distance changes by a constant *ratio* rather than a constant amount, so the laptop doesn't lunge at you near the end. And the camera aims at a smoothed copy of the laptop's path, so the jump never jerks the frame.

`python make.py check` tests all this without rendering: it looks for objects passing through each other and prints how fast the laptop grows on screen. It caught three collisions we hadn't noticed.

## 6. Render, then finish

Frames are saved as raw light values plus depth. Then, in seconds per frame and without Blender:

1. glow around bright areas
2. warm haze that gets thicker with distance
3. a few dust specks placed in 3D, so they pass behind objects and blur with distance
4. a soft highlight curve, then colour grading
5. slight lens bend, soft corners, a little grain

## 7. The comparison video

The top half replays the shot while sweeps reveal wireframe, clay, plain colours and the final. All layers use the same camera, so they line up exactly. The bottom half is the grey mesh preview of the same shot, in sync. It's the preview, not the result of a worse prompt.

## 8. Sound

The rule was "nothing that hurts ears, and nothing without a reason". Each sound sits on the frame where something happens, taken from the same timing the animation uses.

| Moment | Sound |
|---|---|
| Whole video | Wind in dry grass and one warm chord |
| Camera starts | A soft breath of air |
| Desk kicks | One low, rounded wooden thump |
| Objects jump | Paper, pencils, a pot, leaves, a cup, each on its own frame |
| Wireframe stage | Everything goes muffled, as if inside the computer |
| Clay, plain colours | The sound opens a little at each stage |
| Final sweeps in | Full sound returns and the chord comes back to its home note |

Claude can't hear, so the recordings were chosen by measurement: how much energy sits in the harsh 2.5–6 kHz range, how sudden the start is, how far each touch rises above the background. A person made the final call. The first version had birds and bubbles; both were cut after listening.
