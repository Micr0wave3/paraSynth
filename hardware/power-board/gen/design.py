"""15 V in; +12 V, -12 V, +5 V out; MIDI in, out and thru.

15 V -> fuse -> reverse protection -+-> TPS7A47 linear --------------------> +12 V (quiet)
                                    +-> TPS5430 inverter -> -14 V -> TPS7A33 -> -12 V (quiet)
                                    +-> TPS5430 step-down -----------------> +5 V (digital, lights, USB host)
loops.py checks that both switching supplies are stable.
"""
from parts import *
A = "+15V"
board("power-board", "Power and MIDI", 98, 98, layers=4, planes=["GND", A], flags=["GND", A, "VIN_J", "+3V3", "N14", "N14F", "+5V"], wide=r"GND|\+3V3|\+15V|FB5|FB14", widen={r"\+12V": 0.8}, half=[0.1, 0.2],
      heavy=r"PH5|PH14|N14|VIN_J|VIN_F|\+5V", light=r"\+3V3|\+15V",
      classes={"0.8": r"PH5|PH14|N14|N14F|VIN_J|VIN_F|\+12V|-12V", "1.2": r"\+5V"},
      blocks=[("Input", "15 V DC, centre positive. Resettable fuse, surge clamp, and a P-channel FET that stays off if the supply is reversed"),
              ("+5 V", "TPS5430 step-down, up to 2 A"), ("-14 V", "TPS5430 as an inverter: its ground pins sit on the -14 V output"), ("+12 V", "TPS7A4701, 12.0 V by pin straps: 1.4 + 6.4 + 3.2 + 0.8 + 0.2"),
              ("-12 V", "TPS7A3301, -1.171 x (1 + 93.1k/10k) = -12.1 V"), ("Power good", "Released only when +12 V and -12 V together span more than about 21 V"),
              ("MIDI", "Opto-isolated in; out and thru use the 3.3 V values of the MIDI standard"), ("Connectors", ""), ("Test points", ""), ("Mounting", "")],
      texts=[("paraSynth power rev A", 49, 79.2, 1.0, "F"), ("15 V only, centre +, 3 A", 84, 15.5, 0.8, "F")],
      zones=[("In1.Cu", "GND"), ("In2.Cu", A), ("F.Cu", "GND"), ("B.Cu", "GND")])
holes([(4, 4), (94, 4), (4, 94), (94, 94)])
import parts; parts._n["C"] = 9          # C1-C9 are placed by hand below
BRD = "power and MIDI"
BULK = ("Device:C_Polarized", "Capacitor_SMD:CP_Elec_8x10.5", "220u 25V hybrid")
SCH = ("Device:D_Schottky", "Diode_SMD:D_SMA", "B340A")
S1206 = "10u 25V"
zone = lambda n, x0, y0, x1, y1, *l: [CFG["zones"].append((k, n, (x0, y0, x1, y1), "solid")) for k in l]

# ---------------------------------------------------------------- connectors
SHEET = {}
from symbols import make
make("SDS-50J", [("1", "1", "passive", "L"), ("4", "4", "passive", "L"), ("2", "2", "passive", "L"), ("5", "5", "passive", "L"), ("3", "3", "passive", "L"), ("SH", "SHIELD", "passive", "L")], "5-pin DIN socket for MIDI", w=7.62)
cable("J2", "POWER_ANALOG", at=idc("J2", 20.5, 89, 10), label="TO AUDIO")
cable("J3", "POWER_ANALOG", at=idc("J3", 44, 89, 10), label="TO SOCKETS")
cable("J4", "POWER_DIGITAL", at=idc("J4", 71, 89, 14), label="TO DIGITAL", P5="+5V", P3V3="+3V3")

# ---------------------------------------------------------------- input
B = "Input"
socket("J1", BRD, "15 V DC", {1: "VIN_J", 2: "GND", 3: "GND"}, B)
add("F1", "Device:Polyfuse", "Fuse:Fuse_2920_7451Metric", "3 A resettable", {1: "VIN_J", 2: "VIN_F"}, B, at=(83.5, 19.5, 0))
add("D1", "Device:D_TVS", "Diode_SMD:D_SMB", "SMBJ15CA", {1: "VIN_F", 2: "GND"}, B, at=(92.3, 25.5, 3))
add("Q1", "Transistor_FET:FDS9435A", SO8, "FDS9435A", {1: A, 2: A, 3: A, 4: "Q1G", 5: "VIN_F", 6: "VIN_F", 7: "VIN_F", 8: "VIN_F"}, B, at=(83.5, 27.0, 0))
R("100k", "Q1G", "GND", B)
add("C1", *BULK, {1: A, 2: "GND"}, B, at=(73.4, 28.0, 2))
C(S1206, A, "GND", B, fp=C1206)
zone("VIN_J", 78, 8, 84, 22.4, "F.Cu"); zone("VIN_F", 85.2, 16.6, 94.5, 30, "F.Cu"); zone(A, 74.6, 24.5, 81.8, 31.5, "F.Cu")
via = lambda n, *pts: CFG["stitch"].extend((n, round(x, 2), round(y, 2)) for x, y in pts)
via(A, *[(79.25, y) for y in (24.9, 25.7, 26.5, 27.3)]); via("GND", (89.6, 28.4), (89.6, 29.3), (68.4, 26.0), (68.4, 25.2))


# ---------------------------------------------------------------- the two switchers share one tight layout, turned half round so outputs face forward
def cell(ox, oy, u, d, l, co, cb, cins, blk, gnd, out, ph, boot, fb, r2, cff):
    """gnd = the chip's own ground net, out = the inductor's far end. Positions relative to the chip, before turning."""
    t = lambda x, y, q: (round(ox - x, 3), round(oy - y, 3), (q + 2) % 4)
    add(u, "Regulator_Switching:TPS5430DDA", "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm_ThermalVias", "TPS5430DDA",
        {1: boot, 2: None, 3: None, 4: fb, 5: None, 6: gnd, 7: A, 8: ph, 9: gnd}, blk, at=t(0, 0, 0))
    add(cins[0], "Device:C", C1206, S1206, {1: A, 2: gnd}, blk, at=t(5.6, .1, 3))
    add(cins[1], "Device:C", C1206, S1206, {1: A, 2: gnd}, blk, at=t(8.0, .1, 3))
    add(d, *SCH, {1: ph, 2: gnd}, blk, at=t(6.7, -4.5, 0))
    add(cb, "Device:C", C0603, "10n", {1: boot, 2: ph}, blk, at=t(-.6, -4.2, 0))
    add(l, "Device:L", "Inductor_SMD:L_Bourns_SRR1260", "22u SRR1260", {1: ph, 2: out}, blk, at=t(1.2, -13.1, 1))
    # output capacitor from the inductor's far end back to the diode
    plus, minus = (out, gnd) if out != "GND" else ("GND", gnd)
    add(co, *BULK, {1: plus, 2: minus}, blk, at=t(13.2, -12.0, 3))
    vout = "GND" if out == "GND" else out
    R("10k", vout, fb, blk, near=(u, 4)); R(r2, fb, gnd, blk, near=(u, 4)); C(cff, vout, fb, blk, near=(u, 4))


cell(82, 45, "U1", "D2", "L1", "C2", "C3", ("C4", "C5"), "+5 V", "GND", "+5V", "PH5", "BOOT5", "FB5", "3k24", "680p")
cell(50, 45, "U2", "D3", "L2", "C6", "C7", ("C8", "C9"), "-14 V", "N14", "GND", "PH14", "BOOT14", "FB14", "953R", "3n3")
C(S1206, "+5V", "GND", "+5 V", fp=C1206)
add("D4", *SCH, {1: "GND", 2: "N14"}, "-14 V")                    # holds the output below +0.3 V while the input capacitors charge
for ox, g in ((82, "GND"), (50, "N14")):
    box = lambda x0, y0, x1, y1: (ox - x1, 45 - y1, ox - x0, 45 - y0)              # from the cell's own directions
    pt = lambda *q: [(ox - x, 45 - y) for x, y in q]
    if g == "GND":
        zone("+5V", 62.5, 57.8, 88.0, 69.0, "F.Cu")
        via("GND", *pt((9.7, 1.3), (9.7, 2.1), (10.6, -3.9), (10.6, -4.7), (16.0, -8.4), (16.0, -7.6)))
    else:
        zone("N14", 30.0, 40.5, 52.5, 53.8, "F.Cu"); zone("N14", 22.0, 38.0, 55.0, 56.0, "B.Cu")
        zone("GND", *box(-5, -20, 17, -12.6), "F.Cu"); via("GND", *pt((8.4, -17.3), (8.4, -16.4), (8.4, -15.5), (8.4, -14.6)))
    zone("PH5" if g == "GND" else "PH14", *box(-2.5, -9.6, 6.2, -1.5), "F.Cu")
    zone(A, *box(3.95, -2.5, 10.3, -.1), "F.Cu"); via(A, *pt((9.8, -2.1), (9.8, -1.3), (9.8, -.5)))

# ---------------------------------------------------------------- +12 V
B = "+12 V"
SHEET["TPS7A4701"] = ic("TPS7A4701", """
15 IN power_in L
16 IN passive L
13 EN input L
14 NR passive L
7 GND power_in L
21 EP passive L
1 OUT power_out R
20 OUT passive R
3 SENSE/FB input R
4 6P4V2 passive R
5 6P4V1 passive R
6 3P2V passive R
8 1P6V passive R
9 0P8V passive R
10 0P4V passive R
11 0P2V passive R
12 0P1V passive R
2 NC no_connect L
17 NC no_connect L
18 NC no_connect L
19 NC no_connect L""", "Low-noise 1 A regulator, 36 V input")
QFN = "Package_DFN_QFN:Texas_RGW0020A_VQFN-20-1EP_5x5mm_P0.65mm_EP3.15x3.15mm"
add("U3", "paraSynth:TPS7A4701", QFN, "TPS7A4701", {15: A, 16: A, 13: A, 14: "NR12", 7: "GND", 21: "GND", 1: "+12V", 20: "+12V", 3: "+12V", 4: "GND", 5: None, 6: "GND", 8: None,
    9: "GND", 10: None, 11: "GND", 12: None, 2: None, 17: None, 18: None, 19: None}, B, mpn="TPS7A4701RGWR", at=(20, 68, 2))
C("1u", "NR12", "GND", B, near=("U3", 14))
C(S1206, A, "GND", B, near=("U3", 15), fp=C1206); C(S1206, A, "GND", B, near=("U3", 16), fp=C1206)
for pin in (1, 20, 1, 20):
    C(S1206, "+12V", "GND", B, near=("U3", pin), fp=C1206)
add("D5", *SCH, {1: "+12V", 2: "GND"}, B)
# ---------------------------------------------------------------- -12 V
B = "-12 V"
SHEET["TPS7A3301"] = ic("TPS7A3301", """
15 IN power_in L
16 IN passive L
13 EN input L
14 NR/SS passive L
7 GND power_in L
21 EP passive L
1 OUT power_out R
20 OUT passive R
3 FB input R
2 NC no_connect R
4 NC no_connect R
5 NC no_connect R
6 NC no_connect R
8 NC no_connect R
9 NC no_connect L
10 NC no_connect L
11 NC no_connect L
12 NC no_connect L
17 NC no_connect L
18 NC no_connect L
19 NC no_connect L""", "Low-noise 1 A negative regulator, -36 V input")
add("U4", "paraSynth:TPS7A3301", QFN, "TPS7A3301", {15: "N14F", 16: "N14F", 13: "N14F", 14: "NR_N", 7: "GND", 21: "GND", 1: "-12V", 20: "-12V", 3: "FB_N",
    **{i: None for i in (2, 4, 5, 6, 8, 9, 10, 11, 12, 17, 18, 19)}}, B, mpn="TPS7A3301RGWR", at=(13, 46, 1))
add("FB1", "Device:FerriteBead", R0805, "120R 3A bead", {1: "N14", 2: "N14F"}, B)
C("1u", "NR_N", "GND", B, near=("U4", 14)); C("10n", "FB_N", "-12V", B, near=("U4", 3))
R("93k1", "-12V", "FB_N", B, near=("U4", 3)); R("10k", "FB_N", "GND", B, near=("U4", 3))
C(S1206, "N14F", "GND", B, near=("U4", 15), fp=C1206); C(S1206, "N14F", "GND", B, near=("U4", 16), fp=C1206)
for pin in (1, 20, 1, 20):
    C(S1206, "-12V", "GND", B, near=("U4", pin), fp=C1206)
add("D6", *SCH, {1: "GND", 2: "-12V"}, B)

via("+5V", *[(x, y) for x in (64.0, 65.2) for y in (62.6, 63.6, 64.6)])                         # 2 A: straight to the connector, not by way of the feedback resistors
CFG["prewire"].append(("+5V", "B.Cu", 3.0, [(64.6, 62.6), (64.6, 89.0)]))
heatpad("GND", 20, 68); heatpad("GND", 13, 46)

# ---------------------------------------------------------------- power good, open drain style, pulled up to 3.3 V on this board
B = "Power good"
add("D7", "Device:D_Zener", "Diode_SMD:D_SOD-123", "BZT52C20", {1: "PG_Z", 2: "-12V"}, B)
R("10k", "PG_B", "PG_Z", B); R("10k", "+12V", "PG_B", B)
add("Q2", "Transistor_BJT:MMBT3906", S23, "MMBT3906", {1: "PG_B", 2: "+12V", 3: "PG_C"}, B)
R("47k", "PG_C", "PG_D", B); R("10k", "PG_D", "GND", B)
add("Q3", "Transistor_BJT:MMBT3904", S23, "MMBT3904", {1: "PG_D", 2: "GND", 3: "PG_E"}, B)
R("10k", "+3V3", "PG_E", B)
add("Q4", "Transistor_BJT:MMBT3904", S23, "MMBT3904", {1: "PG_F", 2: "GND", 3: "PGOOD"}, B)
R("10k", "PG_E", "PG_F", B); R("10k", "+3V3", "PGOOD", B)

# ---------------------------------------------------------------- MIDI
B = "MIDI"
socket("J5", BRD, "MIDI in", {1: None, 2: None, 3: None, 4: "MI_4", 5: "MI_5", "SH": None}, B)
socket("J6", BRD, "MIDI out", {1: None, 2: "GND", 3: None, 4: "MO_4", 5: "MO_5", "SH": "GND"}, B)
socket("J7", BRD, "MIDI thru", {1: None, 2: "GND", 3: None, 4: "MT_4", 5: "MT_5", "SH": "GND"}, B)
R("220R", "MI_4", "MI_A", B)
add("D8", "Device:D", "Diode_SMD:D_SOD-123", "1N4148W", {1: "MI_A", 2: "MI_5"}, B)
add("U5", "Isolator:H11L1", "Package_DIP:SMDIP-6_W9.53mm", "H11L1", {1: "MI_A", 2: "MI_5", 3: None, 4: "MIDI_RX_O", 5: "GND", 6: "+3V3"}, B, mpn="H11L1SR2M")
R("470R", "+3V3", "MIDI_RX_O", B); R("47R", "MIDI_RX_O", "MIDI_RX", B)
add("U6", "74xGxx:74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "74LVC2G17", {1: "MIDI_TX", 6: "MO_D", 3: "MIDI_RX_O", 4: "MT_D", 2: "GND", 5: "+3V3"}, B)
R("10k", "+3V3", "MIDI_TX", B)
for o in "OT":
    R("33R", "+3V3", f"M{o}_4", B, fp=R0805); R("10R", f"M{o}_D", f"M{o}_5", B, fp=R0805)
decouple("U5", 6, "+3V3", block=B); decouple("U6", 5, "+3V3", block=B)
C("10u", "+3V3", "GND", B, fp=C0805)
for n in ("GND", A, "+12V", "-12V", "N14", "+5V"):
    tp(n)

SHEET["TPS5430DDA"] = {"1": "BOOT", "2": "NC", "3": "NC", "4": "VSENSE", "5": "EN", "6": "GND", "7": "VIN", "8": "PH", "9": "GNDPAD"}
SHEET["H11L1"] = {str(i): "" for i in range(1, 7)}                 # drawn as a circuit: 1 anode, 2 cathode, 4 output, 5 ground, 6 supply
SUPPLY = {"TPS5430DDA": {7: "*+15V", 6: "*GND|N14", 9: "*GND|N14"}, "TPS7A4701": {15: "+15V", 16: "+15V", 1: "+12V", 20: "+12V", 7: "GND", 21: "GND"},
          "TPS7A3301": {15: "N14F", 16: "N14F", 1: "-12V", 20: "-12V", 7: "GND", 21: "GND"}, "H11L1": {6: "+3V3", 5: "GND"}}
CATALOG = {"3 A resettable": ("MF-LSMF300/24X-2", "Resettable fuse 3 A hold, 24 V, 2920"), "SMBJ15CA": ("SMBJ15CA", "Surge clamp 15 V bidirectional SMB"),
           "FDS9435A": ("FDS9435A", "30 V P-channel FET SO-8"), "220u 25V hybrid": ("EEHZC1E221P", "220 uF 25 V hybrid polymer, 27 mohm, 8 x 10.2"),
           "B340A": ("B340A-13-F", "3 A 40 V Schottky SMA"), "22u SRR1260": ("SRR1260-220M", "22 uH shielded inductor 12.5 mm"),
           "120R 3A bead": ("BLM21PG121SN1D", "Ferrite bead 120 ohm, 3 A, 0805"), "BZT52C20": ("BZT52C20", "20 V zener SOD-123"),
           "MMBT3904": ("MMBT3904", "NPN SOT-23"), "MMBT3906": ("MMBT3906", "PNP SOT-23"),
           "680p": ("CL10C681JB8NNNC", "680 pF 50 V C0G"), "TPS5430DDA": ("TPS5430DDAR", "3 A switching regulator HSOP-8"), "H11L1": ("H11L1SR2M", "Schmitt optocoupler SMD-6")}


def extra_checks():
    """Voltages set by resistors, worked out from the datasheet formulas and the parts actually placed."""
    from catalog import ohms
    res = {frozenset(p.pins.values()): ohms(p.value) for p in PARTS.values() if p.sym == "Device:R"}
    r = lambda a, b: res[frozenset((a, b))]
    v5, vn14, vn12 = 1.221 * (1 + r("+5V", "FB5") / r("FB5", "GND")), 1.221 * (1 + r("GND", "FB14") / r("FB14", "N14")), 1.171 * (1 + r("-12V", "FB_N") / r("FB_N", "GND"))
    straps = {4: 6.4, 5: 6.4, 6: 3.2, 8: 1.6, 9: .8, 10: .4, 11: .2, 12: .1}
    v12 = 1.4 + sum(v for k, v in straps.items() if PARTS["U3"].pins[str(k)] == "GND")
    print(f"set voltages: +5 V {v5:.2f}, -14 V -{vn14:.2f}, +12 V {v12:.1f}, -12 V -{vn12:.2f}")
    return [f"{n} is {v:.2f}" for n, v, lo, hi in (("+5V", v5, 4.9, 5.1), ("N14", vn14, 13.6, 14.4), ("+12V", v12, 11.95, 12.05), ("-12V", vn12, 11.8, 12.2)) if not lo <= v <= hi]
