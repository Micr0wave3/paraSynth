"""Dumps pad and courtyard geometry, nets and layout settings as plain text for Layout.java."""
import pcbnew
from load import *
mm = pcbnew.ToMM


_scratch = pcbnew.BOARD()                 # flipping a part needs a board to know the layer count


def footprint(p):
    lib, name = p.fp.split(":")
    fp = pcbnew.FootprintLoad(footprint_path(lib), name)
    assert fp, p.fp
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    if p.side == "B":
        fp.SetParent(_scratch)
        fp.Flip(pcbnew.VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(0)
    return fp


if __name__ == "__main__":
    with open(gen("geom.txt"), "w") as f:
        c = CFG
        f.write(f"SIZE {c['w']} {c['h']}\nHALF {' '.join(map(str, c['half']))}\n")
        for n in c["planes"]:
            f.write(f"PLANE {n}\n")
        for k in ("heavy", "light", "wide"):
            if c[k]:
                f.write(f"{k.upper()} {c[k]}\n")
        for r, (x, y) in c["seeds"].items():
            f.write(f"SEED {r} {x} {y}\n")
        for v in c["viapad"]:
            f.write(f"VIAPAD {v}\n")
        for x0, y0, x1, y1 in c["keep"]:
            f.write(f"KEEP {x0} {y0} {x1} {y1}\n")
        for p in PARTS.values():
            fp = footprint(p)
            b = fp.GetCourtyard(pcbnew.B_CrtYd if p.side == "B" else pcbnew.F_CrtYd).BBox()
            if b.GetWidth() <= 0:
                b = fp.GetBoundingBox(False)
            l, t, r, bt = mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())
            pads = [d for d in fp.Pads() if d.IsOnCopperLayer()]      # solder-paste openings are not copper
            if p.side == "B":                                          # only its pins reach the front
                bb = [d.GetBoundingBox() for d in pads]
                l, t = min(mm(q.GetLeft()) for q in bb) - .4, min(mm(q.GetTop()) for q in bb) - .4
                r, bt = max(mm(q.GetRight()) for q in bb) + .4, max(mm(q.GetBottom()) for q in bb) + .4
            elif p.hand and p.ref[0] == "U":                           # soldered by hand: leave room for the iron
                l, t, r, bt = l - 0.8, t - 0.8, r + 0.8, bt + 0.8
            near = f"{p.near[0]}.{p.near[1]}" if p.near else "-"
            fix = " ".join(map(str, p.at)) if p.at else "-"
            f.write(f"PART {p.ref} {l:.3f} {t:.3f} {r:.3f} {bt:.3f} {near} {p.block.replace(' ', '_')} {fix}\n")
            for d in pads:
                q, s = d.GetPosition(), d.GetBoundingBox()
                net = p.pins.get(d.GetNumber()) or "-"
                f.write(f"PAD {d.GetNumber() or '_'} {mm(q.x):.3f} {mm(q.y):.3f} {mm(s.GetWidth()):.3f} {mm(s.GetHeight()):.3f} {int(d.GetDrillSize().x > 0)} {net}\n")
