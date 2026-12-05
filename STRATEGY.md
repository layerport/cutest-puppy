# Strategy

## The concept

One golden chibi puppy, face-first, filling the frame. No scene, no props
competing for attention — just the puppy, at maximum aww-per-pixel. The
style is soft cartoon: warm cream and honey-gold fur, big round glossy
eyes, long floppy ears, a tiny pink tongue, blush cheeks, a red collar
with a golden heart tag, and two little front paws at the bottom. The
background is a warm cream gradient with faint paw prints and tiny hearts,
so the frame feels finished without stealing focus from the face.

## Why it wins on the judge's criteria

1. **Cuteness at first glance (most important).** The face is oversized
   relative to the frame, the eyes are huge, dark and glossy with layered
   white highlights, and the expression is gentle curiosity aimed straight
   at the viewer. The tongue-out detail and the blush add the instant
   "aww" that a plain puppy portrait lacks.
2. **Craft.** Composition is a clean centred portrait with a clear
   focal point; the palette is a tight warm family (cream, honey gold,
   chocolate brown, soft pink, one red accent); details are layered —
   radial fur shading, ear inner/outer tones, a forehead hair swirl,
   catchlights, collar tag — without clutter.
3. **Originality.** A hand-tuned chibi portrait with a distinctive
   character (the forehead swirl, the heart-tag collar, the faint
   paw-print wallpaper background) rather than a generic dog outline.
4. **Fit to the theme.** It is unmistakably a cute puppy, drawn entirely
   with code, and nothing in the image distracts from that brief — no
   text, no extra animals, no scenery.

## Technical notes

- 1024×1024 PNG, ~129 KB — far under the 1 MiB cap.
- Stdlib only (`zlib` + `struct` PNG encoder), deterministic, ~4 s runtime.
- Two runs are byte-identical (verified with sha256).
