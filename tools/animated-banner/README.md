# Animated 300×250 banner GIF builder

A small, dependency-light tool that turns a 300×250 image into an animated
display banner (IAB Medium Rectangle) and exports it as a looping GIF that
stays under a size budget.

## What it animates

- **Headline + subhead** fade in.
- **CTA button** fades in and slides up into its resting spot.
- **Arrow nudge** — a chevron beside the CTA oscillates left–right to pull the
  eye toward the click, once the button has settled.

Copy auto-sizes so the headline and subhead always fit the 300px width.

## Usage

```bash
# sample banner (generated gradient background) -> banner.gif
python3 build_banner_gif.py

# use your own base image (cover-fit to 300x250, no distortion)
python3 build_banner_gif.py --input photo.jpg \
    --headline "Summer Sale" --subhead "Up to 40% off" \
    --cta "Shop Now" --output out.gif
```

### Options

| Flag | Default | Meaning |
|------|---------|---------|
| `--input` | *(none)* | Base image, cover-fit to 300×250. Omit to generate a gradient. |
| `--output` | `banner.gif` | Output path. |
| `--headline` | `Summer Refresh` | Top line (bold, auto-sized). |
| `--subhead` | `New arrivals, up to 40% off` | Second line. |
| `--cta` | `Shop Now` | Button label. |
| `--frames` | `24` | Frames in the loop. |
| `--duration` | `70` | Milliseconds per frame. |
| `--budget-kb` | `150` | Hard size ceiling. |
| `--loop` | `0` | GIF loop count (`0` = infinite). |

## Staying under the size budget

Export walks a quality ladder — dropping the palette from 256 colors and then
thinning frames — until the GIF fits `--budget-kb`. The default sample lands
around **68 KB** at 256 colors and 24 frames, well under the 150 KB ceiling.
If a budget genuinely can't be met, the tool writes the smallest version it
can and says so plainly rather than pretending it fit.

## Requirements

Python 3 and Pillow (`pip install Pillow`). Nothing else. TrueType fonts are
loaded from the DejaVu family, with a graceful fallback to Pillow's bundled
font if they're missing.
