# Visual ideas: GPU shaders (moderngl), interference patterns and 3D

Saved 2026-12-01 from a design discussion. These are ideas, not commitments.

**Built so far:** **Ripples** (feature 052, `specs/052-ripples-image-type/`). It is the first type drawn on the GPU (`backend/app/services/ripple_gpu.py`), and the moderngl setup there (headless context, framebuffer, readback, a numpy reference for the tests) is ready for the next shader types. **Membrane** (feature 053, `specs/053-membrane-image-type/`) reuses it: dispersing trains of crests on a drumhead whose edges reflect them.

## Existing types that would gain the most

**Contour: the best fit for 3D.**
- It's already a height field (notes by time and intensity).
- As a lit 3D surface (a terrain or a moving wave sheet with a slow camera), it would look very different and cost almost nothing on the GPU.
- The data needs no change, only the drawing.

**Chromatic Wireframe: a shaded version.**
- It's already a 3D mesh, drawn as lines with hidden lines removed.
- A shader could add solid lit faces with the wireframe on top, fog by depth, glow on the edges, and a camera that moves with the beat. This is the "more detail and texture" wanted for it.

**Spirograph and Polychord: glow on the GPU, then 3D.**
- *Glow on the GPU:* the glow and trails of feature 051 would become nearly free. On the CPU they take 1.2× (Spirograph) and 2.1× (Polychord) as long, and more threads don't help because of Python's interpreter lock.
- *A 3D version:* the bigger change is drawing the curves as tubes in 3D (a harmonograph), rotating slowly, with depth and lighting. Spirograph's formula extends to 3D with a third oscillator, for example one set by the octave, which today it ignores.

**Energy graphs: modest gains.** It's already 3D piano keys. Lighting and reflections would help it, but it isn't where the big wins are.

**The flat diagrams** (Decay, Polar Chords, Chromatic Decay, Rhythm Circles) gain little from a shader beyond glow. Rhythm Circles is the exception, as a source for ripples.

## New types that only make sense with shaders

1. **Ripples (interference), the first pick.** Each loud note is a point source sending out circular waves at a wavelength set by its pitch. Where the waves cross, they make interference patterns. This maps onto data we already have:
   - **Where the sources sit:** around the circle of fifths (as in Chromatic Decay), so chords make symmetric patterns and dissonances make busy ones.
   - **When they fire:** onsets (`note_onsets.py`) start new rings.
   - **How strong they are:** loudness sets the amplitude.

   One fragment shader sums the waves for each pixel. That's cheap on the GPU and slow on the CPU.
2. **Cymatics (Chladni figures).** Standing-wave figures on a plate, with the mode numbers set by the pitches being played. Consonant chords give clean symmetric figures. Also a single shader, and very tied to the music.
3. **Smoke or fluid.** A 2D fluid simulation with color added where the notes are and swirls on the beats. It looks great, but it has state that carries from frame to frame (the same in-order issue as trails), and it takes more tuning.
4. **Reaction-diffusion.** Organic patterns that grow, with the feed rates driven by the music. Also stateful, and slow to change, so better for ambient pieces than rhythmic ones.
5. **Kaleidoscope as an effect, not a type.** A post-processing step that mirrors any type's frames. It's cheap and reuses everything.

## Practical points about moderngl here

- **Rendering:** it renders offscreen (a headless context into a framebuffer, then read back to PNG), so it fits the pipeline of writing frames to disk. That makes it a new renderer beside matplotlib, not a rewrite.
- **Testing:** pixels can differ slightly between GPUs and drivers, so shader types can't use the project's byte-for-byte checks. Their tests compare within a tolerance and check structure (symmetry, where the energy is) instead of exact bytes.
- **Fallback:** a machine without a usable GPU needs either a software fallback or a clear error message.

## Suggested order

1. **Ripples** as a new type. It's the most distinctive, it's the simplest shader, it uses the onset and pitch data well, and it sets up the moderngl pipeline (context, offscreen rendering, readback, tests).
2. **Lit 3D Contour**, which reuses the same setup for the 3D side.
3. **GPU glow and trails**, which come almost free once that exists.
4. Then Chladni figures, the shaded Chromatic Wireframe, the 3D harmonograph, the kaleidoscope effect, and fluid or reaction-diffusion.
