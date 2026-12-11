#!/bin/bash
# Download Behance project images at the largest size offered, saved as JPGs no wider than 2400px (tall images keep their full height).
# Never enlarges an image. Usage: tools/fetch-behance.sh <project-slug> <file> [<file> ...]
# where each <file> is the image's file name on Behance's image server.
set -u
cd "$(dirname "$0")/../images/work" || exit 1
slug=$1; shift; mkdir -p "$slug"; n=1
for f in "$@"; do
  out=$slug/b$(printf %02d $n); ok=""
  for folder in max_3840 2800 source fs hd 1400 max_1200; do
    code=$(curl -s -o "$out.src" -w '%{http_code}' "https://mir-s3-cdn-cf.behance.net/project_modules/$folder/$f")
    [ "$code" = 200 ] && { ok=$folder; break; }
  done
  if [ -z "$ok" ]; then echo "$out FAILED"; rm -f "$out.src"
  else
    w=$(sips -g pixelWidth "$out.src" | awk '/pixelWidth/{print $2}')
    if [ "$w" -gt 2400 ]; then sips --resampleWidth 2400 -s format jpeg -s formatOptions 82 "$out.src" --out "$out.jpg" >/dev/null
    else sips -s format jpeg -s formatOptions 82 "$out.src" --out "$out.jpg" >/dev/null; fi
    rm "$out.src"
    echo "$out $ok ${w}px -> $(sips -g pixelWidth -g pixelHeight "$out.jpg" | awk '/pixel/{printf $2" "}') $(du -k "$out.jpg" | cut -f1)KB"
  fi
  n=$((n+1))
done
