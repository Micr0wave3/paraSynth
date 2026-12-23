"""Dumps footprint pad and courtyard geometry plus nets as plain text for Layout.java."""
import os, pcbnew
from design import PARTS
FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
mm = pcbnew.ToMM
with open("geom.txt", "w") as f:
    for p in PARTS.values():
        lib, name = p.fp.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        b = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        if b.GetWidth() <= 0:
            b = fp.GetBoundingBox(False)
        l, t, r, bt = mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())
        if p.mpn.startswith("SSI"):     # soldered by hand: leave room for the iron
            l, t, r, bt = l - 0.8, t - 0.8, r + 0.8, bt + 0.8
        near = f"{p.near[0]}.{p.near[1]}" if p.near else "-"
        f.write(f"PART {p.ref} {l:.3f} {t:.3f} {r:.3f} {bt:.3f} {near} {p.block.replace(' ', '_')}\n")
        for d in fp.Pads():
            if not d.IsOnCopperLayer():
                continue  # solder-paste openings are not copper
            c, s = d.GetPosition(), d.GetBoundingBox()
            net = p.pins.get(d.GetNumber()) or "-"
            thru = int(d.GetDrillSize().x > 0)
            f.write(f"PAD {d.GetNumber() or '_'} {mm(c.x):.3f} {mm(c.y):.3f} {mm(s.GetWidth()):.3f} {mm(s.GetHeight()):.3f} {thru} {net}\n")
