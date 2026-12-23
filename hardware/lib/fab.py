"""Exports the manufacturing files for one board, then reads them back and checks them."""
import csv, os, re, subprocess, sys, zipfile
from collections import OrderedDict
from load import *
from catalog import info, LCSC

FAB, G = at("fab"), at("fab/gerbers")
os.makedirs(G, exist_ok=True)
for n in os.listdir(G):                       # only files this tool wrote on an earlier run
    if re.fullmatch(re.escape(NAME) + r"[-\w.]*\.(g\w+|drl)", n):
        os.remove(os.path.join(G, n))
PCB, raw = at(NAME + ".kicad_pcb"), gen("positions-raw.csv")
run = lambda *a: subprocess.run([CLI, *a], check=True, capture_output=True)
inner = ",".join(f"In{i}.Cu" for i in range(1, CFG["layers"] - 1))
run("pcb", "export", "gerbers", "-o", G + "/", "--layers", "F.Cu," + (inner + "," if inner else "") + "B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", "--no-x2", "--subtract-soldermask", PCB)
run("pcb", "export", "drill", "-o", G + "/", "--excellon-separate-th", "--excellon-units", "mm", PCB)
run("pcb", "export", "pos", "-o", raw, "--format", "csv", "--units", "mm", "--side", "both", PCB)
rows, hand = OrderedDict(), OrderedDict()
extra = getattr(design, "CATALOG", {})
for p in PARTS.values():
    if p.ref.startswith(("TP", "JP")) or p.ref[0] == "H":
        continue
    mpn, desc = info(p, extra)
    if "_cable" in p.pins:
        mpn, desc = f"2x{(len(p.pins) - 1) // 2} 2.54 mm shrouded IDC box header, straight", "Through-hole" + (", fitted on the back" if p.side == "B" else "")
    (hand if p.hand else rows).setdefault((mpn, desc, p.value, p.fp.split(":")[1]), []).append(p.ref)
codes = {**LCSC, **getattr(design, "LCSC", {})}
for name, table in (("bom-assembly.csv", rows), ("bom-hand-solder.csv", hand)):
    with open(os.path.join(FAB, name), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part", "Description", "Qty"])
        for (mpn, desc, val, fp), refs in table.items():
            w.writerow([val, ",".join(refs), fp, codes.get(mpn, ""), mpn, desc, len(refs)])
placed = set()
HAND = {p.ref for p in PARTS.values() if p.hand}
with open(os.path.join(FAB, "positions-assembly.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in csv.DictReader(open(raw)):
        if r["Ref"] not in HAND:
            w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", r["Side"].capitalize(), r["Rot"]])
            placed.add(r["Ref"])
zp = os.path.join(FAB, NAME + "-gerbers.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for n in sorted(os.listdir(G)):
        z.write(os.path.join(G, n), n)

# ------------------------------------------------------------- read everything back
import pcbnew
brd = pcbnew.LoadBoard(PCB)
drills = {"PTH": 0, "NPTH": 0}
for fp in brd.GetFootprints():
    for q in fp.Pads():
        if q.GetDrillSize().x:
            drills["NPTH" if q.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else "PTH"] += 1
drills["PTH"] += sum(t.GetClass() == "PCB_VIA" for t in brd.GetTracks())
bad = 0
z = zipfile.ZipFile(zp)
rd = lambda end: next((z.read(n).decode() for n in z.namelist() if n.endswith(end)), "")
edge = [(int(x), int(y)) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)", rd("Edge_Cuts.gm1"), re.M)]
w_, h_ = [(max(v) - min(v)) / 1e6 for v in zip(*edge)]
cu = [n for n in z.namelist() if re.search(r"\.(gtl|g\d|gbl)$", n)]
cnt = {k: len(re.findall(r"^X[-\d.]+Y[-\d.]+", rd("-" + k + ".drl"), re.M)) for k in ("PTH", "NPTH")}
want = {r for refs in rows.values() for r in refs}
bare = [q.GetNumber() for fp in brd.GetFootprints() for q in fp.Pads() if False]
for ok, msg in ((abs(w_ - CFG["w"]) < .01 and abs(h_ - CFG["h"]) < .01, f"outline {w_:g} x {h_:g} mm"), (max(w_, h_) < 100, "under 100 mm"),
                (len(cu) == CFG["layers"], f"{len(cu)} copper layers"), (cnt == drills, f"holes in the drill files {cnt} match the board {drills}"),
                (placed == want, f"parts list and placement file agree on {len(want)} parts {placed ^ want or ''}"),
                (all(r[0] for r in [*rows, *hand]), "every line has a part to order")):
    print("PASS" if ok else "FAIL", msg)
    bad += not ok
nocode = [k[0] for k in rows if k[0] not in codes]
print(f"{len(rows)} assembly lines, {len(nocode)} without a confirmed supplier code; {sum(map(len, hand.values()))} through-hole or hand-soldered parts")
sys.exit(bool(bad))
