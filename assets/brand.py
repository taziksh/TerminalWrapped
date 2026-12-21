"""Render the video's background and end card with ImageMagick.

Usage: python3 assets/brand.py [style] [width] [height]
Writes assets/frame.png (background + empty macOS window), assets/mask.png
(rounded corners for the terminal capture) and assets/end.png.
"""
import importlib.util
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wrapped", HERE.parent / "wrapped.py")
assert spec and spec.loader
wrapped = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wrapped)

STYLES = {
    # base colour, then soft glows as (colour, x, y, radius) in fractions of the frame
    "glow":   ("#09090b", [("#1db954", 0.05, 0.00, 0.30), ("#7c3aed", 0.98, 1.00, 0.34)]),
    "black":  ("#000000", []),
    "violet": ("#0a0a12", [("#7c3aed", 0.50, 1.25, 0.45)]),
}
LOGO_COLORS = ["#1ed760", "#22d3ee", "#3b82f6", "#8b5cf6", "#ec4899"]
MONO = "/System/Library/Fonts/SFNSMono.ttf"


def magick(*args):
    subprocess.run(["magick", *map(str, args)], check=True)


def background(style, w, h, out):
    base, glows = STYLES[style]
    # Draw small and upscale: the blur is the point, so resolution is free.
    sw, sh = w // 8, h // 8
    draw = []
    for color, x, y, r in glows:
        cx, cy, rr = int(x * sw), int(y * sh), int(r * sw)
        draw += ["-fill", color, "-draw", f"circle {cx},{cy} {cx + rr},{cy}"]
    magick("-size", f"{sw}x{sh}", f"xc:{base}", *draw,
           "-blur", f"0x{sw // 9}", "-fill", base, "-colorize", "68%",
           "-resize", f"{w}x{h}!", f"PNG24:{out}")


def pixel_logo(text, pixel, out):
    """The app's own 5px bitmap font, one square per lit pixel, with a gradient."""
    columns = []
    for i, ch in enumerate(text.upper()):
        glyph = wrapped.GLYPHS[ch]
        for x in range(len(glyph[0])):
            columns.append([row[x] == "#" for row in glyph])
        if i < len(text) - 1:
            columns.append([False] * 5)
    w, h = len(columns) * pixel, 5 * pixel
    gap = max(1, pixel // 12)
    rects = []
    for x, col in enumerate(columns):
        for y, lit in enumerate(col):
            if lit:
                rects += ["-draw", f"rectangle {x * pixel},{y * pixel} {(x + 1) * pixel - gap},{(y + 1) * pixel - gap}"]
    mask = out.with_suffix(".mask.png")
    magick("-size", f"{w}x{h}", "xc:black", "-fill", "white", *rects, mask)
    # Horizontal multi-stop gradient: build it from segments.
    seg = w // (len(LOGO_COLORS) - 1) + 1
    parts = [f"gradient:{a}-{b}" for a, b in zip(LOGO_COLORS, LOGO_COLORS[1:])]
    grad = out.with_suffix(".grad.png")
    magick("-size", f"{h}x{seg}", *parts, "-append", "-rotate", "-90", "-resize", f"{w}x{h}!", grad)
    magick(grad, mask, "-alpha", "off", "-compose", "CopyOpacity", "-composite", out)
    mask.unlink()
    grad.unlink()


def end_card(style, w, h, bg, out):
    s = h / 2160
    logo = HERE / "logo.tmp.png"
    pixel_logo("TERMINAL WRAPPED", int(44 * s), logo)
    url = "github.com/taziksh/TerminalWrapped"
    box_w, box_h = int(1080 * s), int(124 * s)
    x0, y0 = (w - box_w) // 2, h // 2 + int(250 * s)
    magick(bg,
           logo, "-gravity", "center", "-geometry", f"+0-{int(130 * s)}", "-composite",
           "-font", MONO, "-fill", "#71717a", "-pointsize", int(50 * s),
           "-annotate", f"+0+{int(130 * s)}", "# your shell history, wrapped",
           "-gravity", "northwest", "-strokewidth", max(1, int(2 * s)), "-stroke", "#3f3f46", "-fill", "#18181bd9",
           "-draw", f"roundrectangle {x0},{y0} {x0 + box_w},{y0 + box_h} {int(20 * s)},{int(20 * s)}",
           "-stroke", "none", "-gravity", "center",
           "-fill", "#e4e4e7", "-pointsize", int(50 * s), "-annotate", f"+0+{int(312 * s)}", url,
           f"PNG24:{out}")
    logo.unlink()


# Terminal capture size (must match demo.tape) and the window built around it.
TERM_W, TERM_H, BAR_H, RADIUS = 2560, 1640, 88, 28
TERM_BG = "#1e1e2e"  # Catppuccin Mocha base, the vhs theme


def window(bg, w, h, frame_out, mask_out):
    win_w, win_h = TERM_W, TERM_H + BAR_H
    x, y = (w - win_w) // 2, (h - win_h) // 2
    shadow = HERE / "shadow.tmp.png"
    magick("-size", f"{w}x{h}", "xc:none", "-fill", "#000000b3",
           "-draw", f"roundrectangle {x},{y + 40} {x + win_w},{y + win_h + 40} {RADIUS},{RADIUS}",
           "-blur", "0x60", shadow)
    lights = []
    for i, color in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        cx, cy = x + 52 + i * 44, y + BAR_H // 2
        lights += ["-fill", color, "-draw", f"circle {cx},{cy} {cx + 13},{cy}"]
    magick(bg, shadow, "-composite",
           "-fill", TERM_BG, "-draw", f"roundrectangle {x},{y} {x + win_w},{y + win_h} {RADIUS},{RADIUS}",
           "-stroke", "#ffffff1a", "-strokewidth", "2", "-fill", "none",
           "-draw", f"roundrectangle {x},{y} {x + win_w},{y + win_h} {RADIUS},{RADIUS}", "-stroke", "none",
           *lights,
           "-font", MONO, "-fill", "#7f849c", "-pointsize", "34", "-gravity", "north",
           "-annotate", f"+0+{y + BAR_H // 2 - 22}", "~/TerminalWrapped — python3",
           f"PNG24:{frame_out}")
    shadow.unlink()
    # Content mask: square top (it sits under the bar), rounded bottom corners.
    magick("-size", f"{TERM_W}x{TERM_H}", "xc:black", "-fill", "white",
           "-draw", f"roundrectangle 0,-{RADIUS} {TERM_W - 1},{TERM_H - 1} {RADIUS},{RADIUS}", mask_out)
    return x, y + BAR_H


if __name__ == "__main__":
    style = sys.argv[1] if len(sys.argv) > 1 else "glow"
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 3840
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 2160
    bg = HERE / "bg.tmp.png"
    background(style, w, h, bg)
    end_card(style, w, h, bg, HERE / "end.png")
    x, y = window(bg, w, h, HERE / "frame.png", HERE / "mask.png")
    bg.unlink()
    print(f"{x} {y}")
