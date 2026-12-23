"""Sixteen function buttons read by two shift registers."""
from parts import *
board("function-board", "Function buttons", 98, 80, flags=["GND", "+5V", "+3V3"], wide=r"GND|\+5V|LED_THRU", half=[0.1, 0.2], light=r"\+3V3|\+5V",
      blocks=[("Connectors", "In from the screen board, out to the step boards; both on the back"), ("Buttons", "Low = pressed"), ("Decoupling", ""), ("Mounting", "")],
      seeds={"U1": (38, 40), "U2": (60, 40), "U3": (49, 58)}, texts=[("paraSynth functions rev A", 49, 77.6, 1.0, "B")])
holes(panel_holes("functions"))
cable("J1", "PANEL", at=idc("J1", 49, 22, 10, side="B"), side="B", label="IN", P5="+5V", P3V3="+3V3", SDATA="SOUT", LEDDATA="LED_THRU")
cable("J2", "PANEL", at=idc("J2", 49, 58, 10, side="B"), side="B", label="OUT", P5="+5V", P3V3="+3V3", SDATA="SIN", LEDDATA="LED_THRU")
R("10k", "SIN", "GND", "Buttons")
R("100R", "CLK", "CLK_F", "Buttons"); C("100p", "CLK_F", "GND", "Buttons", near=("U3", 1))
R("100R", "LATCH", "LATCH_F", "Buttons"); C("100p", "LATCH_F", "GND", "Buttons", near=("U3", 3))
add("U3", "74xGxx:74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "74LVC2G17", {1: "CLK_F", 6: "CLK_B", 3: "LATCH_F", 4: "LATCH_B", 2: "GND", 5: "+3V3"}, "Buttons")
fs = sorted(panel_items("functions"), key=lambda c: (c[2], c[1]))
assert len(fs) == 16
# columns 1-2 go to U1 and 3-4 to U2, so each register sits among its own buttons
side = {0: [i for i in range(16) if i % 4 < 2], 1: [i for i in range(16) if i % 4 > 1]}
for k, (u, ds, qh) in enumerate((("U1", "MID", "QH"), ("U2", "SIN", "MID"))):
    b = [f"B{i + 1}" for i in side[k]]
    add(u, "74xx:74HC165", TS16, "74HC165", {1: "LATCH_B", 2: "CLK_B", 15: "GND", 10: ds, 9: qh, 7: None, 16: "+3V3", 8: "GND",
        **dict(zip([11, 12, 13, 14, 3, 4, 5, 6], b))}, "Buttons")
    decouple(u, 16, "+3V3")
    pull4(b[:4], "+3V3", "Buttons"); pull4(b[4:], "+3V3", "Buttons")
R("47R", "QH", "SOUT", "Buttons")
decouple("U3", 5, "+3V3")
for i, (_, x, y) in enumerate(fs):
    add(f"SW{i + 1}", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", "Tact 6x6x5", {1: f"B{i + 1}", 2: "GND"}, "Buttons", at=(x, y, 0))
C("10u", "+3V3", "GND", "Decoupling", fp=C0805)
