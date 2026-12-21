"""Render the video's title/end card.

Plain monospace on flat Catppuccin Mocha, like a terminal rather than a poster.

Usage: python3 assets/brand.py [width] [height]
Writes assets/end.png.
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
FONT_DIR = pathlib.Path.home() / "Library/Fonts"
MONO = FONT_DIR / "JetBrainsMono-Regular.ttf"
MONO_BOLD = FONT_DIR / "JetBrainsMono-Bold.ttf"

# Catppuccin Mocha
CRUST = "#1e1e2e"  # Mocha base, same as the terminal, so cuts are seamless
TEXT, OVERLAY = "#cdd6f4", "#6c7086"
GREEN, BLUE = "#a6e3a1", "#89b4fa"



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


if __name__ == "__main__":
    w = int(sys.argv[1]) if len(sys.argv) > 1 else 3840
    h = int(sys.argv[2]) if len(sys.argv) > 2 else 2160
    end_card(w, h, HERE / "end.png")
