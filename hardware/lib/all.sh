#!/bin/bash
# bash all.sh <step> <seconds> board...   builds several boards side by side and prints a short report for each
P="/c/Program Files/KiCad/10.0/bin/python.exe"; T=$(mktemp -d); s=$1; n=$2; shift 2
for b in "$@"; do ( "$P" make.py $b $s $n > $T/$b.log 2>&1 ) & done; wait
for b in "$@"; do echo "== $b"; grep -v '^$' $T/$b.log; done
