"""Pedals, clock, CV and gate sockets.

CV: 16-bit converter, 0-2.5 V, scaled to -5..+10 V:  out = 6 x DAC - 2 x 2.5 V  (gain 1 + 20k/6k65 + 20k/10k). Firmware sets REF-DIV = 1
and calibrates out resistor tolerance. The output resistor sits inside the feedback loop, so load does not bend the pitch.
"""
from parts import *
from symbols import make
board("sockets-board", "Pedal, clock and CV sockets", 98, 40, flags=["GND", "+3V3", "+5V", "+12V", "-12V"], wide=r"GND|\+3V3|\+5V|\+12V|-12V", half=[0.1, 0.2], clearance=0.15, light=r"\+3V3|\+5V|\+12V|-12V",
      blocks=[("Connectors", "Quiet +/-12 V from the power board, everything else from the digital board"), ("Pedals", "Sustain: either polarity, firmware reads its rest state. Expression: tip = wiper"),
              ("Clock and gate", "Clock in: anything above about 1 V. Clock out and gate: 0 / 5 V"), ("CV", "-5 to +10 V, 16 bits"), ("Decoupling", ""), ("Mounting", "")],
      texts=[("paraSynth sockets rev A", 50, 37.5, 1.0, "F")])
holes([(4, 4), (94, 4), (4, 36), (94, 36)])
cable("J1", "POWER_ANALOG", at=idc("J1", 78, 32.5, 10), label="FROM POWER")
cable("J2", "SOCKETS", at=idc("J2", 25, 32.5, 14), label="FROM DIGITAL", P5="+5V", P3V3="+3V3")
S = lambda *a, **k: socket(a[0], "sockets", *a[1:], **k)

B = "Pedals"
S("J3", "Sustain", {"T": "SUS_T", "TN": None, "S": "GND", "SN": None}, B)
S("J4", "Expression", {"T": "EXP_T", "TN": "GND", "R": "EXP_R", "RN": None, "S": "GND", "SN": None}, B)      # reads zero with nothing plugged in
R("10k", "+3V3", "SUS_T", B); R("1k", "SUS_T", "SUS_F", B); C("100n", "SUS_F", "GND", B)
R("470R", "+3V3", "EXP_R", B, fp=R0805)
R("10k", "EXP_T", "EXPR", B); C("100n", "EXPR", "GND", B)
add("D1", "Diode:BAT54S", S23, "BAT54S", {1: "GND", 2: "+3V3", 3: "EXPR"}, B)
add("D2", "Diode:BAT54S", S23, "BAT54S", {1: "GND", 2: "+3V3", 3: "SUS_F"}, B)

B = "Clock and gate"
S("J5", "Clock in", {"T": "CK_T", "R": None, "S": "GND"}, B)
S("J6", "Clock out", {"T": "CO_T", "R": None, "S": "GND"}, B)
S("J8", "Gate", {"T": "GT_T", "R": None, "S": "GND"}, B)
R("33k", "CK_T", "CK_B", B); R("100k", "CK_B", "GND", B)
add("D3", "Device:D", "Diode_SMD:D_SOD-123", "1N4148W", {1: "CK_B", 2: "GND"}, B)
add("Q1", "Transistor_BJT:MMBT3904", S23, "MMBT3904", {1: "CK_B", 2: "GND", 3: "CK_C"}, B)
R("10k", "+3V3", "CK_C", B)
add("U1", "74xGxx:74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "74LVC2G17", {1: "CK_C", 6: "CK_O", 3: "SUS_F", 4: "SUS_O", 2: "GND", 5: "+3V3"}, B)
R("47R", "CK_O", "CLKIN", B); R("47R", "SUS_O", "SUSTAIN", B)
for u, i, o, t in (("U2", "CLKOUT", "CO_B", "CO_T"), ("U3", "GATE", "GT_B", "GT_T")):
    add(u, "74xGxx:74AHCT1G125", S235, "74AHCT1G125", {1: "GND", 2: i, 3: "GND", 4: o, 5: "+5V"}, B)
    R("10k", i, "GND", B); R("1k", o, t, B, fp=R0805)
    decouple(u, 5, "+5V")
decouple("U1", 5, "+3V3")

B = "CV"
SHEET = {"DAC80501ZDGS": ic("DAC80501ZDGS", """
1 VDD power_in L
5 SPI2C input L
6 SCLK/SCL input L
8 SDIN/SDA bidirectional L
7 ~{SYNC}/A0 input L
4 AGND power_in L
2 VOUT output R
10 VREFIO passive R
3 NC no_connect R
9 NC no_connect R""", "16-bit voltage output converter, zero at power-up"),
         "OPA1678": {"1": "", "2": "-", "3": "+", "4": "V-", "5": "+", "6": "-", "7": "", "8": "V+"},      # TI SBOS855 dual, standard SO-8 pinout
         "74AHCT1G125": {"1": "", "2": "", "3": "GND", "4": "", "5": "VCC"}}                              # TI SCLS378: /OE A GND Y VCC
SUPPLY = {"DAC80501ZDGS": {1: "+5V", 4: "GND"}, "OPA1678": {8: "+12V", 4: "-12V"}, "74AHCT1G125": {5: "+5V", 3: "GND"}}
S("J7", "CV", {"T": "CV_T", "R": None, "S": "GND"}, B)
add("U4", "paraSynth:DAC80501ZDGS", "Package_SO:MSOP-10_3x3mm_P0.5mm", "DAC80501ZDGS", {1: "+5V", 2: "DAC", 3: None, 4: "GND", 5: "+5V", 6: "SCL", 7: "SDA", 8: "SDA", 9: None, 10: "VREF"}, B, mpn="DAC80501ZDGSR")
C("330n", "VREF", "GND", B, near=("U4", 10)); decouple("U4", 1, "+5V"); C("10u", "+5V", "GND", B, fp=C0805)
add("U5", "Amplifier_Operational:OPA1678", SO8, "OPA1678", {3: "VREF", 2: "VREFB", 1: "VREFB", 5: "DAC", 6: "CV_N", 7: "CV_O", 8: "+12V", 4: "-12V"}, B)
decouple("U5", 8, "+12V"); decouple("U5", 4, "-12V")
R("10k 0.1%", "VREFB", "CV_N", B); R("6k65 0.1%", "CV_N", "GND", B); R("20k 0.1%", "CV_T", "CV_N", B)
R("470R", "CV_O", "CV_T", B, fp=R0805); C("470p", "CV_O", "CV_N", B)
C("10u 25V", "+12V", "GND", "Decoupling", fp=C1206); C("10u 25V", "-12V", "GND", "Decoupling", fp=C1206); C("10u", "+3V3", "GND", "Decoupling", fp=C0805)
CATALOG = {"BAT54S": ("BAT54S", "Dual Schottky clamp SOT-23"), "MMBT3904": ("MMBT3904", "NPN SOT-23"), "74AHCT1G125": ("SN74AHCT1G125DBVR", "5 V buffer SOT-23-5"),
           "10k 0.1%": ("RT0603BRD0710KL", "10 k 0.1% 25 ppm 0603"), "6k65 0.1%": ("RT0603BRD076K65L", "6.65 k 0.1% 25 ppm 0603"), "20k 0.1%": ("RT0603BRD0720KL", "20 k 0.1% 25 ppm 0603"),
           "DAC80501ZDGS": ("DAC80501ZDGSR", "16-bit converter VSSOP-10")}


def extra_checks():
    k = lambda v: float(v.split("%")[0].replace(" 0.1", "").replace("k", ".") if v.split()[0][-1] != "k" else v.split()[0][:-1])
    r = {frozenset(p.pins.values()): k(p.value) for p in PARTS.values() if "0.1%" in p.value}
    rf, rg, rp = r[frozenset(("CV_T", "CV_N"))], r[frozenset(("VREFB", "CV_N"))], r[frozenset(("CV_N", "GND"))]
    lo, hi = -2.5 * rf / rg, 2.5 * (1 + rf / rg + rf / rp) - 2.5 * rf / rg
    print(f"CV range {lo:.2f} to {hi:.2f} V, {(hi - lo) / 65536 * 1200:.2f} cents per step")
    return [] if abs(lo + 5) < .05 and abs(hi - 10) < .1 else ["CV range"]
