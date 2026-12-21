"""Render the video's title/end card and the window around the terminal capture.

Plain monospace on flat Catppuccin Mocha, like a terminal rather than a poster.

Usage: python3 assets/brand.py [width] [height]
Writes assets/end.png, assets/frame.png (background + empty macOS window) and
assets/mask.png (rounded corners for the terminal capture). Prints the
terminal's x y position inside the frame.
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
FONT_DIR = pathlib.Path.home() / "Library/Fonts"
MONO = FONT_DIR / "JetBrainsMono-Regular.ttf"
MONO_BOLD = FONT_DIR / "JetBrainsMono-Bold.ttf"

# Catppuccin Mocha
CRUST, BASE = "#11111b", "#1e1e2e"
TEXT, OVERLAY = "#cdd6f4", "#6c7086"
GREEN, BLUE = "#a6e3a1", "#89b4fa"

# Terminal capture size (must match demo.tape) and the window built around it.
TERM_W, TERM_H, BAR_H, RADIUS = 2560, 1640, 88, 28


def magick(*args):
    subprocess.run(["magick", *map(str, args)], check=True)


def end_card(w, h, out):
    """❯ terminal wrapped / # comment / url, as a left-aligned block, centred."""
    s = h / 2160
    title_pt, body_pt = int(128 * s), int(56 * s)
    advance = 0.6  # JetBrains Mono advance width per point
    title = "terminal wrapped"
    url = "github.com/taziksh/TerminalWrapped"
    block_w = max((len(title) + 2) * title_pt * advance, len(url) * body_pt * advance)
    x = int((w - block_w) / 2)
    y = int(h / 2 - 190 * s)
    prompt_w = int(2 * title_pt * advance)
    magick("-size", f"{w}x{h}", f"xc:{CRUST}", "-gravity", "northwest",
           "-font", MONO_BOLD, "-pointsize", title_pt,
           "-fill", GREEN, "-annotate", f"+{x}+{y}", "❯",
           "-fill", TEXT, "-annotate", f"+{x + prompt_w}+{y}", title,
           "-font", MONO, "-pointsize", body_pt,
           "-fill", OVERLAY, "-annotate", f"+{x}+{y + int(200 * s)}", "# your shell history, wrapped",
           "-fill", BLUE, "-annotate", f"+{x}+{y + int(290 * s)}", url,
           f"PNG24:{out}")


def window(w, h, frame_out, mask_out):
    win_w, win_h = TERM_W, TERM_H + BAR_H
    x, y = (w - win_w) // 2, (h - win_h) // 2
    shadow = HERE / "shadow.tmp.png"
    magick("-size", f"{w}x{h}", "xc:none", "-fill", "#000000cc",
           "-draw", f"roundrectangle {x},{y + 30} {x + win_w},{y + win_h + 30} {RADIUS},{RADIUS}",
           "-blur", "0x50", shadow)
    lights = []
    for i, color in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        cx, cy = x + 52 + i * 44, y + BAR_H // 2
        lights += ["-fill", color, "-draw", f"circle {cx},{cy} {cx + 13},{cy}"]
    magick("-size", f"{w}x{h}", f"xc:{CRUST}", shadow, "-composite",
           "-fill", BASE, "-draw", f"roundrectangle {x},{y} {x + win_w},{y + win_h} {RADIUS},{RADIUS}",
           "-stroke", "#ffffff14", "-strokewidth", "2", "-fill", "none",
           "-draw", f"roundrectangle {x},{y} {x + win_w},{y + win_h} {RADIUS},{RADIUS}", "-stroke", "none",
           *lights,
           "-font", MONO, "-fill", OVERLAY, "-pointsize", "32", "-gravity", "north",
           "-annotate", f"+0+{y + BAR_H // 2 - 20}", "~/TerminalWrapped",
           f"PNG24:{frame_out}")
    shadow.unlink()
    # Content mask: square top (it sits under the bar), rounded bottom corners.
    magick("-size", f"{TERM_W}x{TERM_H}", "xc:black", "-fill", "white",
           "-draw", f"roundrectangle 0,-{RADIUS} {TERM_W - 1},{TERM_H - 1} {RADIUS},{RADIUS}", mask_out)
    return x, y + BAR_H


if __name__ == "__main__":
    w = int(sys.argv[1]) if len(sys.argv) > 1 else 3840
    h = int(sys.argv[2]) if len(sys.argv) > 2 else 2160
    end_card(w, h, HERE / "end.png")
    x, y = window(w, h, HERE / "frame.png", HERE / "mask.png")
    print(f"{x} {y}")
