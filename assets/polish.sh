#!/usr/bin/env bash
# Build the launch video from scratch:
#   1. background + end card (brand.py)   2. terminal capture (vhs)
#   3. slow push-in, crossfade to the end card, 4K + 1080p + README GIF
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

read -r win_x win_y < <(python3 assets/brand.py glow 3840 2160)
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
speed=2  # attention spans: play the terminal part at 2x, the end card at 1x
raw_dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 raw.mp4)
dur=$(python3 -c "print(round($raw_dur/$speed,3))")
frames=$(python3 -c "print(round($raw_dur*24))")
push="scale=5760:3240:flags=lanczos,zoompan=x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=3840x2160:fps=24"

ffmpeg -v error -y -i raw.mp4 -loop 1 -t "$raw_dur" -i mask.png -loop 1 -t "$raw_dur" -i frame.png -filter_complex \
  "[0]fps=24,format=rgba[t];[1]format=gray[m];[t][m]alphamerge[w];[2][w]overlay=$win_x:$win_y:shortest=1,$push:z='1+0.04*on/$frames',format=yuv420p" \
  -c:v libx264 -crf 14 -preset slow "$tmp/main1x.mp4"
# Speed up the finished terminal footage (not its inputs, which drift apart).
ffmpeg -v error -y -i "$tmp/main1x.mp4" -vf "setpts=PTS/$speed,fps=24" \
  -c:v libx264 -crf 14 -preset slow "$tmp/main.mp4"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp/main.mp4")
ffmpeg -v error -y -loop 1 -t 2.2 -i end.png -vf "$push:z='1+0.025*on/53',format=yuv420p" \
  -c:v libx264 -crf 14 -preset slow "$tmp/end.mp4"

offset=$(python3 -c "print(round($dur-0.4,2))")
ffmpeg -v error -y -i "$tmp/main.mp4" -i "$tmp/end.mp4" -filter_complex \
  "[0][1]xfade=transition=fade:duration=0.4:offset=$offset,format=yuv420p" \
  -c:v libx264 -crf 16 -preset slow -movflags +faststart demo.mp4
# Thumbnail: X previews the first frame, which is an empty prompt. Lead with
# two frames of the drawn intro card instead (invisible during playback).
mv demo.mp4 "$tmp/nothumb.mp4"
ffmpeg -v error -y -ss 0.75 -i "$tmp/nothumb.mp4" -frames:v 1 "$tmp/thumb.png"
ffmpeg -v error -y -loop 1 -t 0.0834 -i "$tmp/thumb.png" -i "$tmp/nothumb.mp4" -filter_complex \
  "[0]fps=24,format=yuv420p,setsar=1[a];[1]format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0" \
  -c:v libx264 -crf 16 -preset slow -movflags +faststart demo.mp4
ffmpeg -v error -y -i demo.mp4 -vf "scale=1920:1080:flags=lanczos" \
  -c:v libx264 -crf 17 -preset slow -movflags +faststart demo-1080p.mp4
ffmpeg -v error -y -i demo.mp4 -vf "fps=10,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a" demo.gif

rm -f raw.mp4 end.png frame.png mask.png
for f in demo.mp4 demo-1080p.mp4 demo.gif; do
  echo "$f $(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0:s=x $f) $(du -h $f | cut -f1)"
done
