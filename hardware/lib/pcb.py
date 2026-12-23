"""Builds the board file from the design and the placement. freeroute.py then adds tracks and copper pours."""
import json, math, os, re
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from load import *
from geom import footprint
from sch import uid, SHEET
from sexp import parse, kids

W, H, R = float(CFG["w"]), float(CFG["h"]), CFG["radius"]
PCB = at(NAME + ".kicad_pcb")
X0, Y0 = 50.0, 50.0
V = lambda x, y: VECTOR2I(FromMM(round(X0 + x, 4)), FromMM(round(Y0 + y, 4)))
F, B = pcbnew.F_Cu, pcbnew.B_Cu

d = json.load(open(at(NAME + ".kicad_pro")))
rules = d.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {})
rules.update(min_clearance=0.15, min_track_width=0.15, min_via_diameter=0.5, min_through_hole_diameter=0.3, min_via_annular_width=0.13,
             min_copper_edge_clearance=0.4, min_hole_to_hole=0.25, min_hole_clearance=0.25, min_text_height=0.7, min_text_thickness=0.1,
             min_resolved_spokes=1)      # every ground pad also has its own track or via
cls = lambda name, width, clear, pri: dict(name=name, clearance=clear, track_width=width, via_diameter=0.6, via_drill=0.3,
    microvia_diameter=0.3, microvia_drill=0.1, diff_pair_gap=0.15, diff_pair_width=0.2, wire_width=6, bus_width=12, line_style=0,
    pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", priority=pri)
ns = d.setdefault("net_settings", {})
clear = CFG["clearance"]
ns["classes"] = [cls("Default", 2 * CFG["half"][0], clear, 2147483647), cls("Power", 2 * CFG["half"][1], clear, 0)]
ns["netclass_patterns"] = [dict(netclass="Power", pattern="/" + n) for n in nets() if CFG["wide"] and re.fullmatch(CFG["wide"], n)]
for k, (width, names) in enumerate(CFG["classes"].items()):              # extra widths, e.g. for heavy currents
    ns["classes"].append(cls(f"W{width}", float(width), clear, k + 1))
    ns["netclass_patterns"] += [dict(netclass=f"W{width}", pattern="/" + n) for n in nets() if re.fullmatch(names, n)]
d["net_settings"].setdefault("meta", {"version": 4})
json.dump(d, open(at(NAME + ".kicad_pro"), "w"), indent=2)

if os.path.exists(PCB):
    os.remove(PCB)
b = pcbnew.NewBoard(PCB)
b.SetCopperLayerCount(CFG["layers"])
ds = b.GetDesignSettings()
ds.SetBoardThickness(FromMM(1.6))
ds.m_MinClearance, ds.m_CopperEdgeClearance, ds.m_HoleClearance, ds.m_HoleToHoleMin = FromMM(0.15), FromMM(0.4), FromMM(0.25), FromMM(0.25)
net = {}
for n in nets():
    net[n] = pcbnew.NETINFO_ITEM(b, "/" + n)       # KiCad gives labelled nets a leading slash on the root sheet
    b.Add(net[n])
NC = {}
for n in kids(kids(parse(open(gen("netlist.net"), encoding="utf8").read()), "nets")[0], "net"):
    nm = kids(n, "name")[0][1].strip('"')
    if nm.startswith("unconnected-"):
        for k in kids(n, "node"):
            NC[kids(k, "ref")[0][1].strip('"'), kids(k, "pin")[0][1].strip('"')] = nm
pos = {}
for l in open(gen("placement.txt")):
    f = l.split()
    if f[0] != "COST":
        pos[f[0]] = (float(f[1]), float(f[2]), int(f[3]))

boxes, labels = {"F": [], "B": []}, []
mmbox = lambda r: (ToMM(r.GetLeft()), ToMM(r.GetTop()), ToMM(r.GetRight()), ToMM(r.GetBottom()))
for p in PARTS.values():
    fp = footprint(p)
    lib, name = p.fp.split(":")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(p.ref); fp.SetValue(p.value)
    fp.SetPath(pcbnew.KIID_PATH("/" + uid(p.ref + "1")))
    x, y, q = pos[p.ref]
    b.Add(fp)
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(90 * q)
    made = {}
    for pad in fp.Pads():
        num = pad.GetNumber()
        n = p.pins.get(num)
        if n:
            pad.SetNet(net[n])
        elif (p.ref, num) in NC:
            nm = NC[p.ref, num]
            if nm not in made:
                made[nm] = pcbnew.NETINFO_ITEM(b, nm)
                b.Add(made[nm])
            pad.SetNet(made[nm])
        thru = pad.GetDrillSize().x > 0
        for s in ("F", "B") if thru else (p.side,):
            boxes[s].append(mmbox(pad.GetBoundingBox()))
    fp.Value().SetVisible(False)
    if p.ref[0] in "UJ" or len(p.pins) > 3 and p.ref[0] != "R":      # keep text out from under the part itself
        boxes[p.side].append(mmbox(fp.GetCourtyard(pcbnew.B_CrtYd if p.side == "B" else pcbnew.F_CrtYd).BBox()))
    if p.ref[0] in "UJ" and not p.ref.startswith("JP") or p.ref.startswith("TP") or p.ref.startswith("JP"):
        labels.append((fp, p))
    else:
        fp.Reference().SetVisible(False)
    fp.SetField("MPN", p.mpn)
    fp.GetField("MPN").SetVisible(False)
    if p.ref.startswith(("TP", "JP")) or p.ref[0] == "H":
        fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            boxes["F" if g.GetLayer() == pcbnew.F_SilkS else "B"].append(mmbox(g.GetBoundingBox()))


def spot(cx, cy, hw, hh, w, h, side):
    best = None
    for vert in (False, True) if hw else (False,):
        tw, th = (h, w) if vert else (w, h)
        for i in range(-45, 46):
            for j in range(-45, 46):
                x, y = cx + i * 0.4, cy + j * 0.4
                r = (x - tw / 2 - .12, y - th / 2 - .12, x + tw / 2 + .12, y + th / 2 + .12)
                if r[0] < X0 + .6 or r[1] < Y0 + .6 or r[2] > X0 + W - .6 or r[3] > Y0 + H - .6:
                    continue
                dist = math.hypot(max(0, abs(x - cx) - hw), max(0, abs(y - cy) - hh)) + 0.02 * math.hypot(x - cx, y - cy) + (0.6 if vert else 0)
                if best and dist >= best[0]:
                    continue
                if any(r[0] < k[2] and r[2] > k[0] and r[1] < k[3] and r[3] > k[1] for k in boxes[side]):
                    continue
                best = (dist, x, y, vert, r)
    return best


def silk(t, s, x, y, h, side, vert=False):
    if isinstance(t, pcbnew.PCB_TEXT):
        t.SetText(s)
    t.SetLayer(pcbnew.B_SilkS if side == "B" else pcbnew.F_SilkS)
    t.SetMirrored(side == "B")
    t.SetTextSize(VECTOR2I(FromMM(h), FromMM(h))); t.SetTextThickness(FromMM(max(0.13, h * 0.14)))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetKeepUpright(False)
    t.SetTextAngleDegrees(90 if vert else 0)
    t.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))


missing = []
def text(s, x, y, h, side):
    t = pcbnew.PCB_TEXT(b)
    silk(t, s, X0 + x, Y0 + y, h, side)
    b.Add(t)
    boxes[side].append(mmbox(t.GetBoundingBox()))
for s, x, y, h, side in CFG["texts"]:                          # as close to the wanted place as the parts allow
    k = spot(X0 + x, Y0 + y, 0, 0, len(s) * h, h * 1.8, side)
    text(s, k[1] - X0, k[2] - Y0, h, side) if k else missing.append(s)
for fp, p in sorted(labels, key=lambda t: (t[1].ref.startswith("TP"), t[1].ref[0] != "J")):
    t = fp.Reference()
    s, h, side = p.ref, 0.9, p.side
    if p.ref.startswith(("TP", "JP")):          # more useful labelled with what it carries
        t.SetVisible(False)
        t = fp.Value(); t.SetVisible(True)
        s, h = p.value, 0.8
    c = mmbox(fp.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd).BBox())
    k = spot((c[0] + c[2]) / 2, (c[1] + c[3]) / 2, (c[2] - c[0]) / 2, (c[3] - c[1]) / 2, len(s) * h * 0.95, h * 1.3, side)
    if not k:
        missing.append(p.ref); t.SetVisible(False)
        continue
    silk(t, s, k[1], k[2], h, side, k[3])
    boxes[side].append(k[4])
    if p.ref[0] == "J" and p.ref[1] != "P" and p.value:         # say what plugs in here
        s, h = p.value, 0.9
        k = spot((c[0] + c[2]) / 2, (c[1] + c[3]) / 2, (c[2] - c[0]) / 2, (c[3] - c[1]) / 2, len(s) * h * 0.95, h * 1.3, side)
        if k:
            u = pcbnew.PCB_TEXT(b)
            silk(u, s, k[1], k[2], h, side, k[3])
            b.Add(u)
            boxes[side].append(k[4])
        else:
            missing.append(p.ref + " name")
print("labels without room:", missing or "none")


def edge(kind, *pts):
    s = pcbnew.PCB_SHAPE(b, kind)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1))
    if kind == pcbnew.SHAPE_T_SEGMENT:
        s.SetStart(V(*pts[0])); s.SetEnd(V(*pts[1]))
    else:
        s.SetArcGeometry(V(*pts[0]), V(*pts[1]), V(*pts[2]))
    b.Add(s)
k = R * (1 - math.sqrt(0.5))
S, A = pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_ARC
edge(S, (R, 0), (W - R, 0)); edge(S, (W, R), (W, H - R)); edge(S, (W - R, H), (R, H)); edge(S, (0, H - R), (0, R))
edge(A, (0, R), (k, k), (R, 0)); edge(A, (W - R, 0), (W - k, k), (W, R))
edge(A, (W, H - R), (W - k, H - k), (W - R, H)); edge(A, (R, H), (k, H - k), (0, H - R))

pcbnew.SaveBoard(PCB, b)
print("board placed:", len(list(b.GetFootprints())), "footprints")
