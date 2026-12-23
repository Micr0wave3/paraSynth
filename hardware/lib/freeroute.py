"""Routes a placed board with the locally installed Freerouting, through Specctra DSN/SES, then adds the copper pours.

Freerouting reads every pour as a plane, so only pours on inner layers are present while it routes, and those layers are
marked as power layers. Runs without a window and with its usage reporting switched off.
Set FREEROUTING_JAR to use another copy.
"""
import glob, os, re, subprocess, sys, time
import pcbnew
from pcbnew import VECTOR2I, FromMM
from load import *

JAR = os.environ.get("FREEROUTING_JAR") or max(glob.glob(os.path.expanduser("~/tools/freerouting/freerouting-*.jar")), default=None)
PCB, DSN, SES, LOG = at(NAME + ".kicad_pcb"), gen("board.dsn"), gen("board.ses"), gen("freerouting.log")
W, H = float(CFG["w"]), float(CFG["h"])
LAYER = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu}
V = lambda x, y: VECTOR2I(FromMM(round(50 + x, 4)), FromMM(round(50 + y, 4)))


def pour(b, i, zone):
    """zone: (layer, net[, (x0, y0, x1, y1) or [(x, y), ...][, "solid"]])"""
    layer, n = zone[:2]
    area = zone[2] if len(zone) > 2 and zone[2] else (0.5, 0.5, W - 0.5, H - 0.5)
    if not isinstance(area[0], (tuple, list)):
        x0, y0, x1, y1 = area
        area = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    z = pcbnew.ZONE(b)
    z.SetLayer(LAYER[layer]); z.SetNet(b.FindNet("/" + n))
    o = z.Outline(); o.NewOutline()
    for x, y in area:
        o.Append(V(x, y))
    z.SetLocalClearance(FromMM(0.2)); z.SetMinThickness(FromMM(0.2))
    z.SetThermalReliefGap(FromMM(0.25)); z.SetThermalReliefSpokeWidth(FromMM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if len(zone) > 3 else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(i if len(zone) > 2 else 0)
    z.SetZoneName(f"{n} {layer} {i}")
    b.Add(z)


def cut_planes(b, inner):
    """While routing, a plane must not claim the area another plane takes out of it, or vias in there look connected when they are not."""
    for i, z in inner:
        for k, other in inner:
            if k > i and other[0] == z[0] and other[1] != z[1] and len(other) > 2:
                hole = pcbnew.SHAPE_POLY_SET(next(q for q in b.Zones() if q.GetZoneName() == f"{other[1]} {other[0]} {k}").Outline())
                hole.Inflate(FromMM(0.4), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, FromMM(0.01))
                next(q for q in b.Zones() if q.GetZoneName() == f"{z[1]} {z[0]} {i}").Outline().BooleanSubtract(hole)


def stitch(b):
    """Extra vias asked for by the design, where amps change layer. Skips any that survived the round trip."""
    have = {(round(pcbnew.ToMM(t.GetPosition().x) - 50, 3), round(pcbnew.ToMM(t.GetPosition().y) - 50, 3)) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"}
    for n, x, y in CFG["stitch"]:
        if (round(x, 3), round(y, 3)) not in have:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(V(x, y)); v.SetDrill(FromMM(0.3)); v.SetWidth(FromMM(0.6)); v.SetNet(b.FindNet("/" + n)); v.SetLocked(True)
            b.Add(v)
    key = lambda n, l, a, c: (n, l, *sorted((a, c)))
    r2 = lambda p: (round(pcbnew.ToMM(p.x) - 50, 3), round(pcbnew.ToMM(p.y) - 50, 3))
    have = {key(t.GetNetname(), t.GetLayer(), r2(t.GetStart()), r2(t.GetEnd())): t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"}
    for n, layer, width, pts in CFG["prewire"]:               # copper laid before routing: (net, layer, width, points)
        for a, c in zip(pts, pts[1:]):
            old = have.get(key("/" + n, LAYER[layer], tuple(map(float, a)), tuple(map(float, c))))
            if old:
                old.SetWidth(FromMM(width))
                continue
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(FromMM(width)); t.SetLayer(LAYER[layer]); t.SetNet(b.FindNet("/" + n)); t.SetLocked(True)
            b.Add(t)


def main():
    assert JAR and os.path.exists(JAR), "Freerouting not found: set FREEROUTING_JAR"
    for f in (DSN, SES):
        if os.path.exists(f):
            os.remove(f)
    pro = open(at(NAME + ".kicad_pro"), "rb").read()
    b = pcbnew.LoadBoard(PCB)
    resume = "--resume" in sys.argv                     # keep the copper there is and let Freerouting finish or improve it
    redo = {"/" + n for a in sys.argv if a.startswith("--redo=") for n in a[7:].split(",")}      # nets to route afresh
    for t in list(b.GetTracks()):
        if not resume or t.IsLocked() or t.GetNetname() in redo:                                    # locked copper comes back from the design
            b.Delete(t)
    for z in list(b.Zones()):
        b.Delete(z)
    inner = [(i, z) for i, z in enumerate(CFG["zones"]) if z[0].startswith("In")]
    for i, z in inner:
        pour(b, i, z)
        b.SetLayerType(LAYER[z[0]], pcbnew.LT_POWER)
    cut_planes(b, inner)
    stitch(b)
    assert pcbnew.ExportSpecctraDSN(b, DSN), "DSN export failed"
    t0 = time.time()
    with open(LOG, "w") as log:
        r = subprocess.run(["java", "-Xmx2500m", "-jar", JAR, "-de", DSN, "-do", SES, f"--router.autorouter.max_passes={CFG['passes']}", "--gui.enabled=false",
                            "--usage_and_diagnostic_data.disable_analytics=true", "--router.copper_to_edge_clearance_um=520",
                            "--router.neck_width_um=150"], cwd=GEN, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode or not os.path.exists(SES):
        print(open(LOG).read()[-1500:])
        sys.exit("Freerouting failed")
    assert pcbnew.ImportSpecctraSES(b, SES), "SES import failed"
    stitch(b)
    for z in list(b.Zones()):
        b.Delete(z)
    for i, z in enumerate(CFG["zones"]):
        pour(b, i, z)
    pcbnew.SaveBoard(PCB, b)
    open(at(NAME + ".kicad_pro"), "wb").write(pro)      # saving must not change the net classes
    b = pcbnew.LoadBoard(PCB)                           # reload so the copper fill uses the project's clearances
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)
    open(at(NAME + ".kicad_pro"), "wb").write(pro)
    tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
    b.BuildConnectivity()
    ver = re.search(r"freerouting-([\d.]+)[.]jar", JAR)
    print(f"Freerouting {ver[1] if ver else ''}: {len(tr)} track pieces, {len(b.GetTracks()) - len(tr)} vias, "
          f"{sum(t.GetLength() for t in tr) / 1e6:.0f} mm, {b.GetConnectivity().GetUnconnectedCount(False)} unrouted, {time.time() - t0:.0f} s")


main()
