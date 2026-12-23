"""Checks one board: pin tables, supplies, decoupling, cable pinouts, and the exported schematic netlist against the design."""
import subprocess, sys
from load import *
from sexp import parse, kids
from symbols import symbol, names_of
from cables import CABLES
from parts import ALIAS
import sheets
SHEETS = {**sheets.SHEET, **getattr(design, "SHEET", {})}
SUPPLY = {**sheets.SUPPLY, **getattr(design, "SUPPLY", {})}
bad, seen = [], set()


def ok(c, msg):
    if not c:
        bad.append(msg)


for p in PARTS.values():
    if p.ref[0] == "U" or p.value in SHEETS:
        names = names_of(symbol(p.sym))
        ok(p.value in SHEETS, f"{p.ref} {p.value}: no datasheet pin table")
        ok(p.value in SUPPLY, f"{p.ref} {p.value}: no supply table")
        if p.value in SHEETS:
            s = SHEETS[p.value]
            want = {str(k): v for k, v in s.items()} if isinstance(s, dict) else {str(i): n for i, n in enumerate(s.split(), 1)}
            ok(names == want, f"{p.ref} {p.value} symbol pins differ from datasheet: {sorted(set(names.items()) ^ set(want.items()))[:12]}")
            ok(set(p.pins) == set(want), f"{p.ref} {p.value} pins not all decided: {sorted(set(want) ^ set(p.pins))}")
            seen.add(p.value)
        for pin, net in SUPPLY.get(p.value, {}).items():
            pin = str(pin)
            free = net.startswith("*")          # leading * : no capacitor of its own needed
            allowed = net.lstrip("*").split("|")
            got = p.pins.get(pin)
            ok(got in allowed, f"{p.ref}.{pin} is on {got}, should be {net}")
            if got and got != "GND" and not free:
                ok(any(c.near == (p.ref, pin) and set(c.pins.values()) == {got, "GND"} for c in PARTS.values() if c.ref[0] == "C"), f"{p.ref}.{pin} has no capacitor beside it")
    if "_cable" in p.pins:
        want = CABLES[p.pins["_cable"]]
        got = [p.pins[str(i + 1)] for i in range(len(want))]
        ok(all((g == "GND") == (w == "GND") for g, w in zip(got, want)), f"{p.ref} ground pins differ from cable {p.pins['_cable']}")
        ok(all(g == w for g, w in zip(got, want) if w in ALIAS and w != "+3V3A" and g), f"{p.ref} supply pins differ from cable")
fps = {}
for p in PARTS.values():
    import pcbnew
    if p.fp not in fps:
        lib, name = p.fp.split(":")
        fp = pcbnew.FootprintLoad(footprint_path(lib), name)
        fps[p.fp] = {x.GetNumber() for x in fp.Pads() if x.GetNumber()} if fp else None
    pads = fps[p.fp]
    ok(pads is not None, f"{p.ref} footprint missing: {p.fp}")
    if pads is not None:
        pins = {k for k in p.pins if k != "_cable"}
        ok(pins <= pads, f"{p.ref} pins without a pad: {sorted(pins - pads)[:8]}")
        ok({k for k in pads} <= pins or p.ref[0] in "H", f"{p.ref} pads without a pin: {sorted(pads - pins)[:8]}")
for n, l in nets().items():
    ok(len(l) > 1, f"net {n} has one pin: {l}")
for m in getattr(design, "extra_checks", lambda: [])():
    ok(False, m)

tmp = gen("netlist.net")
subprocess.run([CLI, "sch", "export", "netlist", "-o", tmp, at(NAME + ".kicad_sch")], check=True, capture_output=True)
got = {}
for n in kids(kids(parse(open(tmp, encoding="utf8").read()), "nets")[0], "net"):
    name = kids(n, "name")[0][1].strip('"').lstrip("/")
    if not name.startswith("unconnected-"):
        got[name] = {(kids(k, "ref")[0][1].strip('"'), kids(k, "pin")[0][1].strip('"')) for k in kids(n, "node")}
want = {k: set(v) for k, v in nets().items()}
ok(got == want, f"schematic differs from design: {[(k, sorted(got.get(k, set()) ^ want.get(k, set()))[:4]) for k in set(got) | set(want) if got.get(k) != want.get(k)][:8]}")
print("netlist:", len(got), "nets,", sum(map(len, got.values())), "pins compared; pin tables checked:", ", ".join(sorted(seen)))
print("\n".join("FAIL " + x for x in bad) or "ALL CHECKS PASSED")
sys.exit(bool(bad))
