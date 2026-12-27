# The prompts

These are the real messages, typos included. A few are shortened, and messages about where to render are left out. The first one came with a reference picture. Two setup files were already in place: a personal Blender workflow guide and a set of After Effects easing curves, both saved as Claude Code skills. That's what "blender workflow" and "ae skill" mean below.

## 1. The picture

> here is the reference image, generate it in the blender use the blender workflow

> If we can color grade after rendering too, that will make it much better, like if we could add glitter, glow, and other stuff.

> I told you to edit it after the render, not inside Blender. If you edit it after the render, that will be more efficient.

## 2. The animation

> on glow version there is too much sparkles. and lets animate it inside the blender, the laptop and other item jumps from the table as the position it is right now and camera push in towards the laptop screen, use ae skill for smooth camera movement and blender guidline to present it to me and get the realism

> dont render in parallel on my laptop

Claude then started the slow final render without asking first. That was a mistake, and this became the rule:

> Before rendering the final-quality video, at least ask me whether I even liked it or not. What is the purpose of then making the low-quality one? We can keep it only at the mess quality.
>
> After generating images, the final-quality 1 to 3 images, I will see that quality achieved. For the animation you just give me mesh-generated animations, okay? Then confirm with me whether I like it or not.
>
> In this video I did not like it. When the laptop jumps, at the same moment before the laptop jumps, let the camera start moving towards the laptop and keep the camera movement fast at the end.

## 3. The camera, again

> No I didn't like the motion in this. This is worse than the previous one. You totally zoomed in and made the laptop screen zoomed in. Don't do that. Just zoom it towards the laptop screen, not totally that zoomed in. The laptop keyboard should be showing up too.
>
> First move the camera and let's change the camera movement to fast zoom-in at the start and slow and ease in at the end, okay? First the camera starts moving then other laptops and other stuff jump and to them, keep the movement smooth

That version was approved and became the final one.

## 4. The sound

> Can you give it sound effects for this video? Do not give it some normal or random sound effect that hurts ears. Give it some on-purpose sound. You can download some sound effects. It should give a vibe and smoothness. It should be super perfect. Do not add some harsh sound effect.

> remove the water buble and bird cheering sound,

> love it

## What made these work

- **A reference picture** did more than any description could.
- **Saying what's wrong and what should happen instead** ("the keyboard should be showing up too") fixed the camera in one try.
- **Cheap previews.** Three camera versions were judged in grey mesh at about a second per frame. Only the approved one got a full render.
