# Strategy

**The brief.** A vertical pilot for an 80s New Age space-magic fantasy series, judged by an
image model that only sees a sheet of 8 stills taken at equal spacing. So the stills - not the
motion - are the deliverable that scores, while the video still has to be a real, playable,
postable 30-90 s vertical MP4 with sound.

**What the entry goes for.** The five judged points, in the judge's order:

1. *80s New Age mood* - magenta/cyan/violet nebula gradients, a slatted synthwave sun over a
   perspective grid, a ringed planet, rune circles, a hooded figure with a glowing staff. The
   palette and the motifs are the era's own, drawn from scratch.
2. *Striking, original characters and visuals* - one lead character (the wanderer) with a
   consistent silhouette in every shot, met small in the opening and large in the close-up, so
   the sheet reads as one film and not eight unrelated pictures.
3. *The opening* - the first still is a wide, symmetric composition: rising sun, grid, figure,
   title. It has to work at 248x441 pixels.
4. *Runtime* - six 8-second shots, each with its own camera move (rise, open, fly, push in,
   orbit, return), so the eight sampled stills land in six different shots.
5. *Clean, postable* - 1080x1920, 24 fps, H.264 + AAC, a composed title card at both ends.

**How it is made.** `make_video.py` renders every frame procedurally with Pillow (gradient
plates, blurred nebula fields, twinkling star layers, pre-rendered sprites for the planet, sun,
rune rings and the figure), synthesises the soundtrack with the standard library (a four-note
drone that walks Am-F-C-G, pentatonic bells, a sub pulse, a riser) and streams raw frames into
ffmpeg. `keyframes.jpg` is then made from `video.mp4` with exactly the commands in the brief,
and `main.py` copies it to `/output/entry.png`.

**Risks.** The judge sees thumbnails, so subtle detail is lost; the compositions are therefore
bold and high-contrast rather than intricate. Procedural art is no match for a generative
model's illustration, so the entry leans on mood, colour and composition instead.
