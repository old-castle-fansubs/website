"""Paint the site's cloud art in a hand-drawn gouache style.

Clouds are built from seeded clusters of round lobes whose outline is
wobbled by noise, shaded from a height field made of those lobes, then
painted the way a person would: a few flat tonal washes with ragged
borders, an uneven ink line that thins and breaks, darker pigment where
the paint pools at the edges, and grain.

Run from the repository root:

    uv run --with numpy --with pillow --with scipy tools/paint_clouds.py

It writes the WebP files under app/oc_website/static/img/stone/; the
same seeds always give the same pictures.
"""

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

OUT_DIR = Path(__file__).parent.parent / "app/oc_website/static/img/stone"

# Supersampling factor: everything is painted at this multiple of the
# output size and scaled down, which softens the ink like a real brush.
SS = 2

# Palette, from lit to shadowed, then the ink.
HIGHLIGHT = np.array([255, 250, 240])
LIGHT = np.array([246, 243, 252])
MID = np.array([222, 220, 247])
SHADOW = np.array([188, 186, 236])
DEEP = np.array([158, 158, 222])
INK = np.array([92, 90, 170])


@dataclass
class Lobe:
    x: float
    y: float
    r: float


def fbm(
    shape: tuple[int, int],
    rng: np.random.Generator,
    scale: float,
    octaves: int = 4,
    wrap: bool = False,
) -> np.ndarray:
    """Fractal value noise in [0, 1], with features about `scale` px big."""
    h, w = shape
    total = np.zeros(shape)
    amplitude, norm = 1.0, 0.0
    for octave in range(octaves):
        cell = max(scale / 2**octave, 2.0)
        gh, gw = max(int(h / cell) + 2, 2), max(int(w / cell) + 2, 2)
        grid = rng.random((gh, gw))
        mode = "grid-wrap" if wrap else "reflect"
        layer = ndimage.zoom(grid, (h / gh, w / gw), order=3, mode=mode)
        total += amplitude * layer[:h, :w]
        norm += amplitude
        amplitude *= 0.5
    total /= norm
    return (total - total.min()) / (np.ptp(total) + 1e-9)


def bank_lobes(w: int, h: int, rng: np.random.Generator, density: float = 1.0) -> list[Lobe]:
    """A bank of clouds: a row of lobes along the bottom, smaller ones
    heaped on top, highest in a few loose clusters."""
    lobes = []
    x = -0.02 * w
    while x < 1.02 * w:
        r = h * rng.uniform(0.09, 0.22)
        lobes.append(Lobe(x, h * rng.uniform(0.8, 0.9) - r * 0.2, r))
        x += r * rng.uniform(0.7, 1.3) / density
    peaks = rng.uniform(0.03, 0.97, size=max(3, int(w / h * 0.9)))
    for peak in peaks:
        height = rng.uniform(0.2, 1.0)
        size = rng.uniform(0.7, 1.25)
        for _ in range(rng.integers(3, 8)):
            px = (peak + rng.normal(0, 0.03)) * w
            spread = abs(rng.normal(0, 0.5))
            r = h * rng.uniform(0.1, 0.25) * size * (1 - 0.35 * spread)
            py = h * 0.8 - height * h * 0.5 * (1 - spread * 0.6)
            lobes.append(Lobe(px, py, r))
    return lobes


def island_lobes(w: int, h: int, rng: np.random.Generator) -> list[Lobe]:
    """A rounded cloud island, widest in the middle."""
    lobes = []
    for _ in range(26):
        t = rng.uniform(-1, 1)
        swell = 1 - t * t
        r = h * rng.uniform(0.16, 0.26) * (0.6 + 0.4 * swell)
        x = w / 2 + t * w * 0.4
        y = h * 0.62 - swell * h * rng.uniform(0.05, 0.3)
        lobes.append(Lobe(x, y, r))
    return lobes


def paint(
    w: int,
    h: int,
    lobes: list[Lobe],
    seed: int,
    flat_bottom: float | None,
) -> Image.Image:
    rng = np.random.default_rng(seed)
    W, H = w * SS, h * SS
    yy, xx = np.mgrid[0:H, 0:W].astype(float)

    # Lobes are painted back to front: higher puffs sit behind, lower ones
    # overlap them, so every visible puff owns a whole disc and its edge
    # over the puffs behind it is a curved seam.
    order = sorted(range(len(lobes)), key=lambda i: lobes[i].y + rng.normal(0, 0.06 * h))
    owner = np.full((H, W), -1)
    nx = np.zeros((H, W))
    ny = np.zeros((H, W))
    for i in order:
        lobe = lobes[i]
        cx, cy, r = lobe.x * SS, lobe.y * SS, lobe.r * SS
        dx, dy = (xx - cx) / r, (yy - cy) / r
        disc = dx * dx + dy * dy < 1
        owner[disc] = i
        nx[disc] = dx[disc]
        ny[disc] = dy[disc]
    inside = owner >= 0

    # A wobbly outline: push the edge in and out by noise, measured as a
    # signed distance from the plain union of lobes.
    sdf = ndimage.distance_transform_edt(inside) - ndimage.distance_transform_edt(~inside)
    wobble = (fbm((H, W), rng, 22 * SS) - 0.5) * 6 * SS
    wobble += (fbm((H, W), rng, 5 * SS, 2) - 0.5) * 2.2 * SS
    shape = sdf + wobble > 0
    if flat_bottom is not None:
        line = flat_bottom * H + (fbm((1, W), rng, 60 * SS, 3)[0] - 0.5) * 3 * SS
        shape &= yy < line[None, :]
    shape = ndimage.binary_opening(shape, iterations=SS)
    dist_in = ndimage.distance_transform_edt(shape)

    # Each puff is shaded as a ball lit from the upper left, darker on its
    # underside.
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    light = np.array([-0.5, -0.75, 0.45])
    light /= np.linalg.norm(light)
    lit = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0, 1)
    tone = 0.8 * lit - 0.3 * np.clip(ny, 0, 1) - 0.1
    tone += (fbm((H, W), rng, 14 * SS) - 0.5) * 0.16

    # Flat washes: the tone falls into bands whose borders are dithered by
    # noise, so each boundary is a ragged brush edge rather than a gradient.
    jitter = (fbm((H, W), rng, 4 * SS, 2) - 0.5) * 0.08
    t = tone + jitter
    colour = np.empty((H, W, 3))
    bands = [
        (-9, DEEP),
        (-0.05, SHADOW),
        (0.12, MID),
        (0.3, LIGHT),
        (0.5, HIGHLIGHT),
    ]
    for threshold, col in bands:
        colour[t >= threshold] = col

    # Pigment pools along the outline and the lobes' overlaps.
    # Seams are the front puffs' outlines where they cross the puffs
    # behind; a person draws only some of them, mostly along the tops.
    front = ndimage.maximum_filter(owner, size=2 * SS + 1)
    seam = (owner != front) & shape & (dist_in > 4 * SS)
    seam_keep = fbm((H, W), rng, 30 * SS) > 0.4
    seam = ndimage.binary_dilation(seam & seam_keep, iterations=max(1, SS // 2))
    # The puff behind a seam is in its neighbour's shadow.
    near_seam = ndimage.distance_transform_edt(~seam)
    shade = np.exp(-near_seam / (4 * SS))[..., None] * 0.25
    colour = colour * (1 - shade) + SHADOW * shade
    pool = np.exp(-dist_in / (3.5 * SS))[..., None]
    colour = colour * (1 - 0.18 * pool) + DEEP * 0.18 * pool
    colour[seam] = colour[seam] * 0.55 + INK * 0.45

    # The ink line: its width swells and thins along the contour, and it
    # breaks where the noise runs low, like a dry brush.
    pressure = fbm((H, W), rng, 40 * SS)
    width = (0.5 + 1.6 * pressure) * SS
    line = shape & (dist_in <= width)
    line &= fbm((H, W), rng, 55 * SS) > 0.12
    alpha_line = np.clip(width - dist_in + 0.5, 0, 1) * line
    colour = colour * (1 - alpha_line[..., None]) + INK * alpha_line[..., None]

    # Grain, then the alpha with a soft edge.
    grain = (rng.random((H, W)) - 0.5) * 10
    colour = np.clip(colour + grain[..., None], 0, 255)
    alpha = ndimage.gaussian_filter(shape.astype(float), 0.6 * SS)
    rgba = np.dstack([colour, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    return img.resize((w, h), Image.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    args = parser.parse_args()

    w, h = 1600, 200
    bank = paint(
        w,
        h,
        bank_lobes(w, h, np.random.default_rng(args.seed)),
        args.seed,
        0.93,
    )
    bank.save(args.out / "clouds.webp", quality=90, method=6)

    w, h = 640, 220
    island = paint(
        w,
        h,
        island_lobes(w, h, np.random.default_rng(args.seed + 1)),
        args.seed + 1,
        None,
    )
    island.save(args.out / "cloud-island.webp", quality=90, method=6)
    print("wrote", args.out / "clouds.webp", args.out / "cloud-island.webp")


if __name__ == "__main__":
    main()
