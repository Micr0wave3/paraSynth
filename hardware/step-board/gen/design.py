"""Four sequencer steps: a push button and a colour light each. Four of these boards sit side by side."""
from parts import *
board("step-board", "Step buttons", 98, 28, flags=["GND", "+5V", "+3V3"], wide=r"GND|\+5V", half=[0.1, 0.2], light=r"\+3V3",
      blocks=[("Connectors", "In from the previous board, out to the next; both on the back"), ("Buttons", "Read by a shift register; low = pressed"),
              ("Lights", "Daisy chain, 5 V data"), ("Decoupling", ""), ("Mounting", "")],
      seeds={"U1": (44, 20), "U2": (56, 20)}, texts=[("paraSynth steps rev A", 49, 26.4, 1.0, "B")])
holes(panel_holes("steps 1"))
cable("J1", "PANEL", at=idc("J1", 74.5, 13, 10, side="B"), side="B", label="IN", P5="+5V", P3V3="+3V3", CLK="CLK", LATCH="LATCH", SDATA="SOUT", LEDDATA="LED_IN")
cable("J2", "PANEL", at=idc("J2", 23.5, 13, 10, side="B"), side="B", label="OUT", P5="+5V", P3V3="+3V3", CLK="CLK", LATCH="LATCH", SDATA="SIN", LEDDATA="LED_OUT")
R("10k", "SIN", "GND", "Buttons")                       # quiet input on the last board in the chain
R("100R", "CLK", "CLK_F", "Buttons"); C("100p", "CLK_F", "GND", "Buttons", near=("U2", 1))
R("100R", "LATCH", "LATCH_F", "Buttons"); C("100p", "LATCH_F", "GND", "Buttons", near=("U2", 3))
add("U2", "74xGxx:74LVC2G17", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "74LVC2G17", {1: "CLK_F", 6: "CLK_B", 3: "LATCH_F", 4: "LATCH_B", 2: "GND", 5: "+3V3"}, "Buttons")
add("U1", "74xx:74HC165", TS16, "74HC165", {1: "LATCH_B", 2: "CLK_B", 15: "GND", 10: "SIN", 9: "QH", 7: None, 16: "+3V3", 8: "GND",
    11: "B1", 12: "B2", 13: "B3", 14: "B4", 3: "GND", 4: "GND", 5: "GND", 6: "GND"}, "Buttons")
R("47R", "QH", "SOUT", "Buttons")
pull4(["B1", "B2", "B3", "B4"], "+3V3", "Buttons")
decouple("U1", 16, "+3V3"); decouple("U2", 5, "+3V3")
led = ["LED_IN", "LD1", "LD2", "LD3", "LED_OUT"]
for i, (_, x, y) in enumerate(sorted((c for c in panel_items("steps 1")), key=lambda c: -c[1])):     # the chain enters at the right
    add(f"SW{i + 1}", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", "Tact 6x6x5", {1: f"B{i + 1}", 2: "GND"}, "Buttons", at=(x, y, 0))
    add(f"D{i + 1}", "LED:SK6812MINI", "LED_SMD:LED_SK6812MINI_PLCC4_3.5x3.5mm_P1.75mm", "SK6812MINI", {1: led[i + 1], 2: "GND", 3: led[i], 4: "+5V"}, "Lights", at=(x, y - 5.9, 0))
    decouple(f"D{i + 1}", 4, "+5V")
C("10u 25V", "+5V", "GND", "Decoupling", fp=C1206); C("10u 25V", "+5V", "GND", "Decoupling", fp=C1206)
SHEET = {"SK6812MINI": "DOUT VSS DIN VDD"}
SUPPLY = {"SK6812MINI": {4: "+5V", 2: "GND"}}
