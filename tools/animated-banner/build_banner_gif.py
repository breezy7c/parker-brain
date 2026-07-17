#!/usr/bin/env python3
"""
build_banner_gif.py — animated 300x250 (IAB Medium Rectangle) banner GIF builder.

What it does
------------
1. Loads a 300x250 base image (any image is cover-fit to 300x250). If none is
   given, it generates a tasteful gradient background so the pipeline runs
   end-to-end and produces a real deliverable.
2. Layers on animations:
   - headline + subhead fade in
   - a CTA button fades in and slides up into place
   - an arrow "nudges" left-right beside the CTA to draw the eye
3. Exports an optimized, looping GIF and guarantees it stays under a size
   budget (default 150 KB) by automatically stepping down colors and frame
   count until it fits.

Usage
-----
  python3 build_banner_gif.py                       # sample banner -> banner.gif
  python3 build_banner_gif.py --input photo.jpg     # use your own base image
  python3 build_banner_gif.py --headline "Summer Sale" \
      --subhead "Up to 40% off" --cta "Shop Now" --output out.gif

The script has no dependencies beyond Pillow.
"""

import argparse
import io
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 300, 250  # IAB Medium Rectangle
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def lerp(a, b, t):
    return a + (b - a) * t


def fit_font(text, font_path, max_size, max_width, min_size=11):
    """Largest font <= max_size whose text fits within max_width."""
    size = max_size
    while size > min_size:
        font = load_font(font_path, size)
        tb = font.getbbox(text)
        if tb[2] - tb[0] <= max_width:
            return font
        size -= 1
    return load_font(font_path, min_size)


def ease_out(t):
    """Cubic ease-out for motion that settles softly."""
    return 1 - (1 - t) ** 3


def make_background(base_path):
    """Return a 300x250 RGB background, cover-fit from base_path or generated."""
    if base_path and os.path.exists(base_path):
        img = Image.open(base_path).convert("RGB")
        # cover-fit to 300x250 (crop the overflow, no distortion)
        scale = max(W / img.width, H / img.height)
        new = img.resize((round(img.width * scale), round(img.height * scale)))
        left = (new.width - W) // 2
        top = (new.height - H) // 2
        bg = new.crop((left, top, left + W, top + H))
        # darken slightly so overlaid text stays readable
        overlay = Image.new("RGB", (W, H), (10, 14, 28))
        return Image.blend(bg, overlay, 0.35)
    # generated diagonal gradient (deep indigo -> teal)
    top_c = (26, 32, 72)
    bot_c = (14, 92, 96)
    bg = Image.new("RGB", (W, H))
    px = bg.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(lerp(top_c[0], bot_c[0], t))
        g = int(lerp(top_c[1], bot_c[1], t))
        b = int(lerp(top_c[2], bot_c[2], t))
        for x in range(W):
            px[x, y] = (r, g, b)
    return bg


def rounded_rect(draw, box, radius, fill):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def paste_with_alpha(base_rgb, overlay_rgba):
    """Composite an RGBA overlay onto an RGB base, return RGB."""
    comp = base_rgb.convert("RGBA")
    comp.alpha_composite(overlay_rgba)
    return comp.convert("RGB")


def draw_arrow(draw, cx, cy, size, color):
    """A right-pointing chevron arrow centered at (cx, cy)."""
    draw.line([(cx - size, cy - size), (cx, cy), (cx - size, cy + size)],
              fill=color, width=3, joint="curve")
    draw.line([(cx, cy), (cx + size, cy)], fill=color, width=3)


# ---------------------------------------------------------------------------
# frame rendering
# ---------------------------------------------------------------------------
def build_frames(bg, headline, subhead, cta, n_frames):
    """Render the animation as a list of RGB frames."""
    margin = 24
    f_head = fit_font(headline, FONT_BOLD, 30, W - 2 * margin)
    f_sub = fit_font(subhead, FONT_REG, 16, W - 2 * margin)
    f_cta = load_font(FONT_BOLD, 18)

    # timeline (as fractions of the loop), each element fades in over a window
    frames = []
    cta_box_w, cta_box_h = 150, 44
    cta_x = (W - cta_box_w) // 2
    cta_y_rest = 180

    for i in range(n_frames):
        t = i / (n_frames - 1)  # 0..1 over the whole loop

        frame = bg.copy()
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)

        # --- headline: fade in over t 0.00 -> 0.25 ---
        h_a = int(255 * min(1.0, max(0.0, (t - 0.00) / 0.25)))
        if h_a > 0:
            d.text((24, 34), headline, font=f_head, fill=(255, 255, 255, h_a))

        # --- subhead: fade in over t 0.12 -> 0.38 ---
        s_a = int(255 * min(1.0, max(0.0, (t - 0.12) / 0.26)))
        if s_a > 0:
            d.text((24, 78), subhead, font=f_sub, fill=(214, 226, 240, s_a))

        # --- CTA button: fade + slide up over t 0.30 -> 0.55 ---
        c_p = min(1.0, max(0.0, (t - 0.30) / 0.25))
        c_a = int(255 * c_p)
        if c_a > 0:
            y_off = int(lerp(24, 0, ease_out(c_p)))  # slides up 24px into place
            by = cta_y_rest + y_off
            rounded_rect(
                d,
                [cta_x, by, cta_x + cta_box_w, by + cta_box_h],
                radius=22,
                fill=(255, 138, 0, c_a),
            )
            # CTA label, centered
            tb = d.textbbox((0, 0), cta, font=f_cta)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            d.text(
                (cta_x + (cta_box_w - tw) / 2 - 8, by + (cta_box_h - th) / 2 - tb[1]),
                cta,
                font=f_cta,
                fill=(20, 20, 20, c_a),
            )

            # --- arrow nudge: only once the button is fully in (t > 0.55) ---
            if t > 0.55:
                # oscillate horizontally with a smooth period
                import math

                nudge = math.sin((t - 0.55) / 0.45 * math.pi * 4) * 4
                ax = cta_x + cta_box_w - 26 + nudge
                ay = by + cta_box_h / 2
                draw_arrow(d, ax, ay, 5, (20, 20, 20, c_a))

        frames.append(paste_with_alpha(frame, layer))

    return frames


# ---------------------------------------------------------------------------
# GIF export with size budget
# ---------------------------------------------------------------------------
def encode_gif(frames, colors, duration, loop):
    """Quantize frames to a shared palette and return GIF bytes."""
    # a shared adaptive palette from the last frame (has all elements) keeps
    # cross-frame optimization tight and avoids palette flicker
    pal_src = frames[-1].quantize(colors=colors, method=Image.FASTOCTREE)
    quant = [f.quantize(colors=colors, palette=pal_src, dither=Image.FLOYDSTEINBERG)
             for f in frames]
    buf = io.BytesIO()
    quant[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=quant[1:],
        duration=duration,
        loop=loop,
        optimize=True,
        disposal=1,
    )
    return buf.getvalue()


def export_under_budget(frames, out_path, budget_kb, duration, loop):
    """Try progressively cheaper encodings until under budget_kb."""
    budget = budget_kb * 1024
    # (colors, frame_stride) ladder — cheaper as we go down
    ladder = [
        (256, 1), (192, 1), (128, 1), (128, 2),
        (96, 2), (64, 2), (64, 3), (48, 3), (32, 3),
    ]
    best = None
    for colors, stride in ladder:
        sub = frames[::stride]
        data = encode_gif(sub, colors, duration * stride, loop)
        best = (data, colors, len(sub))
        if len(data) <= budget:
            with open(out_path, "wb") as fh:
                fh.write(data)
            return len(data), colors, len(sub), True
    # nothing fit — write the smallest we produced and report it
    data, colors, nf = best
    with open(out_path, "wb") as fh:
        fh.write(data)
    return len(data), colors, nf, False


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Build an animated 300x250 banner GIF.")
    ap.add_argument("--input", help="base image (cover-fit to 300x250)")
    ap.add_argument("--output", default="banner.gif")
    ap.add_argument("--headline", default="Summer Refresh")
    ap.add_argument("--subhead", default="New arrivals, up to 40% off")
    ap.add_argument("--cta", default="Shop Now")
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--duration", type=int, default=70, help="ms per frame")
    ap.add_argument("--budget-kb", type=int, default=150)
    ap.add_argument("--loop", type=int, default=0, help="0 = infinite")
    args = ap.parse_args()

    bg = make_background(args.input)
    frames = build_frames(bg, args.headline, args.subhead, args.cta, args.frames)
    size, colors, nf, ok = export_under_budget(
        frames, args.output, args.budget_kb, args.duration, args.loop
    )

    status = "under budget" if ok else "OVER budget (smallest achievable)"
    print(f"Wrote {args.output}: {size/1024:.1f} KB, {colors} colors, "
          f"{nf} frames, {W}x{H} [{status}]")


if __name__ == "__main__":
    main()
