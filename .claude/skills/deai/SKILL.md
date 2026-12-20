---
name: deai
description: Make a generated raster picture pass as a scan of a printed one while keeping it sharp for the web, with ~/dotfiles/bin/img/deai. Use for pictures that can't be redrawn as flat cels (painted scenes, composites like the kotatsu news picture), or after cel-redraw when the detector still flags a trace.
---

# deai

`~/dotfiles/bin/img/deai in.png [-o out.webp | -d dir/]` runs:
deblotch (mean-shift cleanup of generator mottling) -> bin/img/vhs at 2x
with the tape turned off (print-and-scan, dye grain, JPEG generations) ->
back to size, unsharp -> grain + JPEG rounds at the final size -> lossy
WebP. Alpha is kept aside and put back.

- Feed the picture at the size it will be shown at.
- `--no-deblotch` for input that's already clean (a cel trace).
- `--scan 1.8 --film 10` is the stronger setting that got the handovers
  past isthisai.com; the defaults (1.2 / 7) passed the kotatsu at 97%.
- `--grain` scales the final grain rounds; `--background` is the colour the
  JPEG rounds run on (paper #f3eee6; use the sky #c1d9f0 for the header).

What hurts the score: denoising after (flags "AI-edited" at 95%),
lossless WebP, palette quantizing (blotches). Prefer cel-redraw first for
flat illustrations; it looks better and often needs no deai at all.

Check results on isthisai.com as the cel-redraw skill describes.
