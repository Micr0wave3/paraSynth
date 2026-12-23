"""Ten knobs read through one 16-way switch. Six identical boards share one ribbon; a solder bridge picks each board's line."""
from parts import *
board("knob-board", "Knob board", 98, 80, flags=["GND", "+3V3A"], wide=r"GND|\+3V3A", half=[0.1, 0.2],
      blocks=[("Connectors", "Shared ribbon, on the back"), ("Knobs", "10 k linear, across the converter's own reference"), ("Switch and buffer", "Channel 10 reads zero, 11 reads full scale"),
              ("Board number", "Bridge exactly one pad pair per board"), ("Decoupling", ""), ("Mounting", "")],
      seeds={"U1": (24, 40), "U2": (74, 38)}, heavy="MUX|W_.*",
      texts=[("paraSynth knobs rev A", 49, 77.6, 1.0, "B"), ("Bridge one: knob group 0-5", 82, 47.5, 0.9, "F")])
holes(panel_holes("knobs 1T"))
cable("J1", "KNOBS", at=idc("J1", 49, 40, 16, side="B"), side="B", label="KNOB BUS", P3V3A="+3V3A")
ks = sorted(panel_items("knobs 1T"), key=lambda c: (c[2], c[1]))
assert len(ks) == 10
W = [f"W_{i}" for i in range(10)]
for i, (_, x, y) in enumerate(ks):
    # pins face the front edge: 1 = fully left (0 V), 2 = wiper, 3 = fully right (full scale)
    add(f"RV{i + 1}", "Device:R_Potentiometer_MountingPin", "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical", "RK09K 10k",
        {1: "GND", 2: W[i], 3: "+3V3A", "MP": "GND"}, "Knobs", at=(round(x - 2.5, 3), round(y + 7.5, 3), 1), hand=True)
    C("100n", W[i], "GND", "Knobs", near=(f"RV{i + 1}", "2"))
ch = W + ["GND", "+3V3A", "GND", "GND", "GND", "GND"]
pin = dict(zip([9, 8, 7, 6, 5, 4, 3, 2, 23, 22, 21, 20, 19, 18, 17, 16], ch))
add("U1", "74xx:CD74HC4067M", "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm", "CD74HC4067", {**pin, 1: "MUX", 10: "S0", 11: "S1", 14: "S2", 13: "S3", 15: "GND", 12: "GND", 24: "+3V3A"}, "Switch and buffer")
add("U2", "Amplifier_Operational:MCP6001-OT", S235, "MCP6001", {1: "BUF", 2: "GND", 3: "MUX", 4: "BUF", 5: "+3V3A"}, "Switch and buffer")
R("1k", "BUF", "AOUT", "Switch and buffer")
decouple("U1", 24, "+3V3A"); decouple("U2", 5, "+3V3A")
C("10u", "+3V3A", "GND", "Decoupling", fp=C0805)
for i in range(6):
    add(f"JP{i + 1}", "Jumper:SolderJumper_2_Open", "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", str(i), {1: "AOUT", 2: f"AN{i}"}, "Board number", at=(71 + i * 4.4, 44, 1))
