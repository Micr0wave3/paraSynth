#!/bin/bash
# bash shotf.sh <board> <out folder>: placement picture (pads, outlines, names)
C="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"; E="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
R=$(cd "$(dirname "$0")/.." && pwd -W)
"$C" pcb export svg -l F.Mask,F.Courtyard,F.Fab,Edge.Cuts --mode-single --page-size-mode 2 --exclude-drawing-sheet -o "$2/$1-P.svg" "$R/$1/$1.kicad_pcb" >/dev/null 2>&1
sed -i 's/width="[0-9.]*mm" height="[0-9.]*mm"/width="1400" height="1400"/' "$2/$1-P.svg"
"$E" --headless --disable-gpu --user-data-dir="$TEMP/edgeshotP" --window-size=1400,1400 --screenshot="$2/$1-P.png" "file:///$2/$1-P.svg" >/dev/null 2>&1
