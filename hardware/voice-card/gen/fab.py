"""Writes the parts list and placement file, then re-reads the manufacturing files and checks them."""
import csv, os, re, sys, zipfile
from collections import OrderedDict
from design import PARTS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from catalog import LCSC as SHARED

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAB = os.path.join(OUT, "fab")

# value -> (manufacturer part, description). Resistors are 1 % 0603.
RES = {"47R": "470J", "100R": "1000", "200R": "2000", "220R": "2200", "499R": "4990", "1k": "1001", "3k3": "3301", "4k7": "4701",
       "10k": "1002", "15k": "1502", "20k": "2002", "22k": "2202", "30k": "3002", "33k": "3302", "36k": "3602", "47k": "4702",
       "100k": "1003", "330k": "3303"}
CAP = {"4p7": ("0603CG4R7C500NT", "4.7 pF 50 V C0G 0603"), "22p": ("CL10C220JB8NNNC", "22 pF 5% 50 V C0G 0603"),
       "100p": ("CL10C101JB8NNNC", "100 pF 5% 50 V C0G 0603"), "120p": ("0603CG121J500NT", "120 pF 5% 50 V C0G 0603"), "220p": ("CL10C221JB8NNNC", "220 pF 5% 50 V C0G 0603"),
       "560p": ("CC0603JRNPO9BN561", "560 pF 5% 50 V C0G 0603"), "1n2": ("0603CG122J500NT", "1.2 nF 5% 50 V C0G 0603"),
       "3n3": ("CC0603JRNPO9BN332", "3.3 nF 5% 50 V C0G 0603"), "6n8": ("GRM1885C1H682JA01D", "6.8 nF 5% 50 V C0G 0603"),
       "10n": ("CL10B103KB8NNNC", "10 nF 10% 50 V X7R 0603"), "100n": ("CL10B104KB8NNNC", "100 nF 10% 50 V X7R 0603"),
       "220n": ("CL10B224KA8NNNC", "220 nF 10% 25 V X7R 0603"), "330n": ("CC0603KRX7R8BB334", "330 nF 10% 25 V X7R 0603"),
       "1u": ("CL10A105KB8NNNC", "1 uF 10% 50 V X5R 0603"), "10u 25V": ("CL31A106KBHNNNE", "10 uF 10% 50 V X5R 1206 (25 V or more)")}
OTHER = {"600R@100MHz": ("BLM21AG601SN1D", "Ferrite bead 600 ohm at 100 MHz 0805"), "78L05": ("L78L05ABUTR", "5 V 100 mA regulator SOT-89 (pin 1 = output)"),
         "BZT52C2V7": ("BZT52C2V7", "2.7 V zener SOD-123"), "1N4148W": ("1N4148W", "Signal diode SOD-123"),
         "OPA1679": ("OPA1679IDR", "Quad audio op-amp SOIC-14"), "DAC80508M": ("DAC80508MRTET", "8-ch 16-bit DAC, must be the M version (mid-scale reset)"),
         "74HC4053": ("74HC4053PW,118", "Triple analog switch TSSOP-16"), "74HCT595": ("74HCT595PW,118", "Shift register TSSOP-16, must be HCT"),
         "24AA02": ("24AA02T-I/OT", "2 Kbit EEPROM SOT-23-5"), "LM75B": ("LM75BDP,118", "Temperature sensor TSSOP-8"),
         "SSI2144": ("SSI2144SS-TU", "4-pole filter SSOP-16"), "SSI2164": ("SSI2164S-TU", "Quad VCA SOIC-16"),
         "ANALOG 20-way": ("2x10 2.54 mm shrouded IDC box header, straight", "Through-hole"),
         "DIGITAL 14-way": ("2x7 2.54 mm shrouded IDC box header, straight", "Through-hole")}
# only codes whose listing was actually seen (search results, December 2026)
LCSC = {**SHARED, "0603WAF1002T5E": "C25804", "0603WAF1001T5E": "C21190", "0603WAF1000T5E": "C22775", "GRM1885C1H682JA01D": "C162241",
        "BZT52C2V7": "C173419", "1N4148W": "C81598", "OPA1679IDR": "C2878631", "DAC80508MRTET": "C2679540",
        "74HC4053PW,118": "C5648", "74HCT595PW,118": "C99710", "LM75BDP,118": "C33099",
        "CL10B104KB8NNNC": "C1591", "CL10A105KB8NNNC": "C15849", "CL10B103KB8NNNC": "C1589", "CL10C101JB8NNNC": "C14858",
        "CL10C220JB8NNNC": "C1653", "CL10C221JB8NNNC": "C27675", "0603CG121J500NT": "C1643", "CL31A106KBHNNNE": "C13585",
        "0603WAF3302T5E": "C4216", "0603WAF2002T5E": "C4184", "0603WAF3002T5E": "C22984", "0603WAF2200T5E": "C22962",
        "0603WAF1003T5E": "C25803", "24AA02T-I/OT": "C478090", "L78L05ABUTR": "C42738"}
HAND = {"U1", "U2", "U3", "J1", "J2"}


def info(p):
    if p.ref[0] == "R":
        c = RES[p.value]
        return f"0603WAF{c}T5E", f"{p.value} 1% 0603"
    return CAP[p.value] if p.ref[0] == "C" else OTHER[p.value]


rows, hand = OrderedDict(), OrderedDict()
for p in PARTS.values():
    if p.ref.startswith("TP") or p.ref[0] == "H":
        continue
    mpn, desc = info(p)
    (hand if p.ref in HAND else rows).setdefault((mpn, desc, p.value, p.fp.split(":")[1]), []).append(p.ref)
for name, table in (("bom-assembly.csv", rows), ("bom-hand-solder.csv", hand)):
    with open(os.path.join(FAB, name), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part", "Description", "Qty"])
        for (mpn, desc, val, fp), refs in table.items():
            w.writerow([val, ",".join(refs), fp, LCSC.get(mpn, ""), mpn, desc, len(refs)])
raw = list(csv.DictReader(open(os.path.join(FAB, "positions-raw.csv"))))
placed = set()
with open(os.path.join(FAB, "positions-assembly.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in raw:
        if r["Ref"] not in HAND:
            w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top", r["Rot"]])
            placed.add(r["Ref"])
os.remove(os.path.join(FAB, "positions-raw.csv"))
g = os.path.join(FAB, "gerbers")
with zipfile.ZipFile(os.path.join(FAB, "voice-card-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for n in sorted(os.listdir(g)):
        z.write(os.path.join(g, n), n)

# ------------------------------------------------------------- read everything back
bad = []
z = zipfile.ZipFile(os.path.join(FAB, "voice-card-gerbers.zip"))
rd = lambda end: next(z.read(n).decode() for n in z.namelist() if n.endswith(end))
edge = [(int(x), int(y)) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)", rd("Edge_Cuts.gm1"), re.M)]
w_, h_ = [(max(v) - min(v)) / 1e6 for v in zip(*edge)]
cu = [n for n in z.namelist() if re.search(r"\.(gtl|g1|g2|gbl)$", n)]
holes = {k: len(re.findall(r"^X[-\d.]+Y[-\d.]+", rd("-" + k + ".drl"), re.M)) for k in ("PTH", "NPTH")}
vias = sum(l.startswith("VIA") for l in open("routes.txt"))
want = {r for refs in rows.values() for r in refs}
for ok, msg in ((abs(w_ - 98) < .01 and abs(h_ - 80) < .01, f"outline {w_} x {h_}"), (max(w_, h_) < 100, "under 100 mm"),
                (len(cu) == 4, f"{len(cu)} copper layers"), (holes["NPTH"] == 4, f"mounting holes {holes['NPTH']}"),
                (holes["PTH"] == vias + 34, f"plated holes {holes['PTH']} = {vias} vias + 34 pins"),
                (placed == want, f"parts list and placement file list the same {len(want)} parts: {placed ^ want or 'yes'}")):
    print("PASS" if ok else "FAIL", msg)
    if not ok:
        bad.append(msg)
nocode = [k[0] for k in rows if k[0] not in LCSC]
print(f"{len(rows)} assembly lines, {len(nocode)} without a confirmed supplier code")
sys.exit(bool(bad))
