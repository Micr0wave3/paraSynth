"""3D models for parts KiCad 10 has none for, and the links from the boards to them.
  python -X utf8 lib/models.py            writes the STEP files and links every board and footprint
  python -X utf8 lib/models.py <board>    only links that board (make.py does this before it renders)
Shapes are simplified. Outlines and pins follow the footprints and makers' drawings; heights not on those are approximate, so
do not take clearances from them: mechanical/dimensions.py holds the checked sizes.
Coordinates: origin at the footprint's origin, x right, y towards the rear of the footprint (KiCad's y turned over), z up from the board, mm."""
import glob, math, os, re, sys
HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(HW, "lib", "paraSynth.3dshapes")
OWN, KI = "${KIPRJMOD}/../lib/paraSynth.3dshapes/", "${KICAD10_3DMODEL_DIR}/"

BLACK, DARK, GREY, METAL, GOLD, WHITE = (.06, .06, .07), (.13, .13, .14), (.27, .27, .29), (.50, .50, .52), (.85, .68, .30), (.92, .92, .90)
GREEN, RED, GLASS, BONE = (.05, .30, .16), (.55, .10, .08), (.02, .03, .06), (.80, .76, .62)


# ---------------------------------------------------------------- solids: (vertices, faces as lists of loops, colour)
def prism(outline, lo, hi, colour, axis="z", *holes):
    """An outline (counter-clockwise, in the two other axes) pulled from lo to hi. For axis y the outline is (x, z), for x it is (y, z)."""
    place = {"z": lambda u, v, w: (u, v, w), "x": lambda u, v, w: (w, u, v), "y": lambda u, v, w: (u, w, v)}[axis]
    loops = [outline] + [h[::-1] for h in holes]
    verts, faces, low, high = [], [], [], []
    for loop in loops:
        n, k = len(loop), len(verts)
        verts += [place(u, v, w) for w in (lo, hi) for u, v in loop]
        low.append([k + i for i in range(n)][::-1]); high.append([k + n + i for i in range(n)])
        faces += [[[k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i]] for i in range(n)]
    faces += [low, high]
    if axis == "y":                                      # this placement is a mirror image, so turn every face round
        faces = [[l[::-1] for l in f] for f in faces]
    return verts, faces, colour


def box(x0, y0, z0, x1, y1, z1, colour):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, colour)


def ring(cu, cv, r, n=36, flat=None):
    """Circle as a polygon; flat cuts it off at that distance on the +v side (D-shaft)."""
    p = [(cu + r * math.cos(2 * math.pi * i / n), cv + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    if flat is not None:
        a = math.asin(flat / r)
        p = [(cu + r * math.cos(t), cv + r * math.sin(t)) for t in [math.pi - a + (math.pi + 2 * a) * i / (n - 1) for i in range(n)]]
    return p


def cyl(cu, cv, r, lo, hi, colour, axis="z", hole=None, flat=None):
    return prism(ring(cu, cv, r, flat=flat), lo, hi, colour, axis, *([ring(cu, cv, hole)] if hole else []))


# ---------------------------------------------------------------- STEP file
def step(name, solids):
    L = []
    def e(s):
        L.append(f"#{len(L) + 1}={s};")
        return f"#{len(L)}"
    f = lambda v: f"{v:.5f}".rstrip("0") if "." in f"{v:.5f}" else f"{v:.5f}"
    pt = lambda p: e(f"CARTESIAN_POINT('',({','.join(f(c) for c in p)}))")
    way = lambda d: e(f"DIRECTION('',({','.join(f(c) for c in d)}))")
    ctx = e("APPLICATION_CONTEXT('automotive_design')")
    e(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{ctx})")
    prod = e(f"PRODUCT('{name}','{name}','',({e(f'PRODUCT_CONTEXT(' + repr('') + f',{ctx},' + repr('mechanical') + ')')}))")
    e(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({prod}))")
    form = e(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    defn = e(f"PRODUCT_DEFINITION('design','',{form},{e(f'PRODUCT_DEFINITION_CONTEXT(' + repr('part definition') + f',{ctx},' + repr('design') + ')')})")
    shape = e(f"PRODUCT_DEFINITION_SHAPE('','',{defn})")
    mm, rad, sr = e("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))"), e("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))"), e("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    unc = e(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),{mm},'distance_accuracy_value','')")
    geo = e(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc}))GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr}))REPRESENTATION_CONTEXT('',''))")
    items = [e(f"AXIS2_PLACEMENT_3D('',{pt((0, 0, 0))},{way((0, 0, 1))},{way((1, 0, 0))})")]
    styled = []
    for verts, faces, colour in solids:
        P = [pt(v) for v in verts]
        V = [e(f"VERTEX_POINT('',{p})") for p in P]
        E = {}
        def edge(a, b):
            if (b, a) in E:
                return e(f"ORIENTED_EDGE('',*,*,{E[b, a]},.F.)")
            assert (a, b) not in E, "face the wrong way round"
            d = [q - p for p, q in zip(verts[a], verts[b])]; n = math.dist(verts[a], verts[b])
            line = e(f"LINE('',{P[a]},{e(f'VECTOR(' + repr('') + ',' + way([c / n for c in d]) + ',1.)')})")
            E[a, b] = e(f"EDGE_CURVE('',{V[a]},{V[b]},{line},.T.)")
            return e(f"ORIENTED_EDGE('',*,*,{E[a, b]},.T.)")
        F = []
        for loops in faces:
            q = [verts[i] for i in loops[0]]
            n = [sum((q[i][(k + 1) % 3] - q[(i + 1) % len(q)][(k + 1) % 3]) * (q[i][(k + 2) % 3] + q[(i + 1) % len(q)][(k + 2) % 3]) for i in range(len(q))) for k in range(3)]
            m = math.hypot(*n); n = [c / m for c in n]
            d = [b - a for a, b in zip(q[0], q[1])]; m = math.hypot(*d); d = [c / m for c in d]
            bounds = [e(f"FACE_{'OUTER_' if i == 0 else ''}BOUND('',{e('EDGE_LOOP(' + repr('') + ',(' + ','.join([edge(a, b) for a, b in zip(l, l[1:] + l[:1])]) + '))')},.T.)") for i, l in enumerate(loops)]
            plane = e(f"PLANE('',{e(f'AXIS2_PLACEMENT_3D(' + repr('') + f',{pt(q[0])},{way(n)},{way(d)})')})")
            F.append(e(f"ADVANCED_FACE('',({','.join(bounds)}),{plane},.T.)"))
        body = e(f"MANIFOLD_SOLID_BREP('',{e('CLOSED_SHELL(' + repr('') + ',(' + ','.join(F) + '))')})")
        items.append(body)
        rgb = e(f"COLOUR_RGB('',{f(colour[0])},{f(colour[1])},{f(colour[2])})")
        fill = e(f"SURFACE_STYLE_FILL_AREA({e(f'FILL_AREA_STYLE(' + repr('') + ',(' + e(f'FILL_AREA_STYLE_COLOUR(' + repr('') + f',{rgb})') + '))')})")
        side = e(f"SURFACE_STYLE_USAGE(.BOTH.,{e(f'SURFACE_SIDE_STYLE(' + repr('') + f',({fill}))')})")
        styled.append(e(f"STYLED_ITEM('color',({e(f'PRESENTATION_STYLE_ASSIGNMENT(({side}))')}),{body})"))
    rep = e(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',({','.join(items)}),{geo})")
    e(f"SHAPE_DEFINITION_REPRESENTATION({shape},{rep})")
    e(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(styled)}),{geo})")
    head = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('simplified model for board pictures'),'2;1');\n"
            f"FILE_NAME('{name}.step','2026-12-23T00:00:00',(''),(''),'','lib/models.py','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN {{ 1 0 10303 214 1 1 1 1 }}'));\nENDSEC;\nDATA;\n")
    open(os.path.join(OUT, name + ".step"), "w", encoding="ascii", newline="\n").write(head + "\n".join(L) + "\nENDSEC;\nEND-ISO-10303-21;\n")


# ---------------------------------------------------------------- the parts
def pins(at, r=.45, colour=METAL, top=.5):
    return [cyl(x, y, r, -3, top, colour) for x, y in at]


def jack(contacts):                                      # Neutrik NRJ-HF: axis 6.5 above the board, shoulder at x = 16.95
    y = -5.785
    return [box(-7.35, -13.66, 0, 16.95, 2.09, 13.2, BLACK), box(-6.6, -12.9, 13.2, 12.5, 1.3, 13.5, DARK),
            cyl(y, 6.6, 5.6, 16.95, 25.85, METAL, "x", hole=3.3), cyl(y, 6.6, 6.6, 16.95, 18.0, METAL, "x", hole=3.3), cyl(y, 6.6, 3.3, 16.95, 17.2, BLACK, "x")] + pins(contacts)


def qfn80():
    s = [box(-5, -5, .02, 5, 5, .85, DARK), box(-1.7, -1.7, 0, 1.7, 1.7, .02, METAL), cyl(-4.2, 4.2, .25, .85, .86, GREY)]
    for i in range(20):
        t = -3.8 + .4 * i
        for q in (box(-5.02, t - .1, 0, -4.6, t + .1, .2, METAL), box(4.6, t - .1, 0, 5.02, t + .1, .2, METAL), box(t - .1, -5.02, 0, t + .1, -4.6, .2, METAL), box(t - .1, 4.6, 0, t + .1, 5.02, .2, METAL)):
            s.append(q)
    return s


def pot():                                               # Alps RK09K, 20 mm D-shaft
    return [box(1, -7.4, .3, 13, 2.4, 5.6, DARK), box(1, -7.4, 5.6, 13, 2.4, 6.4, METAL), box(6, 2.4, -2.5, 8, 2.8, 6.4, METAL), box(6, -7.8, -2.5, 8, -7.4, 6.4, METAL),
            cyl(7.5, -2.5, 3.5, 6.4, 7.6, METAL), cyl(7.5, -2.5, 3, 7.6, 13, GREY), cyl(7.5, -2.5, 3, 13, 20, GREY, flat=1.5)] + pins([(0, 0), (0, -2.5), (0, -5)]) + [box(-.3, -y - .4, .3, 1, -y + .4, .6, METAL) for y in (0, 2.5, 5)]


def encoder():                                           # Alps EC11E with push switch, 20 mm high
    return [box(1.5, -8.3, .2, 13.5, 3.3, 4.6, DARK), box(1.5, -8.3, 4.6, 13.5, 3.3, 6.5, METAL), box(6.5, 3.3, -2.5, 8.5, 3.6, 5.5, METAL), box(6.5, -8.6, -2.5, 8.5, -8.3, 5.5, METAL),
            cyl(7.5, -2.5, 3.5, 6.5, 11.5, METAL), cyl(7.5, -2.5, 3, 11.5, 13, GREY), cyl(7.5, -2.5, 3, 13, 20, GREY, flat=1.5)] + pins([(0, 0), (0, -2.5), (0, -5), (14.5, 0), (14.5, -5)])


def din5():                                              # CUI SDS-50J: face at y = 0 looking to the rear, axis 10 above the board
    holes = [(5 * math.cos(math.radians(a)), 10 + 5 * math.sin(math.radians(a))) for a in (0, 45, 90, 135, 180)]
    sq = [(-10, 0), (10, 0), (10, 20), (-10, 20)]
    return [prism(sq, -15.8, -8, BLACK, "y"), prism(sq, -8, 0, BLACK, "y", ring(0, 10, 7.6)), cyl(0, 10, 7.55, -8, -.3, METAL, "y", hole=7), cyl(0, 10, 6.9, -8, -2, DARK, "y")] + \
           [cyl(x, z, .9, -2, -1.9, GOLD, "y") for x, z in holes] + pins([(-7.5, -12.5), (0, -12.5), (7.5, -12.5), (-5, -15), (5, -15), (-2.5, -2.5), (2.5, -2.5)])


def barrel():                                            # CUI PJ-102AH: the plug enters from -y
    return [box(-4.5, -10.2, 0, 4.5, .7, 6, BLACK), cyl(0, 6.2, 4.4, -10.2, .7, BLACK, "y"), prism([(-4.5, 0), (4.5, 0), (4.5, 11), (-4.5, 11)], -13.7, -10.2, BLACK, "y", ring(0, 5.5, 3.2)),
            cyl(0, 5.5, 3.2, -10.3, -10.2, METAL, "y"), cyl(0, 5.5, 1, -13, -10.3, METAL, "y")] + pins([(0, 0), (0, -6), (4.7, -3)], .6)


def screen():                                            # MSP2807 module standing on the 14-pin header; pin 1 is the origin and the header runs to -y
    holes = [(x, y) for x in (4.92, 81) for y in (5.49, -38.51)]            # two of them sit over holes in the board
    s = [prism([(-2, -41.51), (84, -41.51), (84, 8.49), (-2, 8.49)], 2.6, 4.2, RED, "z", *[ring(x, y, 1.6) for x, y in holes]), box(12.8, -41.51, 4.2, 79.0, 8.49, 7.6, WHITE), box(16, -38.7, 7.6, 75.8, 5.7, 7.9, GLASS)]
    return s + [cyl(0, -2.54 * i, .8, 4.2, 4.5, METAL) for i in range(14)] + [cyl(x, y, 2.4, 4.2, 4.25, GOLD, hole=1.6) for x, y in holes]


PARTS = {
    "Jack_6.35mm_Neutrik_NRJ6HF": lambda: jack([(x, y) for x in (0, 6.35, 12.7) for y in (0, -11.43)]),
    "Jack_6.35mm_Neutrik_NRJ4HF": lambda: jack([(x, y) for x in (0, 12.7) for y in (0, -11.43)]),
    "DIN5_CUI_SDS-50J": din5, "BarrelJack_CUI_PJ-102AH": barrel, "Potentiometer_Alps_RK09K_D20": pot, "RotaryEncoder_Alps_EC11E_H20": encoder,
    "QFN-80_10x10mm_P0.4mm": qfn80, "Screen_MSP2807": screen,
    "Oscillator_ASE_3.2x2.5mm": lambda: [box(-1.6, -1.25, 0, 1.6, 1.25, .75, BONE), box(-1.4, -1.05, .75, 1.4, 1.05, 1.0, METAL), cyl(-1.0, -.65, .15, 1.0, 1.01, DARK)],
    "Fuse_2920": lambda: [box(-3.0, -2.55, .05, 3.0, 2.55, 1.2, GREEN), box(-3.68, -2.55, 0, -3.0, 2.55, 1.25, METAL), box(3.0, -2.55, 0, 3.68, 2.55, 1.25, METAL)],
}
# footprint name: its model
LINK = {"NRJ6HF": OWN + "Jack_6.35mm_Neutrik_NRJ6HF", "NRJ4HF": OWN + "Jack_6.35mm_Neutrik_NRJ4HF", "DIN5_SDS-50J": OWN + "DIN5_CUI_SDS-50J", "PJ-102AH": OWN + "BarrelJack_CUI_PJ-102AH",
        "Potentiometer_Alps_RK09K_Single_Vertical": OWN + "Potentiometer_Alps_RK09K_D20", "EC11E_Switch_TightCourtyard": OWN + "RotaryEncoder_Alps_EC11E_H20",
        "QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm": OWN + "QFN-80_10x10mm_P0.4mm", "Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm": OWN + "Oscillator_ASE_3.2x2.5mm", "Fuse_2920_7451Metric": OWN + "Fuse_2920",
        # the library links these three to files that do not exist; same package under another name
        "Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm_ThermalVias": KI + "Package_SO.3dshapes/HTSOP-8-1EP_3.9x4.9mm_P1.27mm", "LED_SK6812MINI_PLCC4_3.5x3.5mm_P1.75mm": KI + "LED_SMD.3dshapes/LED_WS2812B-Mini_PLCC4_3.5x3.5mm",
        "Texas_RTE0016D_WQFN-16-1EP_3x3mm_P0.5mm_EP0.8x0.8mm": KI + "Package_DFN_QFN.3dshapes/WQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm"}
EXTRA = {("screen-board", "J3"): OWN + "Screen_MSP2807"}      # sits on the part's own model


def model(path, tab):
    zero, one = "(xyz 0 0 0)", "(xyz 1 1 1)"
    return "".join(tab + s + "\n" for s in (f'(model "{path}.step"', f"\t(offset\n{tab}\t\t{zero}\n{tab}\t)", f"\t(scale\n{tab}\t\t{one}\n{tab}\t)", f"\t(rotate\n{tab}\t\t{zero}\n{tab}\t)", ")"))


def relink(path, board=None):
    """Changes only the model entries in the file, so nothing about the copper can move."""
    text = open(path, encoding="utf8", newline="").read()
    tab = "\t" if board else ""
    parts = re.split(rf'(?m)^(?={tab}\(footprint ")', text)
    n = 0
    for i, p in enumerate(parts):
        m = re.match(rf'{tab}\(footprint "([^"]+)"', p)
        if not m:
            continue
        close = re.search(rf"(?m)^{tab}\)\r?$", p).start()
        body, rest = p[:close], p[close:]
        ref = re.search(r'\(property "Reference" "([^"]+)"', body)
        want = [LINK[k] for k in [m[1].split(":")[-1]] if k in LINK]
        extra = [EXTRA[k] for k in [(board, ref and ref[1])] if k in EXTRA]
        if want:
            body = re.sub(rf'(?ms)^{tab}\t\(model ".*?^{tab}\t\)\r?\n', "", body)
        for w in want + [x for x in extra if x not in body]:
            body += model(w, tab + "\t"); n += 1
        parts[i] = body + rest
    new = "".join(parts)
    if "\r\n" in text:
        new = re.sub(r"(?<!\r)\n", "\r\n", new)
    if new != text:
        open(path, "w", encoding="utf8", newline="").write(new)
    return n


if len(sys.argv) > 1 and __name__ == "__main__":
    print(sys.argv[1] + f": {relink(os.path.join(HW, sys.argv[1], sys.argv[1] + '.kicad_pcb'), sys.argv[1])} parts linked to 3D models")
elif __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, make in PARTS.items():
        step(name, make())
    for f in sorted(glob.glob(os.path.join(HW, "*", "*.kicad_pcb"))):
        b = os.path.basename(os.path.dirname(f))
        print(f"{b}: {relink(f, b)} parts linked")
    for f in glob.glob(os.path.join(HW, "lib", "paraSynth.pretty", "*.kicad_mod")):
        relink(f)
