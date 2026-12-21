#!/usr/bin/env bash
# Build the launch video: a square (1:1) terminal recording for X.
#   1. title card (brand.py)   2. terminal capture (vhs, retried if it drops frames)
#   3. 2x speed, crossfade into the title card, cold open on it
#   Outputs: demo.mp4 (2160x2160), demo-1080p.mp4 (1080x1080), demo.gif (README)
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
size=2160   # square: the content (64-col card + ~32 lines) is about 1:1
speed=2     # attention spans: terminal part at 2x, title card at 1x

python3 assets/brand.py $size $size
# vhs drops frames under load, which squashes the timeline. The tape runs
# ~14.5s in real time, so re-record until the capture is close to that.
for attempt in 1 2 3 4; do
  vhs assets/demo.tape
  raw_dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 assets/raw.mp4)
  echo "raw capture (attempt $attempt): ${raw_dur}s"
  python3 -c "import sys; sys.exit(0 if $raw_dur >= 13.5 else 1)" && break
  [ "$attempt" = 4 ] && { echo "capture keeps dropping frames; close other apps and retry" >&2; exit 1; }
done

cd assets
enc=(-c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p)

# Upscale the capture, then speed up the finished footage.
ffmpeg -v error -y -i raw.mp4 -vf "fps=24,scale=$size:$size:flags=lanczos,setpts=PTS/$speed,fps=24,setsar=1" \
  "${enc[@]}" "$tmp/main.mp4"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp/main.mp4")
ffmpeg -v error -y -loop 1 -t 2.2 -i end.png -vf "fps=24,format=yuv420p,setsar=1" "${enc[@]}" "$tmp/end.mp4"

# Cross-fade into the title card, and open on it for 0.5s: X previews a
# frame just after the start, and the loop then runs card -> terminal -> card.
offset=$(python3 -c "print(round($dur-0.4,2))")
ffmpeg -v error -y -loop 1 -t 0.5 -i end.png -i "$tmp/main.mp4" -i "$tmp/end.mp4" -filter_complex \
  "[0]fps=24,format=yuv420p,setsar=1[open];[1][2]xfade=transition=fade:duration=0.4:offset=$offset[body];[open][body]concat=n=2:v=1:a=0,format=yuv420p" \
  "${enc[@]}" -movflags +faststart demo.mp4

ffmpeg -v error -y -i demo.mp4 -vf "scale=1080:1080:flags=lanczos" "${enc[@]}" -movflags +faststart demo-1080p.mp4
ffmpeg -v error -y -i demo.mp4 -vf "fps=10,scale=600:600:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a" demo.gif

rm -f raw.mp4 end.png
for f in demo.mp4 demo-1080p.mp4 demo.gif; do
  echo "$f $(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0:s=x $f) $(ffprobe -v error -show_entries format=duration -of csv=p=0 $f)s $(du -h $f | cut -f1)"
done
