"""Converters, voice mix, volume, mute and the audio sockets.

Codec out: 8 differential signals, two per voice. Coupled through capacitors because the codec may only drive 14 k or more directly, and a
voice card is 10 k (datasheet note 11: 7.5 k is enough when AC-coupled).
Codec in: four voice returns and the external pair, turned differential by amplifiers on the codec's own 5 V, so an overload cannot harm it.
Main path: voices + effects -> sum -> SSI2162 volume -> balanced drivers -> relays -> sockets.
"""
from parts import *
from symbols import make
A5, FULL = "+5VA", (0.5, 0.5, 97.5, 97.5)
board("audio-board", "Audio converters, mix and volume", 98, 98, layers=4, planes=["GND", "+12V", A5], flags=["GND", "+12V", "-12V", "+3V3", "+8V"],
      wide=r"GND|\+3V3A?|\+5VA|\+12V|-12V|\+8V|PH_[LR]", half=[0.1, 0.2], light=r"\+3V3|-12V|\+3V3A", heavy=r".*_N1|.*_N2|SUM[LR]_N|IV[LR]_N|VC[LR]_I", clearance=0.15,
      classes={"0.5": r"-12V|\+8V"},
      blocks=[("Connectors", "One ribbon per voice card; the digital board's ribbon has a ground beside every signal"), ("Codec", "I2C address 0x44, clock slave. Tie MODE low = I2C. Set differential inputs"),
              ("To voices", "100 ohm and 10 uF per leg"), ("Return 1", "+-5.7 V in = full scale"), ("Return 2", ""), ("Return 3", ""), ("Return 4", ""), ("In L", "Unplugged input is grounded by the socket"), ("In R", ""),
              ("Bias", "2.5 V and 2.0 V, so the inverting stages rest exactly at the codec's 2.5 V"), ("Effects converter", "Own clock lines; makes its master clock from the bit clock"), ("Clock", "24.576 MHz"),
              ("Mix and volume", "0 V = full volume, 3.3 V = about -91 dB"), ("Outputs", "Balanced; one leg alone works for unbalanced leads"), ("Phones", "Two amplifiers per channel"),
              ("Mute", "Relays ground the sockets unless the digital board holds UNMUTE high"), ("Supplies", "5 V analog from +12 V; the resistors share the heat with the regulator"), ("Decoupling", ""), ("Test points", ""), ("Mounting", "")],
      texts=[("paraSynth audio A", 84, 90, 0.8, "F")],
      zones=[("In1.Cu", "GND"), ("In2.Cu", "+12V", [(62.0, .5), (97.5, .5), (97.5, 97.5), (.5, 97.5), (.5, 63.0), (62.0, 63.0)]), ("In2.Cu", A5, (.5, .5, 61.5, 62.5)), ("F.Cu", "GND"), ("B.Cu", "GND")],
      seeds={"U8": (72, 40), "U9": (58, 31), "U10": (80, 33), "U11": (72, 50), "U12": (78, 58), "U13": (78, 68), "U14": (8, 57)})
holes([(4, 4), (94, 4), (4, 94), (94, 94)])
SHEET, SUPPLY = {}, {}
QFP = "Package_QFP:LQFP-64-1EP_10x10mm_P0.5mm_EP6.5x6.5mm"

# ---------------------------------------------------------------- connectors
for v, (x, y) in {1: (59.1, 79.4), 2: (59.1, 90.6), 3: (24.7, 90.6), 4: (24.7, 79.4)}.items():
    cable(f"J{v}", "VOICE_ANALOG", at=idc("J", x, y, 20), label=f"VOICE {v}", **{k: f"V{v}{k}" for k in ("A_P", "A_N", "B_P", "B_N", "OUT_L", "OUT_R", "RET")})
cable("J5", "POWER_ANALOG", at=idc("J5", 87.0, 82, 10), label="FROM POWER")
cable("J6", "AUDIO", at=idc("J6", 92.4, 51, 30, horizontal=False), label="DIGITAL", P3V3="+3V3")
S = lambda ref, label, pins, block: socket(ref, "audio", label, pins, block)

# ---------------------------------------------------------------- codec
B = "Codec"
rows = """
1 VCOMAD passive L
2 AGNDAD2 power_in L
3 VCCAD2 power_in L
4 ~{RST} input L
5 OVF output L
6 LRCKAD input L
7 BCKAD input L
8 DOUT1 output L
9 DOUT2 output L
10 DOUT3 output L
11 DGND2 power_in L
12 VDD2 power_in L
13 ZERO output L
14 VCCDA1 power_in L
15 VCOMDA passive L
16 AGNDDA1 power_in L
33 AGNDDA2 power_in L
34 VCCDA2 power_in L
35 LRCKDA input L
36 BCKDA input L
37 DIN1 input L
38 DIN2 input L
39 DIN3 input L
40 DIN4 input L
41 SCKI input L
42 MC/SCL/FMT input L
43 MDI/SDA/DEMP bidirectional L
44 MDO/ADR1/MD1 passive L
45 MS/ADR0/MD0 input L
46 VDD1 power_in L
47 DGND1 power_in L
48 MODE input L
49 VCCAD1 power_in R
50 AGNDAD1 power_in R"""
for ch in range(1, 7):                                  # 51 VIN1-, 52 VIN1+, ... with the two references after channel 4
    p = 49 + 2 * ch + (2 if ch > 4 else 0)
    rows += f"\n{p} VIN{ch}- input R\n{p + 1} VIN{ch}+ input R"
    if ch == 4:
        rows += "\n59 VREFAD1 passive R\n60 VREFAD2 passive R"
for ch in range(8, 0, -1):                              # 17 VOUT8+, 18 VOUT8-, ... 31 VOUT1+, 32 VOUT1-
    rows += f"\n{33 - 2 * ch} VOUT{ch}+ output R\n{34 - 2 * ch} VOUT{ch}- output R"
SHEET["PCM3168A"] = ic("PCM3168A", rows + "\n65 EP power_in L", "6-in 8-out 24-bit codec")
pins = {1: "VCOMAD", 2: "GND", 3: A5, 4: "CODEC_RST", 5: None, 6: "LRCK", 7: "BCLK", 8: "DO1", 9: "DO2", 10: None, 11: "GND", 12: "+3V3", 13: None, 14: A5, 15: "VCOMDA", 16: "GND",
        33: "GND", 34: A5, 35: "LRCK", 36: "BCLK", 37: "DIN1", 38: "DIN2", 39: "GND", 40: "GND", 41: "SCKI", 42: "SCL", 43: "SDA", 44: "GND", 45: "GND", 46: "+3V3", 47: "GND", 48: "GND",
        49: A5, 50: "GND", 59: "VREF1", 60: "VREF2", 65: "GND"}
names = SHEET["PCM3168A"]
num = {n: int(p) for p, n in names.items()}
for ch in range(1, 7):
    pins[num[f"VIN{ch}-"]], pins[num[f"VIN{ch}+"]] = f"IN{ch}M", f"IN{ch}P"
for ch in range(1, 9):
    pins[num[f"VOUT{ch}+"]], pins[num[f"VOUT{ch}-"]] = f"DA{ch}P", f"DA{ch}N"
add("U1", "paraSynth:PCM3168A", QFP, "PCM3168A", pins, B, mpn="PCM3168APAPR", at=(36, 50, 0))
heatpad("GND", 36, 50, 5, 1.2)
SUPPLY["PCM3168A"] = {3: A5, 14: A5, 34: A5, 49: A5, 12: "+3V3", 46: "+3V3", 2: "GND", 11: "GND", 16: "GND", 33: "GND", 47: "GND", 50: "GND", 65: "GND", 48: "GND"}
for p_, n in ((3, A5), (14, A5), (34, A5), (49, A5), (12, "+3V3"), (46, "+3V3")):
    decouple("U1", p_, n, "1u", block=B)
for p_, n in ((1, "VCOMAD"), (15, "VCOMDA"), (59, "VREF1"), (60, "VREF2")):
    C("10u", n, "GND", B, near=("U1", p_), fp=C0805)
for n in (A5, A5, "+3V3"):
    C("22u", n, "GND", B, fp=C0805)
R("10k", "CODEC_RST", "GND", B); R("33R", "DO1", "DOUT1", B, near=("U1", 8)); R("33R", "DO2", "DOUT2", B, near=("U1", 9))

# ---------------------------------------------------------------- converter outputs to the voice cards: DAC 2n-1 = filter 1 input A, DAC 2n = input B
B = "To voices"
legs = [(f"DA{ch}{s}", f"V{(ch + 1) // 2}{'AB'[(ch + 1) % 2]}_{s}") for ch in range(8, 0, -1) for s in "PN"]      # in codec pin order, 17 to 32
for k in range(0, 16, 4):
    q = {}
    for i, (src, dst) in enumerate(legs[k:k + 4]):
        q.update({i + 1: src, 8 - i: "C" + src})
        C("10u", "C" + src, dst, B, fp=C0805)
    add(nxt("RN"), "Device:R_Pack04", "Resistor_SMD:R_Array_Convex_4x0603", "100R x4", q, B)

# ---------------------------------------------------------------- returns and external inputs
S("J7", "In L", {"T": "XL_T", "TN": "GND", "S": "GND", "SN": None}, "In L")
S("J8", "In R", {"T": "XR_T", "TN": "GND", "S": "GND", "SN": None}, "In R")
for ch in range(1, 7):
    B, u = (f"Return {ch}" if ch < 5 else "In " + "LR"[ch - 5]), f"U{ch + 1}"
    if ch < 5:
        R("20k", f"V{ch}RET", f"A{ch}_N1", B)
    else:
        s = "LR"[ch - 5]
        R("10k", f"X{s}_T", f"X{s}_M", B); C("220p", f"X{s}_M", "GND", B); R("10k", f"X{s}_M", f"A{ch}_N1", B)
    add(u, "Amplifier_Operational:OPA1678", SO8, "OPA1678", {3: "VB20", 2: f"A{ch}_N1", 1: f"A{ch}_M", 5: "VB25", 6: f"A{ch}_N2", 7: f"A{ch}_P", 8: A5, 4: "GND"}, B)
    decouple(u, 8, A5, block=B)
    R("4k99", f"A{ch}_N1", f"A{ch}_M", B); C("680p", f"A{ch}_N1", f"A{ch}_M", B)
    R("4k99", f"A{ch}_M", f"A{ch}_N2", B); R("4k99", f"A{ch}_N2", f"A{ch}_P", B); C("100p", f"A{ch}_N2", f"A{ch}_P", B)
    R("47R", f"A{ch}_M", f"IN{ch}M", B); R("47R", f"A{ch}_P", f"IN{ch}P", B)
    C("10n C0G", f"IN{ch}M", f"IN{ch}P", B, near=("U1", num[f"VIN{ch}+"]), fp=C0805)
B = "Bias"
R("10k", A5, "VB25", B); R("10k", "VB25", "GND", B); C("10u", "VB25", "GND", B, fp=C0805)
R("30k", A5, "VB20", B); R("20k", "VB20", "GND", B); C("10u", "VB20", "GND", B, fp=C0805)

# ---------------------------------------------------------------- effects converter
B = "Effects converter"
A3 = "+3V3A"
SHEET["PCM5102A"] = "CPVDD CAPP CPGND CAPM VNEG OUTL OUTR AVDD AGND DEMP FLT SCK BCK DIN LRCK FMT XSMT LDOO DGND DVDD"          # TI SLAS859C
SUPPLY["PCM5102A"] = {1: A3, 8: A3, 20: A3, 3: "GND", 9: "GND", 19: "GND"}
add("U13", "Audio:PCM5102A", TS20, "PCM5102A", {1: A3, 2: "FX_CP", 3: "GND", 4: "FX_CM", 5: "FX_NEG", 6: "FXL_O", 7: "FXR_O", 8: A3, 9: "GND", 10: "GND", 11: "GND", 12: "GND",
    13: "FX_BCK", 14: "FX_DIN", 15: "FX_LRCK", 16: "GND", 17: A3, 18: "FX_LDO", 19: "GND", 20: A3}, B, mpn="PCM5102APWR")
for p_ in (1, 8, 20):
    decouple("U13", p_, A3, block=B)
C("10u", A3, "GND", B, fp=C0805); C("10u", A3, "GND", B, fp=C0805)
C("2u2", "FX_CP", "FX_CM", B); C("2u2", "FX_NEG", "GND", B); C("100n", "FX_LDO", "GND", B)
for s in "LR":
    R("470R", f"FX{s}_O", f"FX{s}", B); C("2n2", f"FX{s}", "GND", B)

# ---------------------------------------------------------------- clock
B = "Clock"
add("Y1", "Oscillator:ASE-xxxMHz", "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm", "24.576 MHz", {1: "+3V3", 2: "GND", 3: "OSC", 4: "+3V3"}, B, mpn="ASE-24.576MHZ-LC-T", at=(50.5, 51.5, 0))
decouple("Y1", 4, "+3V3", block=B)
R("33R", "OSC", "SCKI", B)
add("U16", "74xGxx:74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "74LVC2G17", {1: "OSC", 6: "MCLK_B", 3: "GND", 4: None, 2: "GND", 5: "+3V3"}, B, at=(56.5, 51.5, 0))
decouple("U16", 5, "+3V3", block=B); R("33R", "MCLK_B", "MCLK", B)

# ---------------------------------------------------------------- mix, volume
B = "Mix and volume"
for s in "LR":
    for v in range(1, 5):
        R("20k", f"V{v}OUT_{s}", f"SUM{s}_N", B)
    R("4k7", f"FX{s}", f"SUM{s}_N", B)
    R("10k", f"SUM{s}_N", f"SUM{s}", B); C("100p", f"SUM{s}_N", f"SUM{s}", B)
    C("22u", f"SUM{s}", f"VC{s}_C", B, fp=C0805); R("10k", f"VC{s}_C", f"VC{s}_I", B)
    R("110R", f"VC{s}_I", f"VC{s}_Z", B); C("2n2", f"VC{s}_Z", "GND", B)
    R("10k", f"IV{s}_N", f"HOT{s}", B); C("100p", f"IV{s}_N", f"HOT{s}", B)
    R("470R", f"VOL{s}_D", f"VOL{s}", B); C("10u", f"VOL{s}", "GND", B, fp=C0805)
add("U8", "Amplifier_Operational:OPA1679", SO14, "OPA1679", {1: "SUML", 2: "SUML_N", 3: "GND", 7: "SUMR", 6: "SUMR_N", 5: "GND", 8: "HOTR", 9: "IVR_N", 10: "GND", 14: "HOTL", 13: "IVL_N", 12: "GND", 4: "+12V", 11: "-12V"}, B)
SHEET["SSI2162"] = ic("SSI2162", """
2 IIN1 input L
9 IIN2 input L
3 VC1 input L
8 VC2 input L
1 MODE passive L
4 IOUT1 output R
7 IOUT2 output R
10 V+ power_in R
5 GND power_in R
6 V- power_in R""", "Dual voltage-controlled amplifier")                    # SSI datasheet rev 1.2, pin table
add("U11", "paraSynth:SSI2162", "Package_SO:SSOP-10_3.9x4.9mm_P1.00mm", "SSI2162", {1: None, 2: "VCL_I", 3: "VOLL", 4: "IVL_N", 5: "GND", 6: "-12V", 7: "IVR_N", 8: "VOLR", 9: "VCR_I", 10: "+12V"}, B, mpn="SSI2162SS-RT", hand=True)
SHEET["MCP4728"] = "VDD SCL SDA ~{LDAC} RDY/~{BSY} VOUTA VOUTB VOUTC VOUTD VSS"                                             # Microchip DS22187E page 2
add("U12", "Analog_DAC:MCP4728", "Package_SO:MSOP-10_3x3mm_P0.5mm", "MCP4728", {1: "+3V3", 2: "SCL", 3: "SDA", 4: "GND", 5: None, 6: "VOLL_D", 7: "VOLR_D", 8: None, 9: None, 10: "GND"}, B, mpn="MCP4728T-E/UN")
SUPPLY.update({"SSI2162": {10: "+12V", 6: "-12V", 5: "GND"}, "MCP4728": {1: "+3V3", 10: "GND"}, "OPA1679": {4: "+12V", 11: "-12V"}, "OPA1678": {8: "+5VA|+12V", 4: "GND|-12V"},
               "74LVC2G17": {5: "+3V3", 2: "GND"}})
SHEET["OPA1678"] = {"1": "", "2": "-", "3": "+", "4": "V-", "5": "+", "6": "-", "7": "", "8": "V+"}
SHEET["OPA1679"] = {"1": "", "2": "-", "3": "+", "4": "V+", "5": "+", "6": "-", "7": "", "8": "", "9": "-", "10": "+", "11": "V-", "12": "+", "13": "-", "14": ""}
for u, p_, n in (("U8", 4, "+12V"), ("U8", 11, "-12V"), ("U9", 4, "+12V"), ("U9", 11, "-12V"), ("U10", 8, "+12V"), ("U10", 4, "-12V"), ("U11", 10, "+12V"), ("U11", 6, "-12V"), ("U12", 1, "+3V3")):
    decouple(u, p_, n)

# ---------------------------------------------------------------- outputs
B = "Outputs"
S("J10", "Out L", {"T": "OL_T", "TN": None, "R": "OL_R", "RN": None, "S": "GND", "SN": None}, B)
S("J11", "Out R", {"T": "OR_T", "TN": None, "R": "OR_R", "RN": None, "S": "GND", "SN": None}, B)
S("J9", "Phones", {"T": "PJ_L", "TN": None, "R": "PJ_R", "RN": None, "S": "GND", "SN": None}, "Phones")
add("U10", "Amplifier_Operational:OPA1678", SO8, "OPA1678", {3: "GND", 2: "INVL_N", 1: "COLDL", 5: "GND", 6: "INVR_N", 7: "COLDR", 8: "+12V", 4: "-12V"}, B)
for s in "LR":
    R("10k", f"HOT{s}", f"INV{s}_N", B); R("10k", f"INV{s}_N", f"COLD{s}", B); C("22p", f"INV{s}_N", f"COLD{s}", B)
    R("100R", f"HOT{s}", f"HR{s}", B, fp=R1206); R("100R", f"COLD{s}", f"CR{s}", B, fp=R1206)
B = "Phones"
fol = {(1, 2, 3): ("L", 1), (7, 6, 5): ("L", 2), (8, 9, 10): ("R", 1), (14, 13, 12): ("R", 2)}
q = {4: "+12V", 11: "-12V"}
for (o, n, p_), (s, k) in fol.items():
    q.update({o: f"PF{s}{k}", n: f"PF{s}{k}", p_: f"HOT{s}"})
    R("47R", f"PF{s}{k}", f"PH_{s}", B, fp=R1206)
add("U9", "Amplifier_Operational:OPA1679", SO14, "OPA1679", q, B)

# ---------------------------------------------------------------- mute: at rest 3-2 and 6-7 are closed, so every socket is grounded (Omron G6K drawing)
B = "Mute"
for k, (a, an, b, bn) in {"K1": ("OL_T", "HRL", "OL_R", "CRL"), "K2": ("OR_T", "HRR", "OR_R", "CRR"), "K3": ("PJ_L", "PH_L", "PJ_R", "PH_R")}.items():
    add(k, "Relay:G6K-2", "Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y", "G6K-2F-Y 12V", {1: "+12V", 8: "RLY", 3: a, 4: an, 2: "GND", 6: b, 5: bn, 7: "GND"}, B, mpn="G6K-2F-Y DC12")
add("Q1", "Transistor_BJT:MMBT3904", S23, "MMBT3904", {1: "MU_B", 2: "GND", 3: "RLY"}, B)
R("1k", "UNMUTE", "MU_B", B); R("10k", "UNMUTE", "GND", B)
add("D1", "Device:D", "Diode_SMD:D_SOD-123", "1N4148W", {1: "+12V", 2: "RLY"}, B)

# ---------------------------------------------------------------- supplies
B = "Supplies"
R("30R", "+12V", "+8V", B, fp=R2512); R("30R", "+12V", "+8V", B, fp=R2512)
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
add("U14", "paraSynth:TPS7A4701", "Package_DFN_QFN:Texas_RGW0020A_VQFN-20-1EP_5x5mm_P0.65mm_EP3.15x3.15mm", "TPS7A4701", {15: "+8V", 16: "+8V", 13: "+8V", 14: "NR5", 7: "GND", 21: "GND", 1: A5, 20: A5, 3: A5,
    4: None, 5: None, 6: "GND", 8: None, 9: None, 10: "GND", 11: None, 12: None, 2: None, 17: None, 18: None, 19: None}, B, mpn="TPS7A4701RGWR", at=(9, 57, 1))
heatpad("GND", 9, 57)
SUPPLY["TPS7A4701"] = {15: "+8V", 16: "+8V", 1: A5, 20: A5, 7: "GND", 21: "GND"}
C("1u", "NR5", "GND", B, near=("U14", 14))
for p_, n in ((15, "+8V"), (16, "+8V"), (1, A5), (20, A5)):
    C("10u 25V", n, "GND", B, near=("U14", p_), fp=C1206)
SHEET["TLV75533PDBV"] = "IN GND EN NC OUT"                                   # TI SBVS320, DBV package
SUPPLY["TLV75533PDBV"] = {1: A5, 2: "GND", 5: A3}
add("U15", "Regulator_Linear:TLV75533PDBV", S235, "TLV75533PDBV", {1: A5, 2: "GND", 3: A5, 4: None, 5: A3}, B, mpn="TLV75533PDBVR")
decouple("U15", 1, A5, "1u", block=B); decouple("U15", 5, A3, "1u", block=B)
for n in ("+12V", "+12V", "-12V", "-12V"):
    C("10u 25V", n, "GND", B, fp=C1206)
C("22u", "+3V3", "GND", B, fp=C0805)
for n in ("GND", "+12V", "-12V", A5, A3, "+3V3"):
    tp(n)
CATALOG = {"100R x4": ("4D03WGJ0101T5E", "4 x 100 ohm resistor array 0603x4"), "24.576 MHz": ("ASE-24.576MHZ-LC-T", "24.576 MHz CMOS oscillator 3.2 x 2.5"), "MMBT3904": ("MMBT3904", "NPN SOT-23"),
           "G6K-2F-Y 12V": ("G6K-2F-Y DC12", "Signal relay, 2 changeover contacts, 12 V")}


def extra_checks():
    """Levels worked out from the parts actually placed."""
    from catalog import ohms
    res = {}
    for p in PARTS.values():
        if p.sym == "Device:R":
            res.setdefault(frozenset(p.pins.values()), []).append(ohms(p.value))
    r = lambda a, b: 1 / sum(1 / x for x in res[frozenset((a, b))])
    bad = []
    leg = 0.4 * 5 / 2 * 2 ** .5                                             # each codec input leg at full scale, volts peak
    for ch in range(1, 7):
        rin = r(f"V{ch}RET", f"A{ch}_N1") if ch < 5 else r(f"X{'LR'[ch - 5]}_T", f"X{'LR'[ch - 5]}_M") + r(f"X{'LR'[ch - 5]}_M", f"A{ch}_N1")
        g = r(f"A{ch}_N1", f"A{ch}_M") / rin
        fs = leg / g
        rest = 5 * r("VB20", "GND") / (r("VB20", "GND") + r(A5, "VB20")) * (1 + g)
        if not (5.4 < fs < 6 and abs(rest - 2.5) < .03):
            bad.append(f"input {ch}: full scale {fs:.2f} V, rest {rest:.2f} V")
    voice = r("SUML_N", "SUML") / r("V1OUT_L", "SUML_N")
    fx = r("SUML_N", "SUML") / (r("FXL_O", "FXL") + r("FXL", "SUML_N")) * 2.1 * 2 ** .5
    ivca = 10.5e3 / r("VCL_C", "VCL_I")                                    # mA
    vol = 3.3 * 5 / (5 + r("VOLL_D", "VOLL") / 1000) / .033
    reg = 1.4 + sum(v for k, v in {4: 6.4, 5: 6.4, 6: 3.2, 8: 1.6, 9: .8, 10: .4, 11: .2, 12: .1}.items() if PARTS["U14"].pins[str(k)] == "GND")
    vin = 12 - .30 * r("+12V", "+8V")
    print(f"inputs full scale {fs:.2f} V peak, rest {rest:.3f} V; one voice at 5 V gives {5 * voice:.1f} V per output leg, effects up to {fx:.1f} V; volume chip input at most {ivca:.2f} mA; "
          f"quietest setting -{vol:.0f} dB; analog supply {reg:.1f} V from at least {vin:.1f} V")
    if ivca > 1.8 or abs(reg - 5) > .01 or vin < 6:
        bad.append("levels or supply")
    return bad
