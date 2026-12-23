"""Widens power tracks as far as their neighbours allow. Freerouting may neck a wide net down to 0.15 mm, and the rule check does not mind.

CFG["widen"]: {net name pattern: widest mm}. Only ever makes tracks wider; laid-by-hand (locked) copper stays as it is.
"""
import re, sys
import pcbnew
from load import *
PCB = at(NAME + ".kicad_pcb")
pro = open(at(NAME + ".kicad_pro"), "rb").read()
b, mm, FM = pcbnew.LoadBoard(PCB), pcbnew.ToMM, pcbnew.FromMM
CLEAR = FM(CFG["clearance"] + 0.005)
rules = [(re.compile("/(?:" + k + ")"), v) for k, v in CFG.get("widen", {}).items()]
edge = b.GetBoardEdgesBoundingBox()
items = []                                               # (net, layers, bounding box, shape per layer, extra clearance)
for t in b.GetTracks():
    items.append((t, t.GetNetCode()))
for f in b.GetFootprints():
    for p in f.Pads():
        items.append((p, p.GetNetCode() if p.IsOnCopperLayer() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH else -1))


def near(t, w):
    x0, y0, x1, y1 = rect(t, w / 2 + FM(0.3))
    return [o for (o, n), (a, c, d, e) in zip(items, boxes) if n != t.GetNetCode() and a < x1 and d > x0 and c < y1 and e > y0]


def rect(o, grow=0):
    r = o.GetBoundingBox()
    return r.GetLeft() - grow, r.GetTop() - grow, r.GetRight() + grow, r.GetBottom() + grow


boxes = [rect(o) for o, _ in items]


def fits(t, l, close):
    s = t.GetEffectiveShape(l)
    for o in close:
        if o.IsOnLayer(l) and s.Collide(o.GetEffectiveShape(l), CLEAR):
            return False
        if isinstance(o, pcbnew.PAD) and o.HasHole() and s.Collide(o.GetEffectiveHoleShape(), FM(0.255)):
            return False
    e = t.GetBoundingBox()
    return min(e.GetLeft() - edge.GetLeft(), e.GetTop() - edge.GetTop(), edge.GetRight() - e.GetRight(), edge.GetBottom() - e.GetBottom()) > FM(0.6)


n = 0
for t in b.GetTracks():
    top = next((v for r, v in rules if r.fullmatch(t.GetNetname())), 0)
    if not top or t.GetClass() != "PCB_TRACK" or t.IsLocked():
        continue
    old, w, close = t.GetWidth(), top, near(t, FM(top))
    while FM(w) > old:
        t.SetWidth(FM(w))
        if fits(t, t.GetLayer(), close):
            n += 1
            break
        w = round(w - 0.05, 3)
    else:
        t.SetWidth(old)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
open(at(NAME + ".kicad_pro"), "wb").write(pro)
print("power track pieces widened:", n)
