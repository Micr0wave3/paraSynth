"""Builds voice-card.kicad_pcb from design.py, placement.txt and routes.txt."""
import json, math, os, sys
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from design import PARTS, nets
from build_sch import uid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
PCB = os.path.join(OUT, "voice-card.kicad_pcb")
W, H, R = 98.0, 80.0, 3.0
X0, Y0 = 50.0, 50.0                      # where the board sits on the sheet
V = lambda x, y: VECTOR2I(FromMM(round(X0 + x, 4)), FromMM(round(Y0 + y, 4)))

# design rules live in the project file
pro = os.path.join(OUT, "voice-card.kicad_pro")
d = json.load(open(pro))
rules = d.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {})
rules.update(min_clearance=0.15, min_track_width=0.15, min_via_diameter=0.5, min_through_hole_diameter=0.3,
             min_via_annular_width=0.13, min_copper_edge_clearance=0.4, min_hole_to_hole=0.25, min_hole_clearance=0.25,
             min_text_height=0.7, min_text_thickness=0.1)
d.setdefault("net_settings", {})["classes"] = [dict(name="Default", clearance=0.15, track_width=0.2, via_diameter=0.6, via_drill=0.3,
    microvia_diameter=0.3, microvia_drill=0.1, diff_pair_gap=0.25, diff_pair_width=0.2, wire_width=6, bus_width=12, line_style=0,
    pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", priority=2147483647)]
d["net_settings"].setdefault("meta", {"version": 4})
json.dump(d, open(pro, "w"), indent=2)

if os.path.exists(PCB):
    os.remove(PCB)
b = pcbnew.NewBoard(PCB)
b.SetCopperLayerCount(4)
b.SetLayerName(pcbnew.In1_Cu, "In1.Cu")
ds = b.GetDesignSettings()
ds.SetBoardThickness(FromMM(1.6))
ds.m_MinClearance = FromMM(0.15)
ds.m_CopperEdgeClearance = FromMM(0.4)

net = {}
for i, n in enumerate(nets(), 1):
    # KiCad gives label-driven nets a leading slash on the root sheet
    net[n] = pcbnew.NETINFO_ITEM(b, "/" + n)
    b.Add(net[n])

# KiCad's own names for unconnected pins, so the board matches the schematic exactly
NC = {}
from sexp import parse, kids
for n in kids(kids(parse(open(os.path.join(HERE, "netlist.net"), encoding="utf8").read()), "nets")[0], "net"):
    nm = kids(n, "name")[0][1].strip('"')
    if nm.startswith("unconnected-"):
        k = kids(n, "node")[0]
        NC[kids(k, "ref")[0][1].strip('"'), kids(k, "pin")[0][1].strip('"')] = nm

pos = {}
for l in open(os.path.join(HERE, "placement.txt")):
    f = l.split()
    if f[0] != "COST":
        pos[f[0]] = (float(f[1]), float(f[2]), int(f[3]))

boxes = []        # areas where silkscreen text may not go
labels = []
for p in PARTS.values():
    lib, name = p.fp.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(p.ref)
    fp.SetValue(p.value)
    first = 1
    fp.SetPath(pcbnew.KIID_PATH("/" + uid(p.ref + str(first))))
    x, y, q = pos[p.ref]
    b.Add(fp)
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(90 * q)
    for pad in fp.Pads():
        n = p.pins.get(pad.GetNumber())
        if n:
            pad.SetNet(net[n])
        elif pad.GetNumber() in p.pins:
            nc = pcbnew.NETINFO_ITEM(b, NC[p.ref, pad.GetNumber()])
            b.Add(nc)
            pad.SetNet(nc)
        r = pad.GetBoundingBox()
        boxes.append((ToMM(r.GetLeft()), ToMM(r.GetTop()), ToMM(r.GetRight()), ToMM(r.GetBottom())))
    ref, val = fp.Reference(), fp.Value()
    val.SetVisible(False)
    if p.ref[0] in "UJ":           # keep text out from under the part itself
        r = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        boxes.append((ToMM(r.GetLeft()), ToMM(r.GetTop()), ToMM(r.GetRight()), ToMM(r.GetBottom())))
    if p.ref[0] in "UJ" or p.ref.startswith("TP"):
        labels.append((fp, p))
    else:
        ref.SetVisible(False)
    fp.SetField("MPN", p.mpn)
    fp.GetField("MPN").SetVisible(False)
    if p.ref.startswith("TP") or p.ref[0] == "H":
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS:
            r = g.GetBoundingBox()
            boxes.append((ToMM(r.GetLeft()), ToMM(r.GetTop()), ToMM(r.GetRight()), ToMM(r.GetBottom())))


def size(s, h):
    return len(s) * h * 0.95, h * 1.3


def spot(cx, cy, hw, hh, w, h):
    """Nearest free place for a text box around a part."""
    best = None
    for vert in (False, True):
        tw, th = (h, w) if vert else (w, h)
        for i in range(-40, 41):
            for j in range(-40, 41):
                x, y = cx + i * 0.4, cy + j * 0.4
                r = (x - tw / 2 - .12, y - th / 2 - .12, x + tw / 2 + .12, y + th / 2 + .12)
                if r[0] < X0 + .6 or r[1] < Y0 + .6 or r[2] > X0 + W - .6 or r[3] > Y0 + H - .6:
                    continue
                dist = math.hypot(max(0, abs(x - cx) - hw), max(0, abs(y - cy) - hh)) + 0.02 * math.hypot(x - cx, y - cy) + (0.6 if vert else 0)
                if best and dist >= best[0]:
                    continue
                if any(r[0] < k[2] and r[2] > k[0] and r[1] < k[3] and r[3] > k[1] for k in boxes):
                    continue
                best = (dist, x, y, vert, r)
    return best


missing = []
for fp, p in sorted(labels, key=lambda t: t[1].ref.startswith("TP")):
    t = fp.Reference()
    s, h = p.ref, 0.9
    if p.ref.startswith("TP"):       # a test point is more useful labelled with its signal
        t.SetVisible(False)
        t = fp.Value()
        t.SetLayer(pcbnew.F_SilkS)
        t.SetVisible(True)
        s, h = p.value, 0.8
    c = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    cx, cy = ToMM(c.GetCenter().x), ToMM(c.GetCenter().y)
    k = spot(cx, cy, ToMM(c.GetWidth()) / 2, ToMM(c.GetHeight()) / 2, *size(s, h))
    t.SetTextSize(VECTOR2I(FromMM(h), FromMM(h)))
    t.SetTextThickness(FromMM(0.13))
    if not k:
        missing.append(p.ref)
        t.SetVisible(False)
        continue
    _, x, y, vert, r = k
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetKeepUpright(False)
    t.SetTextAngleDegrees(90 if vert else 0)
    t.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
    boxes.append(r)
print("labels without room:", missing or "none")

# outline with rounded corners
def edge(kind, *pts):
    s = pcbnew.PCB_SHAPE(b, kind)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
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

for l in open(os.path.join(HERE, "routes.txt")):
    f = l.split()
    if f[0] == "SEG":
        t = pcbnew.PCB_TRACK(b)
        t.SetLayer(pcbnew.B_Cu if f[2] == "1" else pcbnew.F_Cu)
        t.SetStart(V(float(f[3]), float(f[4]))); t.SetEnd(V(float(f[5]), float(f[6])))
        t.SetWidth(FromMM(float(f[7])))
    else:
        t = pcbnew.PCB_VIA(b)
        t.SetPosition(V(float(f[2]), float(f[3])))
        t.SetWidth(FromMM(0.6)); t.SetDrill(FromMM(0.3))
        t.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    t.SetNet(net[f[1]])
    b.Add(t)

for layer, n in ((pcbnew.F_Cu, "GND"), (pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+12V"), (pcbnew.B_Cu, "GND")):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net[n])
    o = z.Outline()
    o.NewOutline()
    for x, y in ((0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)):
        o.Append(V(x, y))
    z.SetLocalClearance(FromMM(0.2))
    z.SetMinThickness(FromMM(0.2))
    z.SetThermalReliefGap(FromMM(0.25))
    z.SetThermalReliefSpokeWidth(FromMM(0.3))
    # every top-side ground pad has its own via to the plane, so the top pour joins at the vias
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_NONE if layer == pcbnew.F_Cu else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(n + " " + b.GetLayerName(layer))
    b.Add(z)

for s, x, y, h in (("paraSynth voice card rev A", 49, H - 2.2, 1.2),):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
    t.SetPosition(V(x, y)); t.SetTextSize(VECTOR2I(FromMM(h), FromMM(h))); t.SetTextThickness(FromMM(0.18))
    b.Add(t)
pcbnew.SaveBoard(PCB, b)
b = pcbnew.LoadBoard(PCB)                           # reload first: only then does the fill keep clear of holes and edges
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print("board saved:", len(list(b.GetFootprints())), "footprints,", len(list(b.GetTracks())), "tracks and vias")
