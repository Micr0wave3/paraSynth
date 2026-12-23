"""Loads the board named on the command line: python tool.py <board folder>."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, sys.argv[1])
GEN = os.path.join(OUT, "gen")
sys.path[:0] = [GEN, os.path.join(ROOT, "lib")]
from parts import PARTS, CFG, nets
import design
NAME = CFG["name"]
at = lambda n: os.path.join(OUT, n)
gen = lambda n: os.path.join(GEN, n)
KICAD = r"C:\Program Files\KiCad\10.0"
FP = KICAD + r"\share\kicad\footprints"
CLI = KICAD + r"\bin\kicad-cli.exe"


def footprint_path(lib):
    own = os.path.join(ROOT, "lib", lib + ".pretty")
    return own if os.path.isdir(own) else os.path.join(FP, lib + ".pretty")
