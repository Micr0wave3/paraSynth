"""Independent checks: datasheet pin tables, decoupling, and schematic netlist against design.py."""
import os, subprocess, sys
from design import PARTS, nets
from sexp import parse, kids
from build_sch import symbol

CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []


def ok(c, msg):
    if not c:
        bad.append(msg)


# Typed from the manufacturers' pin tables, not copied from the KiCad libraries.
SHEET = {
    "SSI2144": "SIG_IN+ SIG_IN- OUT C4A C4B C3A C3B V- GND C2B C2A C1B C1A Q_CTRL FREQ_CTRL V+",
    "SSI2164": "MODE I_IN1 VC1 I_OUT1 I_OUT2 VC2 I_IN2 GND V- I_IN3 VC3 I_OUT3 I_OUT4 VC4 I_IN4 V+",
    "DAC80508M": "REF OUT0 OUT1 OUT2 OUT3 GND VDD OUT4 OUT5 OUT6 OUT7 ~{CS} SCLK SDI SDO/~{ALARM} VIO EP",
    # Nexperia names: 2Y1 2Y0 3Y1 3Z 3Y0 E VEE GND S3 S2 S1 1Y0 1Y1 1Z 2Z VCC, in KiCad's CD4053B wording
    "74HC4053": "B1 B0 C1 C C0 INH VEE VSS S3 S2 S1 A0 A1 A B VDD",
    "74HCT595": "QB QC QD QE QF QG QH GND QH' ~{SRCLR} SRCLK RCLK ~{OE} SER QA VCC",
    "24AA02": "SCL V_{SS} SDA V_{CC} WP",
    "LM75B": "SDA SCL O.S. GND A2 A1 A0 +Vs",
    "78L05": "OUT GND IN",
}
SUPPLY = {"SSI2144": {16: "+12V", 8: "-12V", 9: "GND"}, "SSI2164": {16: "+12V", 9: "-12V", 8: "GND"},
          "OPA1679": {4: "+12V", 11: "-12V"}, "DAC80508M": {7: "+5VA", 16: "+3V3", 6: "GND", 17: "GND"},
          "74HC4053": {16: "+5VA", 8: "GND", 7: "GND", 6: "GND"}, "74HCT595": {16: "+5VA", 8: "GND", 13: "GND", 10: "+5VA"},
          "24AA02": {4: "+3V3", 2: "GND"}, "LM75B": {8: "+3V3", 4: "GND"}, "78L05": {3: "+12V", 2: "GND", 1: "+5VA"}}
OPAMP = {1: "", 2: "-", 3: "+", 4: "V+", 5: "+", 6: "-", 7: "", 8: "", 9: "-", 10: "+", 11: "V-", 12: "+", 13: "-", 14: ""}

for p in PARTS.values():
    if p.ref[0] != "U":
        continue
    names = {}
    for sub in kids(symbol(p.sym), "symbol"):
        for pin in kids(sub, "pin"):
            names[kids(pin, "number")[0][1].strip('"')] = kids(pin, "name")[0][1].strip('"')
    want = {str(k): v for k, v in OPAMP.items()} if p.value == "OPA1679" else {
        str(i): n for i, n in enumerate(SHEET[p.value].split(), 1)}
    ok(names == want, f"{p.ref} symbol pins differ from datasheet: {set(names.items()) ^ set(want.items())}")
    ok(set(p.pins) == set(want), f"{p.ref} pins not all assigned: {set(want) ^ set(p.pins)}")
    for pin, net in SUPPLY[p.value].items():
        ok(p.pins[str(pin)] == net, f"{p.ref}.{pin} should be {net}")
        if net != "GND" and not (p.value == "74HCT595" and pin == 10) and p.value != "78L05":
            ok(any(c.near == (p.ref, str(pin)) and c.value == "100n" and set(c.pins.values()) == {net, "GND"}
                   for c in PARTS.values() if c.ref[0] == "C"), f"{p.ref}.{pin} has no 100 nF")
for n, l in nets().items():
    ok(len(l) > 1, f"net {n} has one pin: {l}")
ok(PARTS["J1"].fp != PARTS["J2"].fp, "connectors must differ")
ok(any(set(p.pins.values()) == {"CS_DAC", "+3V3"} for p in PARTS.values()), "CS_DAC needs a pull-up")
ok(any(set(p.pins.values()) == {"CS_SW", "GND"} for p in PARTS.values()), "CS_SW needs a pull-down")

sch = os.path.join(OUT, "voice-card.kicad_sch")
if os.path.exists(sch):
    tmp = os.path.join(OUT, "gen", "netlist.net")
    subprocess.run([CLI, "sch", "export", "netlist", "-o", tmp, sch], check=True, capture_output=True)
    got = {}
    for n in kids(kids(parse(open(tmp, encoding="utf8").read()), "nets")[0], "net"):
        name = kids(n, "name")[0][1].strip('"').lstrip("/")
        nodes = {(kids(k, "ref")[0][1].strip('"'), kids(k, "pin")[0][1].strip('"')) for k in kids(n, "node")}
        if not name.startswith("unconnected-"):
            got[name] = nodes
    want = {k: set(v) for k, v in nets().items()}
    ok(got == want, f"schematic differs from design: {[k for k in set(got) | set(want) if got.get(k) != want.get(k)][:12]}")
    print("schematic netlist:", len(got), "nets,", sum(map(len, got.values())), "pins compared")
print("\n".join("FAIL " + b for b in bad) or "ALL CHECKS PASSED")
sys.exit(bool(bad))
