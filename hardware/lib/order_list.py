"""Writes hardware/order-list.csv: every part for one complete synth, less the spares already owned.
   python order_list.py [catalogue.json]     the optional file holds stock and prices, keyed by LCSC code"""
import collections, csv, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
BOARDS = {"voice-card": 4, "audio-board": 1, "digital-board": 1, "power-board": 1, "sockets-board": 1, "knob-board": 6, "function-board": 1, "screen-board": 1, "step-board": 4}
NOTES = {
    "PCM5102APWR": "Nearly sold out. PCM5100APWR (C131154) has the same pins with more noise",
    "ASE-24.576MHZ-LC-T": "Nearly sold out. OT2EL4C4JI-111OLP-24.576M (C5203547) is an unchecked alternative",
    "AOTA-B201610S3R3-101-T": "Sold out at LCSC, buy elsewhere. Do not swap for an unmarked inductor: the direction matters",
    "RK09K1130A5R or D-shaft equal, 10 k linear, 20 mm shaft": "The boards have 60 positions; leave out the ones with no hole in the panel",
    "TLV75518PDBVR": "Low stock", "XU316-1024-TQ128-C24": "Low stock and the dearest part",
    "PCA9548APW,118": "Replaces TCA9548APWR: same pins and address",
    "PTS645SH50SMTR92LFS": "Firmer (2 N) than the first choice, which had too few in stock",
    "SK6812mini-012": "Check the pin 1 corner in the assembly preview",
    "SSI2144SS-TU": "Not at LCSC", "SSI2164S-TU": "Not at LCSC", "SSI2162SS-RT": "Not at LCSC", "NRJ4HF": "Not at LCSC", "NRJ6HF": "Not at LCSC",
    "SJ1-3523N": "Not at LCSC", "MSP2807": "Sold as a 2.8 inch ILI9341 SPI module", "EC11E15244B2 (H20, D-shaft, with switch)": "Not at LCSC",
}
cat = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
own = {r["Needed part code"]: r for r in csv.DictReader(open(os.path.join(HW, "owned-parts.csv"), encoding="utf8"))}
T = collections.OrderedDict()
for kind, name in (("factory", "bom-assembly.csv"), ("by hand", "bom-hand-solder.csv")):
    for b, k in BOARDS.items():
        for r in csv.DictReader(open(os.path.join(HW, b, "fab", name), encoding="utf8")):
            t = T.setdefault((kind, r["Manufacturer Part"]), dict(code=r["LCSC Part #"], desc=r["Description"].replace(", fitted on the back", ""), n=0, where=collections.OrderedDict()))
            assert t["code"] == r["LCSC Part #"], r
            t["n"] += int(r["Qty"]) * k
            t["where"][b] = t["where"].get(b, 0) + int(r["Qty"]) * k
# all six knob boards are alike, but the panel only has holes for some of their positions
knobs = sum(i["kind"] == "knob" for i in json.load(open(os.path.join(HW, "mechanical", "dimensions.json")))["panel_items"])
pot = next(t for (_, m), t in T.items() if m.startswith("RK09K"))
pot["n"] = pot["where"]["knob-board"] = knobs
sys.argv = [sys.argv[0], "digital-board"]
sys.path.insert(0, HERE)
from cables import CABLES, RUNS
for name, _, to, n in RUNS:
    w = len(CABLES[name])
    t = T.setdefault(("cable", f"2x{w // 2} 2.54 mm IDC ribbon plug"), dict(code="", desc="Socket that clamps onto ribbon cable", n=0, where=collections.OrderedDict()))
    t["n"] += n * (1 + len(to))
    k = name.replace("_", " ").lower()
    t["where"][k] = t["where"].get(k, 0) + n * (1 + len(to))
used, total, short = set(), 0, []
with open(os.path.join(HW, "order-list.csv"), "w", newline="", encoding="utf8") as f:
    w = csv.writer(f)
    w.writerow(["Fitted", "LCSC Part #", "Manufacturer Part", "Description", "Needed", "Already owned", "To buy", "Unit price USD", "LCSC stock", "Used on", "Note"])
    for (kind, mpn), t in T.items():
        have = min(int(own[t["code"]]["Spare"]), t["n"]) if t["code"] in own else 0
        used |= {t["code"]} & set(own)
        c = (cat.get(t["code"]) or [{}])[0]
        note = [NOTES[mpn]] if mpn in NOTES else []
        if have and own[t["code"]]["Owned part"] != mpn:
            note.append("Owned equivalent: " + own[t["code"]]["Owned part"])
        if c and c["stock"] < t["n"]:
            short.append((mpn, c["stock"], t["n"]))
        total += (t["n"] - have) * c.get("price", 0)
        w.writerow([kind, t["code"], mpn, t["desc"], t["n"], have or "", t["n"] - have, c.get("price", ""), c.get("stock", ""), ", ".join(f"{b} {n}" for b, n in t["where"].items()), "; ".join(note)])
print(len(T), "lines,", sum(t["n"] for t in T.values()), "pieces; listed prices add up to about $%.0f" % total)
print("too little stock:", short, "| owned entries not needed:", set(own) - used)
