"""Carries the plug-in screen module and the six push encoders, and passes the panel chain on."""
from parts import *
M = MECH["screen_module"]
b = next(x for x in MECH["boards"] if x["name"] == "screen")
mx, my = M["x"] - b["x"], b["h"] - (M["y"] - b["y"]) - M["h"]          # module's top left corner on this board
board("screen-board", "Screen and encoders", 98, 80, flags=["GND", "+5V", "+3V3"], wide=r"GND|\+5V", half=[0.1, 0.2], light=r"\+3V3|\+5V",
      blocks=[("Connectors", "From the digital board, and on to the function buttons; both on the back"), ("Screen", "MSP2807 module, soldered by its 14 pins"),
              ("Encoders", "Low = closed; 10 k pull-up and 10 nF on every contact"), ("Decoupling", ""), ("Mounting", "")],
      seeds={"U1": (22, 46), "U2": (49, 46), "U3": (74, 46), "U4": (30, 30)}, texts=[("paraSynth screen rev A", 49, 77.6, 1.0, "B")])
holes(panel_holes("screen"))
holes([(mx + 3, my + 3), (mx + 79.08, my + 3)])       # the module's two rear screw holes; the front two are too close to the encoders
cable("J1", "SCREEN", at=idc("J1", 40, 20, 20, side="B"), side="B", label="DIGITAL", P5="+5V", P3V3="+3V3", SDATA="SOUT", LEDDATA="LED_THRU")
cable("J2", "PANEL", at=idc("J2", 73, 20, 10, side="B"), side="B", label="OUT", P5="+5V", P3V3="+3V3", SDATA="SIN", LEDDATA="LED_THRU")
# pin 1 is at the end nearest the encoders, pin 14 at the rear (module drawing v1.0, front view turned a quarter left)
add("J3", "Connector_Generic:Conn_01x14", "Connector_PinHeader_2.54mm:PinHeader_1x14_P2.54mm_Vertical", "MSP2807 screen",
    {1: "+5V", 2: "GND", 3: "LCD_CS", 4: "LCD_RST", 5: "LCD_DC", 6: "LCD_MOSI", 7: "LCD_SCK", 8: "LCD_BL", **{i: None for i in range(9, 15)}},
    "Screen", at=(round(M["header_x"] - b["x"], 3), round(my + M["h"] - 8.49, 3), 2), hand=True)
R("10k", "LCD_CS", "+3V3", "Screen"); R("10k", "LCD_BL", "GND", "Screen")             # screen idle and dark until driven
R("10k", "SIN", "GND", "Encoders")
R("100R", "CLK", "CLK_F", "Encoders"); C("100p", "CLK_F", "GND", "Encoders", near=("U4", 1))
R("100R", "LATCH", "LATCH_F", "Encoders"); C("100p", "LATCH_F", "GND", "Encoders", near=("U4", 3))
add("U4", "74xGxx:74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "74LVC2G17", {1: "CLK_F", 6: "CLK_B", 3: "LATCH_F", 4: "LATCH_B", 2: "GND", 5: "+3V3"}, "Encoders")
en = sorted((c for c in panel_items("screen") if c[0].startswith("Enc")), key=lambda c: c[1])
assert len(en) == 6
sig = [f"E{i + 1}{s}" for i in range(6) for s in ("A", "B", "S")]
for k, (u, ds, qh) in enumerate((("U1", "Q2", "QH"), ("U2", "Q3", "Q2"), ("U3", "SIN", "Q3"))):
    v = sig[k * 6:k * 6 + 6] + ["GND", "GND"]
    add(u, "74xx:74HC165", TS16, "74HC165", {1: "LATCH_B", 2: "CLK_B", 15: "GND", 10: ds, 9: qh, 7: None, 16: "+3V3", 8: "GND",
        **dict(zip([11, 12, 13, 14, 3, 4, 5, 6], v))}, "Encoders")
    decouple(u, 16, "+3V3")
R("47R", "QH", "SOUT", "Encoders")
decouple("U4", 5, "+3V3")
for i, (_, x, y) in enumerate(en):
    add(f"ENC{i + 1}", "Device:RotaryEncoder_Switch_MP", "paraSynth:EC11E_Switch_TightCourtyard", "EC11E",
        {"A": f"E{i + 1}A", "B": f"E{i + 1}B", "C": "GND", "S1": f"E{i + 1}S", "S2": "GND", "MP": "GND"}, "Encoders", at=(round(x - 2.5, 3), round(y + 7.5, 3), 1), hand=True)
for i in range(0, 18, 4):
    pull4(sig[i:i + 4], "+3V3", "Encoders")
for s in sig:
    C("10n", s, "GND", "Encoders")
C("10u 25V", "+5V", "GND", "Decoupling", fp=C1206); C("10u", "+3V3", "GND", "Decoupling", fp=C0805)
