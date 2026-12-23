"""Writes the KiCad project, the DAC symbol library and the schematic from design.py."""
import copy, json, os, uuid
from design import PARTS
from sexp import parse, dump, q, kids

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
LIB = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
NS = uuid.UUID("6f1d9b0e-5a0c-4a53-9d5e-7061726153ab")
uid = lambda s: str(uuid.uuid5(NS, s))
ROOT = uid("root")
_libs = {}

DAC_PINS = [  # number, name, type, side, row      (TI SLASEL1D pin table, WQFN)
    (12, "~{CS}", "input", "L", 0), (13, "SCLK", "input", "L", 1), (14, "SDI", "input", "L", 2),
    (15, "SDO/~{ALARM}", "output", "L", 3), (1, "REF", "bidirectional", "L", 5),
    (16, "VIO", "power_in", "L", 7), (7, "VDD", "power_in", "L", 8), (6, "GND", "power_in", "L", 9),
    (17, "EP", "passive", "L", 10),
    (2, "OUT0", "output", "R", 0), (3, "OUT1", "output", "R", 1), (4, "OUT2", "output", "R", 2),
    (5, "OUT3", "output", "R", 3), (8, "OUT4", "output", "R", 4), (9, "OUT5", "output", "R", 5),
    (10, "OUT6", "output", "R", 6), (11, "OUT7", "output", "R", 7)]


def dac_symbol():
    eff = "(effects (font (size 1.27 1.27)))"
    s = f'(symbol "DAC80508MRTE" (exclude_from_sim no) (in_bom yes) (on_board yes)'
    for k, v, y in (("Reference", "U", 16.5), ("Value", "DAC80508MRTE", -16.5), ("Footprint", "", 0),
                    ("Datasheet", "https://www.ti.com/lit/ds/symlink/dac80508.pdf", 0),
                    ("Description", "8-channel 16-bit SPI DAC, 2.5 V reference, resets to mid-scale", 0)):
        hide = "" if k in ("Reference", "Value") else "(hide yes)"
        s += f'(property "{k}" "{v}" (at 0 {y} 0) {hide} {eff})'
    s += '(symbol "DAC80508MRTE_0_1" (rectangle (start -10.16 15.24) (end 10.16 -15.24) (stroke (width 0.254) (type default)) (fill (type background))))'
    s += '(symbol "DAC80508MRTE_1_1"'
    for n, name, typ, side, row in DAC_PINS:
        x, a = (-12.7, 0) if side == "L" else (12.7, 180)
        s += f'(pin {typ} line (at {x} {round(12.7 - 2.54 * row, 2)} {a}) (length 2.54) (name "{name}" {eff}) (number "{n}" {eff}))'
    return parse(s + "))")


def adapted(libid, name, passive):
    """Copy of a KiCad symbol with the named pins made passive, so ERC judges them correctly."""
    s = symbol(libid)
    s[1] = q(name)
    old = libid.split(":")[1]
    for sub in kids(s, "symbol"):
        sub[1] = q(sub[1].strip('"').replace(old, name, 1))
        for p in kids(sub, "pin"):
            if passive(kids(p, "name")[0][1].strip('"')):
                p[1] = "passive"
    for e in kids(s, "property"):
        if e[1] == '"Value"':
            e[2] = q(name)
    return s


def load(lib):
    if lib not in _libs:
        if lib == "paraSynth":
            d = {"DAC80508MRTE": dac_symbol(),
                 # current outputs, meant to be tied together (SSI2164 datasheet, figure 8)
                 "SSI2164": adapted("Audio:SSI2164", "SSI2164", lambda n: n.startswith("I_OUT")),
                 # analog switch terminals, which may connect to anything
                 "74HC4053": adapted("Analog_Switch:CD4053B", "74HC4053", lambda n: n in "A B C A0 A1 B0 B1 C0 C1".split())}
        else:
            d = {s[1].strip('"'): s for s in kids(parse(open(os.path.join(LIB, lib + ".kicad_sym"), encoding="utf8").read()), "symbol")}
        _libs[lib] = d
    return _libs[lib]


def symbol(libid):
    """Library symbol with any 'extends' parent merged in, named as the schematic needs it."""
    lib, name = libid.split(":")
    s = copy.deepcopy(load(lib)[name])
    ext = kids(s, "extends")
    if ext:
        base = copy.deepcopy(load(lib)[ext[0][1].strip('"')])
        own = {p[1]: p for p in kids(s, "property")}
        base = [own.pop(e[1], e) if isinstance(e, list) and e[0] == "property" else e for e in base]
        old = ext[0][1].strip('"')
        for e in kids(base, "symbol"):
            e[1] = q(e[1].strip('"').replace(old, name, 1))
        s = base
    s[1] = q(libid)
    return s


def pins_of(sym):
    """unit -> [(number, x, y, angle)]"""
    d = {}
    for sub in kids(sym, "symbol"):
        unit = int(sub[1].strip('"').rsplit("_", 2)[1])
        for p in kids(sub, "pin"):
            at = kids(p, "at")[0]
            d.setdefault(unit, []).append((kids(p, "number")[0][1].strip('"'), float(at[1]), float(at[2]), int(float(at[3]))))
    common = d.pop(0, [])
    if not d:
        d = {1: common}
        common = []
    for u in d:
        d[u] += common
    return d


items, used = [], {}
f = lambda v: f"{round(v, 3):g}"


def rot(px, py, a):
    """Library coordinates (y up) to sheet offsets (y down) for a symbol turned by a degrees."""
    x, y = {0: (px, py), 90: (-py, px), 180: (-px, -py), 270: (py, -px)}[a]
    return x, -y


def place(ref, unit, x, y, a=0, stub=2.54):
    p = PARTS[ref]
    sym = used.setdefault(p.sym, symbol(p.sym))
    bom = "no" if ref[0] == "H" or ref.startswith("TP") else "yes"
    s = f'(symbol (lib_id {q(p.sym)}) (at {f(x)} {f(y)} {a}) (unit {unit}) (exclude_from_sim no) (in_bom {bom}) (on_board yes) (dnp no) (uuid "{uid(ref + str(unit))}")'
    two = len(p.pins) == 2
    ys = [yy for u in pins_of(sym).values() for _, _, yy, _ in u] or [0]
    xs = [xx for u in pins_of(sym).values() for _, xx, _, _ in u] or [0]
    if two:
        rp, vp = (x, y - 2.2, ""), (x, y + 2.4, "")
    elif ref.startswith("TP") or ref[0] == "H":
        rp, vp = (x + 2.5, y - 3, "left"), (x + 2.5, y - 1, "left")
    elif p.value == "OPA1679":
        rp, vp = (x, y - 6.4, "left"), (x, y + 6.4, "left")
    else:
        top, bot = max(ys), min(ys)
        rp, vp = (x + max(xs) - 1, y - top - 4.6, "left"), (x + max(xs) - 1, y - top - 2.4, "left")
    ang = 90 if a in (90, 270) else 0
    for k, v, (tx, ty, j), hide in (("Reference", ref, rp, ""), ("Value", p.value, vp, ""),
                                    ("Footprint", p.fp, (x, y, "left"), "(hide yes)"),
                                    ("Datasheet", "", (x, y, "left"), "(hide yes)"),
                                    ("MPN", p.mpn, (x, y, "left"), "(hide yes)")):
        s += f'(property "{k}" {q(v)} (at {f(tx)} {f(ty)} {ang}) {hide} (effects (font (size 1.27 1.27)) {f"(justify {j})" if j else ""}))'
    pins = pins_of(sym).get(unit, [])
    for n, *_ in pins:
        s += f'(pin "{n}" (uuid "{uid(ref + str(unit) + "p" + n)}"))'
    s += f'(instances (project "voice-card" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))'
    items.append(s)
    for n, px, py, pa in pins:
        ox, oy = rot(px, py, a)
        X, Y = x + ox, y + oy
        net = p.pins.get(n)
        if net is None:
            items.append(f'(no_connect (at {f(X)} {f(Y)}) (uuid "{uid(ref + "nc" + n)}"))')
            continue
        dx, dy = rot(*{0: (-1, 0), 180: (1, 0), 90: (0, -1), 270: (0, 1)}[pa], a)
        ex, ey = X + dx * stub, Y + dy * stub
        items.append(f'(wire (pts (xy {f(X)} {f(Y)}) (xy {f(ex)} {f(ey)})) (stroke (width 0) (type default)) (uuid "{uid(ref + "w" + n)}"))')
        la, j = {(1, 0): (0, "left"), (-1, 0): (180, "right"), (0, -1): (90, "left"), (0, 1): (270, "right")}[(round(dx), round(dy))]
        items.append(f'(label {q(net)} (at {f(ex)} {f(ey)} {la}) (effects (font (size 1.27 1.27)) (justify {j} bottom)) (uuid "{uid(ref + "l" + n)}"))')


def text(s, x, y, size=3):
    items.append(f'(text {q(s)} (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {size} {size}) (bold yes)) (justify left)) (uuid "{uid("t" + s)}"))')


def box(x, y, w, h):
    items.append(f'(rectangle (start {f(x)} {f(y)}) (end {f(x + w)} {f(y + h)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{uid(f"b{x},{y}")}"))')


G = 2.54
snap = lambda v: round(v / G) * G
BLOCKS = [  # name, note, x, y, width, height
    ("Connectors", "Ribbon cables to the audio and digital boards", 10, 14, 150, 88),
    ("Power", "Bead-filtered +-12 V; local clean 5 V", 10, 106, 150, 88),
    ("Receivers", "Differential codec outputs to single-ended; U4 also serves filter 1", 10, 198, 150, 118),
    ("Filter 1", "SSI2144 4-pole low-pass", 164, 14, 205, 130),
    ("Filter 2", "SSI2164 3-pole multimode, SSI2164 datasheet figure 12", 164, 148, 205, 262),
    ("Mode switches", "Current steering: every switch pin stays near 0 V", 373, 14, 210, 106),
    ("Output VCAs", "Each filter to left and right, plus the return to the codec", 373, 124, 210, 146),
    ("Control", "8 control voltages, switch register, calibration memory, temperature", 373, 274, 210, 136),
    ("Decoupling", "One 100 nF per supply pin", 10, 320, 150, 90),
    ("Test points", "", 588, 14, 60, 300), ("Mounting", "", 588, 318, 60, 44)]


def build():
    done = set()
    for name, note, bx, by, bw, bh in BLOCKS:
        box(bx, by, bw, bh)
        text(name, bx + 2, by + 4)
        if note:
            text(note, bx + 2, by + 8.5, 1.5)
        ps = [p for p in PARTS.values() if p.block == name]
        big = [p for p in ps if p.ref[0] in "UJ"]
        small = [p for p in ps if p.ref[0] not in "UJ"]
        x, y = bx + 24, by + 14
        row = 0
        for p in big:
            sym = used.setdefault(p.sym, symbol(p.sym))
            for unit, pl in sorted(pins_of(sym).items()):
                xs, ys = [i[1] for i in pl], [i[2] for i in pl]
                w = max(xs) - min(xs) + 32
                h = max(ys) - min(ys) + 14
                if x + w - 20 > bx + bw:
                    x, y, row = bx + 24, y + row, 0
                place(p.ref, unit, snap(x - min(xs)), snap(y + max(ys) + 6))
                x, row = x + w, max(row, h)
        y0 = y + row + (5 if big else 2)
        cols = max(1, int(bw // 50))
        for i, p in enumerate(small):
            cx, cy = bx + 25 + (i % cols) * 50, y0 + (i // cols) * 7.62
            if p.ref.startswith("TP") or p.ref[0] == "H":
                cx, cy = bx + 18, by + 18 + i * (12.7 if p.ref[0] == "T" else 7.62)
                place(p.ref, 1, snap(cx), snap(cy))
            else:
                place(p.ref, 1, snap(cx), snap(cy), 0 if p.ref[0] == "D" else 90)
            if cy > by + bh - 2:
                print("block too short:", name, p.ref, round(cy - by - bh, 1))
        done |= {p.ref for p in ps}
    assert done == set(PARTS), set(PARTS) - done
    # rails that enter through connectors or beads need a flag to tell ERC they are powered
    for i, net in enumerate(("GND", "+12V", "-12V", "+3V3")):
        x, y = snap(40 + i * 28), snap(184)
        used.setdefault("power:PWR_FLAG", symbol("power:PWR_FLAG"))
        items.append(f'(symbol (lib_id "power:PWR_FLAG") (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "{uid("flag" + net)}")'
                     f'(property "Reference" "#FLG0{i + 1}" (at {f(x)} {f(y)} 0) (hide yes) (effects (font (size 1.27 1.27))))'
                     f'(property "Value" "PWR_FLAG" (at {f(x)} {f(y - 4)} 0) (effects (font (size 1 1))))'
                     f'(property "Footprint" "" (at {f(x)} {f(y)} 0) (hide yes) (effects (font (size 1.27 1.27))))'
                     f'(property "Datasheet" "" (at {f(x)} {f(y)} 0) (hide yes) (effects (font (size 1.27 1.27))))'
                     f'(pin "1" (uuid "{uid("flagp" + net)}")) (instances (project "voice-card" (path "/{ROOT}" (reference "#FLG0{i + 1}") (unit 1)))))')
        items.append(f'(wire (pts (xy {f(x)} {f(y)}) (xy {f(x)} {f(y + G)})) (stroke (width 0) (type default)) (uuid "{uid("flagw" + net)}"))')
        items.append(f'(label {q(net)} (at {f(x)} {f(y + G)} 270) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid "{uid("flagl" + net)}"))')
    head = (f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "User" 660 462)'
            '(title_block (title "paraSynth voice card") (date "2026-12-23") (rev "A") (comment 1 "Generated from gen/design.py; edit that file, not this one"))')
    body = "(lib_symbols " + " ".join(dump(s) for s in used.values()) + ")" + "\n".join(items)
    sch = parse(head + body + '(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    open(os.path.join(OUT, "voice-card.kicad_sch"), "w", encoding="utf8", newline="\n").write(dump(sch) + "\n")
    lib = ["kicad_symbol_lib", ["version", "20241209"], ["generator", '"paraSynth"'], *load("paraSynth").values()]
    open(os.path.join(OUT, "paraSynth.kicad_sym"), "w", encoding="utf8", newline="\n").write(dump(lib) + "\n")
    open(os.path.join(OUT, "sym-lib-table"), "w", newline="\n").write(
        '(sym_lib_table (version 7)\n  (lib (name "paraSynth")(type "KiCad")(uri "${KIPRJMOD}/paraSynth.kicad_sym")(options "")(descr "paraSynth parts"))\n)\n')
    pro = os.path.join(OUT, "voice-card.kicad_pro")
    if not os.path.exists(pro):
        json.dump({"meta": {"filename": "voice-card.kicad_pro", "version": 3}}, open(pro, "w"), indent=2)


if __name__ == "__main__":
    build()
