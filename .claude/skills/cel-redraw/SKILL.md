---
name: cel-redraw
description: Redraw the site's generated illustrations (Lily, the header) as clean flat cels - APISR on the desktop's GPU, then a layered vector trace - and check each against an AI detector. Use when adding or replacing an image in app/oc_website/static/img, or when the user asks to clean up, redraw, trace or "de-AI" a picture.
---

# Cel redraw

Image generators leave mush in what should be flat cel colour: faint
gradients, mottling, soft or doubled lines. This pipeline redraws a picture
as real flat cels, and the result also reads as not generated.

The deal with the user: the art is never claimed to be hand-drawn.

## Tools (all in ~/dotfiles/bin/img)

- `apisr in.png out.png` - APISR (anime super-resolution, 4x GRL GAN) on
  the desktop's GPU over ssh. Sharpens lines, flattens fills, keeps alpha.
  Tiled (512 px), so about 2.4 GB of GPU at any size; 35-75 s per picture.
  Install: `C:/Users/laura/agents-temp/apisr` on the desktop (venv + weights
  in APISR-main/pretrained). agents-temp is swept after 7 days; if it's
  gone, set it up again from github.com/Kiteretsu77/APISR (release v0.1.0
  weights, uv venv with CUDA torch) - ask the user before downloading.
  It shifts colours a little (warmer skin, harder contrast).
- `celtrace in.png -o out.svg [-k 48] [--png WxH]` - k-means palette,
  every colour traced with potrace, layers light to dark, each covering
  itself and every darker one (no gaps). Light enough to run locally.
- `deai` - see the deai skill. Needed after the trace for some pictures.

## Recipe

Sources: the full-size transparent cut-outs (rembg + flood fill), e.g.
1088x1152 for a handover sprite. Never trace the small site size.

1. `apisr cutout.png a.png` (4x).
2. Scale to twice the final size: sprites fitted to their content
   (`magick a.png -trim +repage -resize 2Wx2H t.png`), full canvases exact
   (`-resize 'WxH!'`).
3. `celtrace t.png -o x.svg`, then render at the final size:
   `magick -background none x.svg -resize WxH -quality 92 -define webp:alpha-quality=100 x.webp`.
   Handovers use `--png 544x576` (shown at 272x288, so 2x for retina).
   A figure shown much smaller than its source gets hairline outlines:
   add `--line-weight N` (px at the trace size, each side). The shows
   peek (Lily with the four tapes, 690 px wide) needed 2.
4. Check every result on isthisai.com (below). If it says AI-Generated,
   run `deai x.png --no-deblotch --scan 1.8 --film 10` on the final-size
   render and check again.

From the 2026-12-20 round: full scenes (gate, 404, shows peek, header)
pass on the trace alone at 94-97% "Likely Real"; busts and close-ups (about
letter, the handovers but toss) were flagged at 63-95% and passed at
95-97% after deai.

## Detector check (Claude in Chrome)

Upload through the page's hidden file input (find "file-input", then
file_upload; only files in the scratchpad or the repo can be uploaded).
After the first scan, the scan page has its own file input (stays the same
ref) for the next uploads. Read the verdict with find "visible analysis
verdict and confidence percentage" - zoom screenshots of the result card
come back blank. Close the tab after.

## Optional: vector refinement

A pure-PyTorch differentiable rasterizer (DiffVG idea) refined a trace's
curves and colours to a third of the colour error, ~17 min per picture on
the desktop. Code from that experiment was in the scratchpad (nn/vecopt);
not kept as a tool. Worth it only for a hero image.

Don't swap files on the site before the user has seen them: show results on
~/mnt/nebula first.
