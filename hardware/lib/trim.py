"""Removes printed outline pieces that would land on another part's pads, and pulls marks that cross the board edge inside it. Tracks and copper stay as they are."""
import os
import pcbnew
from load import *
PCB = at(NAME + ".kicad_pcb")
pro = open(at(NAME + ".kicad_pro"), "rb").read()
b = pcbnew.LoadBoard(PCB)
gap, n, LIST = pcbnew.FromMM(0.1), 0, gen("trimmed.txt")
refs = set(open(LIST).read().split()) if os.path.exists(LIST) else set()      # the rule check expects these to differ from the library
for silk, cu, mask in ((pcbnew.F_SilkS, pcbnew.F_Cu, pcbnew.F_Mask), (pcbnew.B_SilkS, pcbnew.B_Cu, pcbnew.B_Mask)):
    pads = [(p, fp.GetReference(), p.GetEffectiveShape(cu)) for fp in b.GetFootprints() for p in fp.Pads() if p.IsOnLayer(mask) and p.IsOnLayer(cu)]
    for fp in b.GetFootprints():
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() == silk and isinstance(g, pcbnew.PCB_SHAPE):
                s = g.GetEffectiveShape(silk)
                if any(r != fp.GetReference() and s.Collide(q, gap) for p, r, q in pads):
                    fp.Delete(g); n += 1; refs.add(fp.GetReference())
edge = b.GetBoardEdgesBoundingBox()                                          # includes half the outline's own width
lim, m = pcbnew.FromMM(0.25), 0
clamp = lambda p: pcbnew.VECTOR2I(min(max(p.x, edge.GetLeft() + lim), edge.GetRight() - lim), min(max(p.y, edge.GetTop() + lim), edge.GetBottom() - lim))
for fp in b.GetFootprints():
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and isinstance(g, pcbnew.PCB_SHAPE) and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            p, q = clamp(g.GetStart()), clamp(g.GetEnd())
            if p != g.GetStart() or q != g.GetEnd():
                g.SetStart(p); g.SetEnd(q); m += 1; refs.add(fp.GetReference())
if n or m:
    open(LIST, "w").write(" ".join(sorted(refs)))
    pcbnew.SaveBoard(PCB, b)
    open(at(NAME + ".kicad_pro"), "wb").write(pro)
print("printed lines taken off neighbouring pads:", n)
if m:
    print("printed lines pulled inside the board edge:", m)
