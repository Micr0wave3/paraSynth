#!/bin/bash
# bash shot.sh <board> <out folder>: pictures of the copper layers, for looking at current paths
C="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"; E="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
R=$(cd "$(dirname "$0")/.." && pwd -W)
for l in F B; do (
  "$C" pcb export svg -l $l.Cu,$l.Mask,Edge.Cuts --mode-single --page-size-mode 2 --exclude-drawing-sheet -o "$2/$1-$l.svg" "$R/$1/$1.kicad_pcb" >/dev/null 2>&1
  sed -i 's/width="[0-9.]*mm" height="[0-9.]*mm"/width="1200" height="1200"/' "$2/$1-$l.svg"
  "$E" --headless --disable-gpu --user-data-dir="$TEMP/edgeshot$l" --window-size=1200,1200 --screenshot="$2/$1-$l.png" "file:///$2/$1-$l.svg" >/dev/null 2>&1 ) & done; wait
