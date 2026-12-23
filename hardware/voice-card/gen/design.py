"""paraSynth voice card: the single source for parts, values and connections.

Everything else (schematic, board, simulation, parts list) is generated from PARTS.
"""
from collections import namedtuple, OrderedDict

Part = namedtuple("Part", "ref sym fp value pins block near mpn")
PARTS = OrderedDict()

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
SO14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
SO16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
TS16 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"
_n = {}


def add(ref, sym, fp, value, pins, block, near=None, mpn=""):
    assert ref not in PARTS, ref
    PARTS[ref] = Part(ref, sym, fp, value, {str(k): v for k, v in pins.items()}, block, near, mpn)


def _next(p):
    _n[p] = _n.get(p, 0) + 1
    return f"{p}{_n[p]}"


def R(value, a, b, block, near=None):
    add(_next("R"), "Device:R", R0603, value, {1: a, 2: b}, block, near)


def C(value, a, b, block, near=None, fp=C0603):
    add(_next("C"), "Device:C", fp, value, {1: a, 2: b}, block, near)


def decouple(ref, pin, net, value="100n"):
    """100 nF from a supply pin to ground, placed next to that pin."""
    C(value, net, "GND", "Decoupling", near=(ref, str(pin)))


def opamp(ref, units, block):
    """units: four (out, inn, inp) tuples for amplifiers A-D."""
    m = [(1, 2, 3), (7, 6, 5), (8, 9, 10), (14, 13, 12)]
    pins = {4: "+12V", 11: "-12V"}
    for (o, n, p), (no, nn, np_) in zip(m, units):
        pins.update({o: no, n: nn, p: np_})
    add(ref, "Amplifier_Operational:OPA1679", SO14, "OPA1679", pins, block, mpn="OPA1679IDR")
    decouple(ref, 4, "+12V")
    decouple(ref, 11, "-12V")


# ---------------------------------------------------------------- connectors
# Ribbon conductors run 1,2,3...; ground sits between signals.
add("J1", "Connector_Generic:Conn_02x10_Odd_Even", "Connector_IDC:IDC-Header_2x10_P2.54mm_Vertical",
    "ANALOG 20-way", {
        1: "A_P", 2: "A_N", 3: "GND", 4: "B_P", 5: "B_N", 6: "GND", 7: "OUT_L", 8: "GND",
        9: "OUT_R", 10: "GND", 11: "RET", 12: "GND", 13: "GND", 14: "GND", 15: "GND",
        16: "+12V_IN", 17: "+12V_IN", 18: "GND", 19: "-12V_IN", 20: "-12V_IN"}, "Connectors")
add("J2", "Connector_Generic:Conn_02x07_Odd_Even", "Connector_IDC:IDC-Header_2x07_P2.54mm_Vertical",
    "DIGITAL 14-way", {
        1: "SCLK", 2: "GND", 3: "SDI", 4: "GND", 5: "SDO", 6: "GND", 7: "CS_DAC", 8: "GND",
        9: "CS_SW", 10: "GND", 11: "SDA", 12: "SCL", 13: "+3V3", 14: "GND"}, "Connectors")

# -------------------------------------------------------------------- power
FB = "Inductor_SMD:L_0805_2012Metric"
add("FB1", "Device:FerriteBead", FB, "600R@100MHz", {1: "+12V_IN", 2: "+12V"}, "Power")
add("FB2", "Device:FerriteBead", FB, "600R@100MHz", {1: "-12V_IN", 2: "-12V"}, "Power")
C("10u 25V", "+12V", "GND", "Power", fp=C1206)
C("10u 25V", "GND", "-12V", "Power", fp=C1206)
add("U12", "Regulator_Linear:L78L05_SOT89", "Package_TO_SOT_SMD:SOT-89-3", "78L05",
    {3: "+12V", 2: "GND", 1: "+5VA"}, "Power")
C("330n", "+12V", "GND", "Power", near=("U12", "3"))
C("10u 25V", "+5VA", "GND", "Power", near=("U12", "1"), fp=C1206)
C("10u 25V", "+3V3", "GND", "Power", near=("J2", "13"), fp=C1206)

# --------------------------------------------------- receivers from the codec
B = "Receivers"
for ch in "AB":
    R("10k", f"{ch}_P", f"RX{ch}_INP", B)
    R("10k", f"RX{ch}_INP", "GND", B)
    C("220p", f"RX{ch}_INP", "GND", B)
    R("10k", f"{ch}_N", f"RX{ch}_INN", B)
    R("10k", f"RX{ch}_INN", f"RX{ch}", B)
    C("220p", f"RX{ch}_INN", f"RX{ch}", B)

# -------------------------------------------------- filter 1: SSI2144 ladder
B = "Filter 1"
add("U1", "Audio:SSI2144", "Package_SO:SSOP-16_3.9x4.9mm_P0.635mm", "SSI2144", {
    1: "F1_INP", 2: "F1_INN", 3: "F1_IOUT", 4: "F1_C4A", 5: "F1_C4B", 6: "F1_C3A", 7: "F1_C3B",
    8: "-12V", 9: "GND", 10: "F1_C2B", 11: "F1_C2A", 12: "F1_C1B", 13: "F1_C1A",
    14: "F1_Q", 15: "F1_FC", 16: "+12V"}, B, mpn="SSI2144SS-TU")
decouple("U1", 16, "+12V")
decouple("U1", 8, "-12V")
R("15k", "RXA", "F1_INP", B)
R("200R", "F1_INP", "GND", B)
R("200R", "F1_INN", "GND", B)
C("3n3", "F1_INP", "F1_INN", B)
C("6n8", "F1_C1A", "F1_C1B", B)
C("6n8", "F1_C2A", "F1_C2B", B)
C("6n8", "F1_C3A", "F1_C3B", B)
C("560p", "F1_C4A", "F1_C4B", B)
# resonance: 5 V / 10k = 500 uA into a node held at ground
R("10k", "CV_F1_Q", "F1_Q", B)
R("499R", "F1_Q", "F1_QC", B)
C("10n", "F1_QC", "GND", B)
# cutoff: 3.6 x (2.5 V - DAC), then 100k / 1k down to +-89 mV at pin 15
R("10k", "CV_F1_FC", "FCS_INN", B)
R("36k", "FCS_INN", "FCS", B)
C("100p", "FCS_INN", "FCS", B)
R("10k", "VREF", "FCS_INP", B)
R("36k", "FCS_INP", "GND", B)
R("100k", "FCS", "F1_FC", B)
R("1k", "F1_FC", "GND", B)
# output current to voltage
R("10k", "F1_IOUT", "F1_OUT", B)
C("100p", "F1_IOUT", "F1_OUT", B)
C("10u 25V", "F1_OUT", "F1_AC", B, fp=C1206)
opamp("U4", [("RXA", "RXA_INN", "RXA_INP"), ("RXB", "RXB_INN", "RXB_INP"),
             ("F1_OUT", "F1_IOUT", "GND"), ("FCS", "FCS_INN", "FCS_INP")], "Receivers")

# ------------------------------------- filter 2: SSI2164, datasheet figure 12
B = "Filter 2"


def comp(node):
    """Input stabilising network the SSI2164 needs on every current input."""
    R("220R", node, node + "_Z", B if node.startswith("F2") else "Output VCAs")
    C("1n2", node + "_Z", "GND", B if node.startswith("F2") else "Output VCAs")


add("U2", "paraSynth:SSI2164", SO16, "SSI2164", {
    1: None, 2: "F2_I1", 3: "F2_FC", 4: "F2_O1", 5: "F2_O2", 6: "F2_FC", 7: "F2_I2", 8: "GND",
    9: "-12V", 10: "F2_I3", 11: "F2_FC", 12: "F2_O3", 13: "F2_LOOPN", 14: "F2_Q", 15: "F2_I4",
    16: "+12V"}, B, mpn="SSI2164S-TU")
decouple("U2", 16, "+12V")
decouple("U2", 9, "-12V")
R("47k", "RXB", "F2_SUM", B)
R("47k", "F1_AC", "SER_IN", B)
R("33k", "F2_SUM", "F2_HP", B)
C("4p7", "F2_SUM", "F2_HP", B)
R("33k", "F2_LOOP", "F2_SUM", B)
for i, (a, b) in enumerate([("F2_HP", "F2_UBP"), ("F2_UBP", "F2_LBP"), ("F2_LBP", "F2_LP")], 1):
    R("33k", a, f"F2_I{i}", B)
    comp(f"F2_I{i}")
    # 120p, not the datasheet's 220p: puts the fully open -3 dB point above 20 kHz instead of 14.7 kHz
    C("120p", f"F2_O{i}", b, B)
R("3k3", "F2_LP", "F2_CLAMP", B)
Z = "Diode_SMD:D_SOD-123"
add("D1", "Device:D_Zener", Z, "BZT52C2V7", {1: "F2_CLAMP", 2: "F2_ZM"}, B)
add("D2", "Device:D_Zener", Z, "BZT52C2V7", {1: "GND", 2: "F2_ZM"}, B)
R("33k", "F2_CLAMP", "F2_LOOPN", B)
R("30k", "F2_LOOPN", "F2_LOOP", B)
C("4p7", "F2_LOOPN", "F2_LOOP", B)
R("33k", "F2_UBP", "F2_DP", B)
R("33k", "F2_DP", "GND", B)
R("33k", "F2_LBP", "F2_DN", B)
R("33k", "F2_DN", "F2_DIFF", B)
C("4p7", "F2_DN", "F2_DIFF", B)
R("36k", "F2_DIFF", "F2_LOOPN", B)
R("22k", "F2_DIFF", "F2_I4", B)
comp("F2_I4")
R("33k", "F2_DIFF", "F2_LIM", B)
C("220p", "F2_DIFF", "F2_LIM", B)
R("33k", "F2_LIM", "GND", B)
add("D3", "Device:D", Z, "1N4148W", {1: "F2_LIM", 2: "F2_LIMR"}, B)
add("D4", "Device:D", Z, "1N4148W", {1: "F2_LIMR", 2: "F2_LIM"}, B)
R("330k", "F2_LIMR", "F2_LOOPN", B)
opamp("U5", [("F2_HP", "F2_SUM", "GND"), ("F2_UBP", "F2_O1", "GND"),
             ("F2_LBP", "F2_O2", "GND"), ("F2_LP", "F2_O3", "GND")], B)

# ------------------------------------------------------ mode and series switches
B = "Mode switches"
for t in ("HP", "UBP", "LBP", "LP"):
    R("33k", f"F2_{t}", f"SW_{t}", B)
R("33k", "MODE_SUM", "F2_OUT", B)
C("22p", "MODE_SUM", "F2_OUT", B)
C("10u 25V", "F2_OUT", "F2_AC", B, fp=C1206)
# Each switch steers its current to the summing node (on) or to ground (off),
# so the switch pins always sit near 0 V.
SW = "paraSynth:74HC4053"
add("U9", SW, TS16, "74HC4053", {
    14: "SW_HP", 13: "MODE_SUM", 12: "GND", 11: "EN_HP",
    15: "SW_UBP", 1: "MODE_SUM", 2: "GND", 10: "EN_UBP",
    4: "SW_LBP", 3: "MODE_SUM", 5: "GND", 9: "EN_LBP",
    6: "GND", 7: "GND", 8: "GND", 16: "+5VA"}, B, mpn="74HC4053PW,118")
add("U10", SW, TS16, "74HC4053", {
    14: "SW_LP", 13: "MODE_SUM", 12: "GND", 11: "EN_LP",
    15: "SER_IN", 1: "F2_SUM", 2: "GND", 10: "EN_SER",
    4: "GND", 3: "GND", 5: "GND", 9: "GND",
    6: "GND", 7: "GND", 8: "GND", 16: "+5VA"}, B, mpn="74HC4053PW,118")
decouple("U9", 16, "+5VA")
decouple("U10", 16, "+5VA")
opamp("U6", [("F2_LOOP", "F2_LOOPN", "GND"), ("F2_DIFF", "F2_DN", "F2_DP"),
             ("F2_OUT", "MODE_SUM", "GND"), ("RET_A", "RET_N", "GND")], "Filter 2")

# -------------------------------------------------------------- output VCAs
B = "Output VCAs"
add("U3", "paraSynth:SSI2164", SO16, "SSI2164", {
    1: None, 2: "VA_I1", 3: "VC_F1L", 4: "SUM_L", 5: "SUM_R", 6: "VC_F1R", 7: "VA_I2", 8: "GND",
    9: "-12V", 10: "VA_I3", 11: "VC_F2L", 12: "SUM_L", 13: "SUM_R", 14: "VC_F2R", 15: "VA_I4",
    16: "+12V"}, B, mpn="SSI2164S-TU")
decouple("U3", 16, "+12V")
decouple("U3", 9, "-12V")
for i, src in ((1, "F1_AC"), (2, "F1_AC"), (3, "F2_AC"), (4, "F2_AC")):
    R("20k", src, f"VA_I{i}", B)
    comp(f"VA_I{i}")
for s in "LR":
    R("20k", f"SUM_{s}", f"VO_{s}", B)
    C("100p", f"SUM_{s}", f"VO_{s}", B)
    R("100R", f"VO_{s}", f"OUT_{s}", B)
    R("20k", f"VO_{s}", "RET_N", B)
R("10k", "RET_N", "RET_A", B)
C("100p", "RET_N", "RET_A", B)
R("100R", "RET_A", "RET", B)
opamp("U7", [("VO_L", "SUM_L", "GND"), ("VO_R", "SUM_R", "GND"),
             ("SPARE1", "SPARE1", "GND"), ("SPARE2", "SPARE2", "GND")], B)

# ------------------------------------------------------------ control voltages
B = "Control"
add("U8", "paraSynth:DAC80508MRTE", "Package_DFN_QFN:Texas_RTE0016D_WQFN-16-1EP_3x3mm_P0.5mm_EP0.8x0.8mm",
    "DAC80508M", {
        1: "VREF", 2: "CV_F1_FC", 3: "CV_F1_Q", 4: "CV_F2_FC", 5: "CV_F2_Q", 6: "GND", 7: "+5VA",
        8: "CV_F1L", 9: "CV_F1R", 10: "CV_F2L", 11: "CV_F2R", 12: "CS_DAC", 13: "SCLK", 14: "SDI",
        15: "SDO_R", 16: "+3V3", 17: "GND"}, B, mpn="DAC80508MRTET")
C("1u", "+5VA", "GND", B, near=("U8", "7"))
decouple("U8", 7, "+5VA")
decouple("U8", 16, "+3V3")
C("220n", "VREF", "GND", B, near=("U8", "1"))
for cv, vc in (("CV_F2_FC", "F2_FC"), ("CV_F2_Q", "F2_Q"), ("CV_F1L", "VC_F1L"),
               ("CV_F1R", "VC_F1R"), ("CV_F2L", "VC_F2L"), ("CV_F2R", "VC_F2R")):
    R("100R", cv, vc, B)
    C("10n", vc, "GND", B)
R("47R", "SDO_R", "SDO", B)
R("100k", "CS_DAC", "+3V3", B)
R("100k", "CS_SW", "GND", B)
add("U11", "74xx:74HCT595", TS16, "74HCT595", {
    14: "SDI", 11: "SCLK", 12: "CS_SW", 13: "GND", 10: "+5VA", 16: "+5VA", 8: "GND",
    15: "EN_HP", 1: "EN_UBP", 2: "EN_LBP", 3: "EN_LP", 4: "EN_SER",
    5: None, 6: None, 7: None, 9: None}, B, mpn="74HCT595PW,118")
decouple("U11", 16, "+5VA")
add("U13", "Memory_EEPROM:24AA02-OT", "Package_TO_SOT_SMD:SOT-23-5", "24AA02",
    {1: "SCL", 2: "GND", 3: "SDA", 4: "+3V3", 5: "GND"}, B, mpn="24AA02T-I/OT")
decouple("U13", 4, "+3V3")
add("U14", "Sensor_Temperature:LM75B", "Package_SO:TSSOP-8_3x3mm_P0.65mm", "LM75B",
    {1: "SDA", 2: "SCL", 3: None, 4: "GND", 5: "GND", 6: "GND", 7: "GND", 8: "+3V3"}, B, mpn="LM75BDP,118")
decouple("U14", 8, "+3V3")
R("4k7", "SDA", "+3V3", B)
R("4k7", "SCL", "+3V3", B)

# ------------------------------------------------------- test points, mounting
for i, net in enumerate(("+12V", "-12V", "+5VA", "+3V3", "GND", "GND", "VREF", "RXA", "RXB", "FCS",
                         "CV_F1_Q", "F2_FC", "F2_Q", "VC_F1L", "VC_F1R", "VC_F2L", "VC_F2R",
                         "F1_OUT", "F2_OUT", "F2_LP", "VO_L", "VO_R"), 1):
    add(f"TP{i}", "Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", net, {1: net}, "Test points")
for i in range(1, 5):
    add(f"H{i}", "Mechanical:MountingHole", "MountingHole:MountingHole_3.2mm_M3", "M3", {}, "Mounting")


def nets():
    d = OrderedDict()
    for p in PARTS.values():
        for pin, net in p.pins.items():
            if net:
                d.setdefault(net, []).append((p.ref, pin))
    return d


if __name__ == "__main__":
    print(len(PARTS), "parts", len(nets()), "nets")
