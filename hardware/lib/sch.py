"""Writes the KiCad project, our symbol library and the schematic for one board."""
import json, os, sys, uuid
from load import *
from sexp import parse, dump, q, kids
from symbols import symbol, pins_of, OWN

NS = uuid.uuid5(uuid.UUID("6f1d9b0e-5a0c-4a53-9d5e-7061726153ab"), NAME)
uid = lambda s: str(uuid.uuid5(NS, s))
SHEET = uid("root")
items, used = [], {}
f = lambda v: f"{round(v, 3):g}"
G = 2.54
snap = lambda v: round(v / G) * G
BW, GAP = 205, 4


def rot(px, py, a):
    x, y = {0: (px, py), 90: (-py, px), 180: (-px, -py), 270: (py, -px)}[a]
    return x, -y


def sym_of(p):
    return used.setdefault(p.sym, symbol(p.sym))


def place(ref, unit, x, y, a=0, stub=G):
    p = PARTS[ref]
    sym = sym_of(p)
    bom = "no" if ref[0] == "H" or ref.startswith(("TP", "JP")) else "yes"
    s = f'(symbol (lib_id {q(p.sym)}) (at {f(x)} {f(y)} {a}) (unit {unit}) (exclude_from_sim no) (in_bom {bom}) (on_board yes) (dnp no) (uuid "{uid(ref + str(unit))}")'
    pins = pins_of(sym).get(unit, [])
    ys, xs = [i[2] for i in pins] or [0], [i[1] for i in pins] or [0]
    if len(pins_of(sym)) == 1 and len(pins) == 2:
        rp, vp = (x, y - 2.2, ""), (x, y + 2.4, "")
    elif len(pins) < 2:
        rp, vp = (x + 2.5, y - 3, "left"), (x + 2.5, y - 1, "left")
    elif p.sym.startswith("Amplifier_Operational"):
        rp, vp = (x, y - 6.4, "left"), (x, y + 6.4, "left")
    else:
        rp, vp = (x + max(xs) - 1, y - max(ys) - 4.6, "left"), (x + max(xs) - 1, y - max(ys) - 2.4, "left")
    ang = 90 if a in (90, 270) else 0
    for k, v, (tx, ty, j), hide in (("Reference", ref, rp, ""), ("Value", p.value, vp, ""), ("Footprint", p.fp, (x, y, "left"), "(hide yes)"),
                                    ("Datasheet", "", (x, y, "left"), "(hide yes)"), ("MPN", p.mpn, (x, y, "left"), "(hide yes)")):
        s += f'(property "{k}" {q(v)} (at {f(tx)} {f(ty)} {ang}) {hide} (effects (font (size 1.27 1.27)) {f"(justify {j})" if j else ""}))'
    for n, *_ in pins:
        s += f'(pin "{n}" (uuid "{uid(ref + str(unit) + "p" + n)}"))'
    items.append(s + f'(instances (project "{NAME}" (path "/{SHEET}" (reference "{ref}") (unit {unit})))))')
    spots = set()
    for n, px, py, pa in pins:
        ox, oy = rot(px, py, a)
        X, Y = x + ox, y + oy
        if (f(X), f(Y)) in spots:                      # stacked pins share one wire
            continue
        spots.add((f(X), f(Y)))
        net = p.pins.get(n)
        if net is None:
            items.append(f'(no_connect (at {f(X)} {f(Y)}) (uuid "{uid(ref + "nc" + n)}"))')
            continue
        dx, dy = rot(*{0: (-1, 0), 180: (1, 0), 90: (0, -1), 270: (0, 1)}[pa], a)
        ex, ey = X + dx * stub, Y + dy * stub
        items.append(f'(wire (pts (xy {f(X)} {f(Y)}) (xy {f(ex)} {f(ey)})) (stroke (width 0) (type default)) (uuid "{uid(ref + "w" + n)}"))')
        la, j = {(1, 0): (0, "left"), (-1, 0): (180, "right"), (0, -1): (90, "left"), (0, 1): (270, "right")}[(round(dx), round(dy))]
        items.append(f'(label {q(net)} (at {f(ex)} {f(ey)} {la}) (effects (font (size 1.27 1.27)) (justify {j} bottom)) (uuid "{uid(ref + "l" + n)}"))')


def text(s, x, y, size=3.0):
    items.append(f'(text {q(s)} (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {size} {size}) (bold yes)) (justify left)) (uuid "{uid(f"t{s}{x},{y}")}"))')


def flow(name, bx, by, emit):
    """Lays a block's parts out in rows; returns the height used."""
    ps = [p for p in PARTS.values() if p.block == name]
    small = [p for p in ps if len(pins_of(sym_of(p))) == 1 and len(pins_of(sym_of(p))[1]) == 2 and p.ref[0] not in "UJ"]
    dots = [p for p in ps if len(p.pins) < 2 and p not in small]
    big = [p for p in ps if p not in small and p not in dots]
    x, y, row = bx + 24, by + 14, 0
    for p in big:
        for unit, pl in sorted(pins_of(sym_of(p)).items()):
            xs, ys = [i[1] for i in pl], [i[2] for i in pl]
            w, h = max(xs) - min(xs) + 38, max(ys) - min(ys) + 14
            if x + w - 20 > bx + BW and x > bx + 24:
                x, y, row = bx + 24, y + row, 0
            if emit:
                place(p.ref, unit, snap(x - min(xs)), snap(y + max(ys) + 6))
            x, row = x + w, max(row, h)
    y += row + (5 if big else 2)
    for i, p in enumerate(small):
        if emit:
            place(p.ref, 1, snap(bx + 25 + i % 4 * 50), snap(y + i // 4 * 7.62), 0 if len({i[2] for i in pins_of(sym_of(p))[1]}) == 1 else 90)
    y += -(-len(small) // 4) * 7.62
    for i, p in enumerate(dots):
        if emit:
            place(p.ref, 1, snap(bx + 18 + i % 6 * 32), snap(y + 4 + i // 6 * 10))
    return y + -(-len(dots) // 6) * 10 + 4 - by


def build():
    names = [n for n, _ in CFG["blocks"]]
    assert {p.block for p in PARTS.values()} <= set(names), {p.block for p in PARTS.values()} - set(names)
    size = {n: flow(n, 0, 0, False) for n in names}
    size["Power flags"] = 34
    blocks = CFG["blocks"] + [("Power flags", "Tell the rule checker these nets are powered")]
    cols = max(1, round((sum(size.values()) * 1.35 / BW) ** 0.5))
    ends = [14.0] * cols
    for n, note in blocks:
        c = ends.index(min(ends))
        bx, by, h = 10 + c * (BW + GAP), ends[c], size[n]
        ends[c] += h + GAP
        items.append(f'(rectangle (start {f(bx)} {f(by)}) (end {f(bx + BW)} {f(by + h)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{uid("b" + n)}"))')
        text(n, bx + 2, by + 4)
        if note:
            text(note, bx + 2, by + 8.5, 1.5)
        if n != "Power flags":
            flow(n, bx, by, True)
            continue
        used["power:PWR_FLAG"] = symbol("power:PWR_FLAG")
        for i, net in enumerate(CFG["flags"]):
            x, y = snap(bx + 18 + i * 22), snap(by + 20)
            r = f"#FLG{i + 1:02d}"
            s = f'(symbol (lib_id "power:PWR_FLAG") (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "{uid("flag" + net)}")'
            for k, v, h2 in (("Reference", r, 1), ("Value", "PWR_FLAG", 0), ("Footprint", "", 1), ("Datasheet", "", 1)):
                s += f'(property "{k}" "{v}" (at {f(x)} {f(y - 4)} 0) {"(hide yes)" if h2 else ""} (effects (font (size 1 1))))'
            items.append(s + f'(pin "1" (uuid "{uid("flagp" + net)}")) (instances (project "{NAME}" (path "/{SHEET}" (reference "{r}") (unit 1)))))')
            items.append(f'(wire (pts (xy {f(x)} {f(y)}) (xy {f(x)} {f(y + G)})) (stroke (width 0) (type default)) (uuid "{uid("flagw" + net)}"))')
            items.append(f'(label {q(net)} (at {f(x)} {f(y + G)} 270) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid "{uid("flagl" + net)}"))')
    pw, ph = 20 + cols * (BW + GAP), max(ends) + 45
    head = (f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{SHEET}") (paper "User" {f(pw)} {f(ph)})'
            f'(title_block (title {q("paraSynth " + CFG["title"])}) (date "2026-12-23") (rev "A") (comment 1 "Generated from gen/design.py; edit that file, not this one"))')
    body = "(lib_symbols " + " ".join(dump(s) for s in used.values()) + ")" + "\n".join(items)
    s = parse(head + body + '(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    open(at(NAME + ".kicad_sch"), "w", encoding="utf8", newline="\n").write(dump(s) + "\n")
    lib = ["kicad_symbol_lib", ["version", "20241209"], ["generator", '"paraSynth"'], *[s for k, s in OWN.items() if "paraSynth:" + k in used]]
    open(at("paraSynth.kicad_sym"), "w", encoding="utf8", newline="\n").write(dump(lib) + "\n")
    open(at("sym-lib-table"), "w", newline="\n").write(
        '(sym_lib_table (version 7)\n  (lib (name "paraSynth")(type "KiCad")(uri "${KIPRJMOD}/paraSynth.kicad_sym")(options "")(descr "paraSynth parts"))\n)\n')
    if os.path.isdir(footprint_path("paraSynth")) and any(p.fp.startswith("paraSynth:") for p in PARTS.values()):
        open(at("fp-lib-table"), "w", newline="\n").write(
            '(fp_lib_table (version 7)\n  (lib (name "paraSynth")(type "KiCad")(uri "${KIPRJMOD}/../lib/paraSynth.pretty")(options "")(descr "paraSynth footprints"))\n)\n')
    if not os.path.exists(at(NAME + ".kicad_pro")):
        json.dump({"meta": {"filename": NAME + ".kicad_pro", "version": 3}}, open(at(NAME + ".kicad_pro"), "w"), indent=2)


if __name__ == "__main__":
    build()
    print("schematic written:", len(PARTS), "parts,", len(nets()), "nets")
