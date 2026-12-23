"""Symbols: KiCad's own, plus ours written from the manufacturers' pin tables."""
import copy, os
from sexp import parse, q, kids
LIB = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
EFF = "(effects (font (size 1.27 1.27)))"
_libs, OWN = {}, {}


def make(name, pins, desc="", sheet="", w=10.16):
    """pins: [(number, name, type, side L/R)], drawn top to bottom in order; None leaves a gap."""
    L, R = [[p for p in pins if p is None or p[3] == s] for s in "LR"]
    trim = lambda v: v[next((i for i, p in enumerate(v) if p), 0):]
    L, R = trim(L), trim(R)
    n = max(len(L), len(R))
    top = round((n // 2 + 1) * 2.54, 2)
    bot = round(top - (n + 1) * 2.54, 2)
    s = f'(symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)'
    for k, v, y in (("Reference", "U", top + 1.3), ("Value", name, bot - 1.3), ("Footprint", "", 0), ("Datasheet", sheet, 0), ("Description", desc, 0)):
        s += f'(property "{k}" {q(v)} (at 0 {round(y, 2)} 0) {"" if k in ("Reference", "Value") else "(hide yes)"} {EFF})'
    s += f'(symbol "{name}_0_1" (rectangle (start {-w} {top}) (end {w} {bot}) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "{name}_1_1"'
    for side, col in (("L", L), ("R", R)):
        for i, p in enumerate(col):
            if p:
                x, a = (-w - 2.54, 0) if side == "L" else (w + 2.54, 180)
                s += f'(pin {p[2]} line (at {round(x, 2)} {round(top - 2.54 * (i + 1), 2)} {a}) (length 2.54) (name "{p[1]}" {EFF}) (number "{p[0]}" {EFF}))'
    OWN[name] = parse(s + "))")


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
    OWN[name] = s


def load(lib):
    if lib == "paraSynth":
        return OWN
    if lib not in _libs:
        _libs[lib] = {s[1].strip('"'): s for s in kids(parse(open(os.path.join(LIB, lib + ".kicad_sym"), encoding="utf8").read()), "symbol")}
    return _libs[lib]


def symbol(libid):
    """Library symbol with any 'extends' parent merged in, named as the schematic needs it."""
    lib, name = libid.split(":")
    s = copy.deepcopy(load(lib)[name])
    ext = kids(s, "extends")
    if ext:
        old = ext[0][1].strip('"')
        base = symbol(f"{lib}:{old}")
        own = {p[1]: p for p in kids(s, "property")}
        base = [own.pop(e[1], e) if isinstance(e, list) and e[0] == "property" else e for e in base]
        last = max(i for i, e in enumerate(base) if isinstance(e, list) and e[0] == "property")
        base[last + 1:last + 1] = own.values()              # properties only the child has
        for e in kids(base, "symbol"):
            e[1] = q(e[1].strip('"').replace(old, name, 1))
        s = base
    s[1] = q(libid)
    return s


def pins_of(sym):
    """unit -> [(number, x, y, angle)]"""
    d = {}
    for sub in kids(sym, "symbol"):
        if sub[1].strip('"').rsplit("_", 1)[1] not in ("0", "1"):
            continue                                   # alternative drawing styles
        unit = int(sub[1].strip('"').rsplit("_", 2)[1])
        for p in kids(sub, "pin"):
            a = kids(p, "at")[0]
            d.setdefault(unit, []).append((kids(p, "number")[0][1].strip('"'), float(a[1]), float(a[2]), int(float(a[3])) if len(a) > 3 else 0))
    common = d.pop(0, [])
    if not d:
        d, common = {1: common}, []
    for u in d:
        d[u] += common
    return d


def names_of(sym):
    return {kids(p, "number")[0][1].strip('"'): kids(p, "name")[0][1].strip('"') for sub in kids(sym, "symbol") for p in kids(sub, "pin")}
