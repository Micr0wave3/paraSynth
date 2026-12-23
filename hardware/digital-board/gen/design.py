"""The two processors, their memories, USB, card slot, and the cables to every other board.

U1 XMOS XU316: all sound, envelopes, voice control voltages, USB to the computer. Tile 1 has the audio and voice ports, tile 0 USB, flash and the link.
U2 RP2350B: knobs, buttons, lights, screen, MIDI, USB keyboards, card, and the I2C bus (codec, volume, CV, voice cards through U7).
Port choices for USB, audio clocks and flash follow the ones XMOS's own USB audio software expects.
"""
from parts import *
V9, V8, V3 = "+0V9", "+1V8", "+3V3"
XU, RP = (37.0, 40.0), (68.0, 44.0)                      # chip centres
board("digital-board", "Processors, USB and card", 98, 98, layers=4, planes=["GND", V3, V9], flags=["GND", "+5V", V3, V9, "+3V3A", "PLL_AVDD", "+1V1", "VREG_AVDD"],
      wide=r"GND|\+3V3A?|\+1V8|\+0V9|\+1V1|PLL_AVDD|VREG_AVDD|VBUS_A", half=[0.1, 0.2], light=r"\+3V3A?|\+1V8|\+5V|\+1V1", heavy=r"XIN|XOUT|X_XO|XTI|XTO|R_XO|PLL_AVDD|FB3|FB9|UA_D[PM]|UH_D[PM]", clearance=0.15,
      classes={"0.8": r"\+5V|SW3|SW9"}, passes=60,
      blocks=[("Connectors", "Voice cards share one clock; each has its own data line, so all four update together"), ("XMOS", "XU316-1024-TQ128. Left, right and top ports 3.3 V; bottom ports, JTAG and crystal 1.8 V"), ("XMOS memory", "Flash holds the program. The RAM chip holds long delays"),
              ("XMOS clock and reset", "Held in reset until 3.3 V is good; the RP2350 can also reset it"), ("XMOS debug", "XMOS's small 1.8 V header: XTAG4 or newer only"), ("Audio cable", "33 ohm at the source of every fast line"),
              ("Voice fan-out", "One driver output per card"), ("RP2350", "Regulator parts and layout as in Raspberry Pi's hardware guide"), ("RP2350 memory", "Hold BOOT while powering up to load by USB"), ("Panel", "Lights need 5 V data"),
              ("I2C", "Voice cards share addresses, so each sits behind its own switch channel (mux 0x70)"), ("USB computer", "Self-powered: only senses the 5 V"), ("USB host", "500 mA switch, off until the firmware is running"), ("Card", ""),
              ("+3.3 V", "0.6 x (1 + 45.3/10) = 3.32 V. Starts after 1.8 V"), ("+0.9 V", "0.6 x (1 + 10/20) = 0.900 V. Starts after 3.3 V"), ("+1.8 V", "First rail up"), ("Decoupling", ""), ("Test points", ""), ("Mounting", "")],
      texts=[("paraSynth digital A", 78, 70, 0.8, "F")],
      zones=[("In1.Cu", "GND"), ("In2.Cu", V3), ("In2.Cu", V9, [(26.0, 28.8), (42.5, 28.8), (42.5, 32.6), (36.1, 32.6), (36.1, 34.3), (42.5, 34.3), (42.5, 42.1), (44.2, 42.1), (44.2, 37.2), (48.2, 37.2), (48.2, 51.2), (41.2, 51.2), (41.2, 50.0), (39.6, 50.0), (39.6, 51.2), (36.0, 51.2), (36.0, 48.7), (34.4, 48.7), (34.4, 45.7), (32.8, 45.7), (32.8, 51.2), (29.5, 51.2), (29.5, 59.2), (26.8, 59.2), (26.8, 61.0), (29.5, 61.0), (29.5, 71.0), (19.3, 71.0), (19.3, 58.2), (24.5, 53.0), (26.0, 51.2)]), ("In2.Cu", "+5V", [(65.7, 83.0), (95.2, 83.0), (95.2, 15.2), (89.8, 15.2), (89.8, 12.7), (97.4, 12.7), (97.4, 87.0), (71.0, 87.0), (71.0, 93.2), (65.7, 93.2)]), ("F.Cu", "GND"), ("B.Cu", "GND")],
      seeds={"U3": (52, 25), "U4": (54, 41), "U5": (36, 57), "U6": (46, 64), "U7": (60, 66), "U8": (62, 28), "U9": (82, 40), "U10": (24, 14), "U11": (52, 20), "U12": (59.5, 18), "U15": (32, 66), "U16": (18, 26)},
      widen={r"\+5V|SW3|SW9": 1.2, r"\+3V3A?|\+1V8|\+0V9|\+1V1|VBUS_A": 0.6}, keep=[])
holes([(4, 4), (94, 4), (4, 94), (94, 94)])
SHEET, SUPPLY, CATALOG = {}, {}, {}
via = lambda n, *pts: CFG["stitch"].extend((n, round(x, 3), round(y, 3)) for x, y in pts)
wire = lambda n, w, *pts, layer="F.Cu": CFG["prewire"].append((n, layer, w, [(round(x, 3), round(y, 3)) for x, y in pts]))
BRD = "digital"


def ser4(pairs, block, value="33R x4"):
    """Four series resistors in one package; element k is pins k and 9-k."""
    pins = {}
    for i, p in enumerate(pairs + [(None, None)] * (4 - len(pairs))):
        pins.update({i + 1: p[0], 8 - i: p[1]})
    add(nxt("RN"), "Device:R_Pack04", "Resistor_SMD:R_Array_Convex_4x0603", value, pins, block)


# ---------------------------------------------------------------- connectors
for v, (x, y) in {1: (21.3, 90.6), 2: (48.0, 90.6), 3: (21.3, 79.4), 4: (48.0, 79.4)}.items():
    cable(f"J{v}", "VOICE_DIGITAL", at=idc("J", x, y, 14), label=f"VOICE {v}", P3V3=V3, **{k: f"V{v}{k}" for k in ("SCLK", "SDI", "SDO", "CS_DAC", "CS_SW", "SDA", "SCL")})
cable("J5", "POWER_DIGITAL", at=idc("J5", 74.7, 90.6, 14), label="FROM POWER", P5="+5V", P3V3=V3)
cable("J6", "AUDIO", at=idc("J6", 5.6, 48, 30, horizontal=False), label="AUDIO", P3V3=V3)
cable("J7", "KNOBS", at=idc("J7", 92.4, 57.5, 16, horizontal=False), label="KNOBS", P3V3A="+3V3A")
cable("J8", "SCREEN", at=idc("J8", 92.4, 25.4, 20, horizontal=False), label="SCREEN", P5="+5V", P3V3=V3)
cable("J9", "SOCKETS", at=idc("J9", 82.5, 79.4, 14), label="SOCKETS", P5="+5V", P3V3=V3)

# ---------------------------------------------------------------- XMOS: pin table from the XU316-1024-TQ128 datasheet, section 3
ORDER = """X0D06 X0D01 X0D07 X0D10 VDD X0D00 X0D11 X0D14 X0D16 VDDIOL VDD X1D36 X1D37 VDD X1D38 X1D39 VDDIOL VDD X1D00 X1D01 X1D09 X1D10 X1D11 MIPI_VDD18 MIPI_DN2 MIPI_DP2 MIPI_VDD09 MIPI_DN1 MIPI_DP1 GND MIPI_DN0 MIPI_DP0
XOUT XIN VDDIOB18 TDI TDO RST_N VDD LV_L_N PLL_AVDD PLL_AGND LV_T_N TMS VDD X0D12 X0D13 X0D22 X0D23 VDD TCK LV_R_N X1D12 VDD NC VDDIOB18 X1D23 USB_ID USB_DM USB_DP USB_VDD33 USB_VDD18 X1D14 X1D13
X1D15 X1D16 X1D17 VDD X1D18 X1D19 X1D20 VDDIOR X1D21 X1D22 X1D49 X1D50 X1D51 X1D52 X1D53 X1D54 X1D55 X1D56 X1D57 X1D58 VDD X0D24 X0D25 X0D26 VDDIOR X0D27 X0D28 X0D29 X0D35 X0D36 VDD X0D37
X0D38 X0D40 X0D39 X0D42 X0D41 X1D43 X0D43 VDD VDD VDD X1D24 X1D25 VDDIOT X1D26 X1D27 X1D28 VDD X1D29 X1D30 X1D31 X1D32 X1D33 X1D34 X1D35 VDDIOT X0D30 X0D32 X0D31 X0D34 X0D33 X0D04 X0D05 PADDLE""".split()
assert len(ORDER) == 129
kind = lambda n: "power_in" if n.startswith(("VDD", "PLL_AVDD", "USB_VDD", "GND")) or n == "PADDLE" else "passive"
SHEET["XU316-1024-TQ128"] = ic("XU316-1024-TQ128", "\n".join(f"{i + 1} {n} {kind(n)} {'L' if i < 64 else 'R'}" for i, n in enumerate(ORDER)), "XMOS xcore.ai processor")
USE = {  # tile 0: flash, USB helper lines, link to the RP2350
    "X0D01": "XF_CS", "X0D04": "XF_D0", "X0D05": "XF_D1", "X0D06": "XF_D2", "X0D07": "XF_D3", "X0D10": "XF_CLK", "X0D11": "MCLK", "X0D00": "VBUS_DET",
    "X0D35": "LNK_CS", "X0D36": "LNK_SCK", "X0D37": "LNK_MOSI", "X0D38": "LNK_MISO", "X0D39": "LNK_IRQ", "X0D28": "LNK_SYNC",
    # tile 1: audio converters
    "X1D11": "MCLK", "X1D10": "BCLK_X", "X1D01": "LRCK_X", "X1D39": "DIN1_X", "X1D38": "DIN2_X", "X1D24": "DOUT1", "X1D25": "DOUT2",
    "X1D00": "FX_BCK_X", "X1D36": "FX_LRCK_X", "X1D37": "FX_DIN_X",
    # tile 1: voice control bus, one 4-bit port out and one in
    "X1D22": "VSCLK", "X1D13": "VCS_DAC", "X1D49": "VCS_SW", **{f"X1D{16 + i}": f"VSDI{i + 1}" for i in range(4)},
    "X1D14": "V1SDO", "X1D15": "V2SDO", "X1D20": "V3SDO", "X1D21": "V4SDO",
    # tile 1: delay memory
    "X1D34": "XR_CS", "X1D35": "XR_CLK", "X1D28": "XR_D0", "X1D29": "XR_D1", "X1D30": "XR_D2", "X1D31": "XR_D3",
    "XIN": "XIN", "XOUT": "XOUT", "TDI": "TDI", "TDO": "TDO", "TMS": "TMS", "TCK": "TCK", "RST_N": "RST_N", "USB_DM": "UA_DM", "USB_DP": "UA_DP",
    "VDD": V9, "VDDIOL": V3, "VDDIOR": V3, "VDDIOT": V3, "VDDIOB18": V8, "PLL_AVDD": "PLL_AVDD", "USB_VDD33": V3, "USB_VDD18": V8,
    "PLL_AGND": "GND", "GND": "GND", "PADDLE": "GND", "MIPI_VDD18": "GND", "MIPI_VDD09": "GND"}
B = "XMOS"
xp = {i + 1: USE.get(n) for i, n in enumerate(ORDER)}
add("U1", "paraSynth:XU316-1024-TQ128", "paraSynth:XU316_TQFP-128_EP4.7", "XU316-1024-TQ128", xp, B, mpn="XU316-1024-TQ128-C24", at=(*XU, 3))
heatpad("GND", *XU, n=4, pitch=1.1)
PADLESS = {105, 106}                                     # three supply pins side by side share the first one's capacitor
SUPPLY["XU316-1024-TQ128"] = {i: ("*" if i in PADLESS or n in ("PLL_AGND", "GND", "PADDLE", "MIPI_VDD18", "MIPI_VDD09") else "") + USE[n]
                              for i, n in enumerate(ORDER, 1) if n in USE and ("VDD" in n or n in ("PLL_AGND", "GND", "PADDLE"))}
for i, n in enumerate(ORDER, 1):
    if "VDD" in n and USE[n] != "GND" and i not in PADLESS:
        if n == "PLL_AVDD":
            C("1u", "PLL_AVDD", "GND", B, near=("U1", str(i)))
        else:
            decouple("U1", i, USE[n], value="100n 0402", fp=C0402, block="Decoupling")
add("FB1", "Device:FerriteBead", "Inductor_SMD:L_0805_2012Metric", "600R@100MHz", {1: V9, 2: "PLL_AVDD"}, B)
for net_, val, fp, pin in ((V9, "22u", C0805, 95), (V9, "10u", C0603, 11), (V9, "10u", C0603, 113), (V3, "10u", C0603, 72), (V3, "10u", C0603, 109), (V8, "1u", C0603, 35)):
    C(val, net_, "GND", "Decoupling", fp=fp, near=("U1", str(pin)))

B = "XMOS memory"
FLASH = {1: "~{CS}", 2: "DO/IO_{1}", 3: "~{WP}/IO_{2}", 4: "GND", 5: "DI/IO_{0}", 6: "CLK", 7: "~{HOLD}/~{RESET}/IO_{3}", 8: "VCC"}      # as in the RP2350 guide's figure 8
SHEET["W25Q128JVSIQ"] = FLASH
SUPPLY["W25Q128JVSIQ"] = {8: V3, 4: "GND"}
SO8W = "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm"
flash = lambda ref, n, blk: add(ref, "Memory_Flash:W25Q128JVS", SO8W, "W25Q128JVSIQ", {1: n + "CS", 2: n + "D1", 3: n + "D2", 4: "GND", 5: n + "D0", 6: n + "CLK", 7: n + "D3", 8: V3}, blk, mpn="W25Q128JVSIQ")
flash("U3", "XF_", B); decouple("U3", 8, V3, block=B); R("10k", "XF_CS", V3, B)
SHEET["APS6404L-3SQR-SN"] = {1: "~{CE}", 2: "SO/SIO1", 3: "SIO2", 4: "VSS", 5: "SI/SIO0", 6: "SCLK", 7: "SIO3", 8: "VDD"}
SUPPLY["APS6404L-3SQR-SN"] = {8: V3, 4: "GND"}
add("U4", "Memory_RAM:APS6404L-3SQRx-SN", SO8, "APS6404L-3SQR-SN", {1: "XR_CS", 2: "XR_D1", 3: "XR_D2", 4: "GND", 5: "XR_D0", 6: "XR_CLK", 7: "XR_D3", 8: V3}, B, mpn="APS6404L-3SQR-SN")
decouple("U4", 8, V3, block=B); R("10k", "XR_CS", V3, B)

B = "XMOS clock and reset"
add("Y1", "Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "24 MHz 12 pF", {1: "XIN", 2: "GND", 3: "X_XO", 4: "GND"}, B, mpn="X322524MOB4SI")
R("680R", "XOUT", "X_XO", B); R("1M", "XIN", "XOUT", B); C("22p", "XIN", "GND", B); C("22p", "X_XO", "GND", B)
SHEET["TLV803S"] = ic("TLV803S", """
3 VDD power_in L
1 GND power_in L
2 ~{RESET} open_collector R""", "2.93 V reset chip, open drain, 200 ms")
SUPPLY["TLV803S"] = {3: V3, 1: "GND"}
add("U16", "paraSynth:TLV803S", S23, "TLV803S", {1: "GND", 2: "RST_N", 3: V3}, B, mpn="TLV803SDBZR")
decouple("U16", 3, V3, block=B); R("10k", V8, "RST_N", B)
add("Q1", "Transistor_BJT:MMBT3904", S23, "MMBT3904", {1: "XRST_B", 2: "GND", 3: "RST_N"}, B)
R("10k", "X_RESET", "XRST_B", B)

B = "XMOS debug"
add("J10", "Connector_Generic:Conn_02x05_Odd_Even", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD", "XMOS JTAG", {1: V8, 2: "TMS", 3: "GND", 4: "TCK", 5: "GND", 6: "TDO", 7: "GND", 8: "TDI", 9: "GND", 10: "RST_N"}, B,
    mpn="HX PZ1.27-2x5P TP", at=(16.0, 37.0, 0))
C("100n", V8, "GND", B, near=("J10", 1))

ser4([("BCLK_X", "BCLK"), ("LRCK_X", "LRCK"), ("DIN1_X", "DIN1"), ("DIN2_X", "DIN2")], "Audio cable")
ser4([("FX_BCK_X", "FX_BCK"), ("FX_LRCK_X", "FX_LRCK"), ("FX_DIN_X", "FX_DIN")], "Audio cable")

# ---------------------------------------------------------------- voice cards
B = "Voice fan-out"
LVC = "~{1OE} 1A1 2Y4 1A2 2Y3 1A3 2Y2 1A4 2Y1 GND 2A1 1Y4 2A2 1Y3 2A3 1Y2 2A4 1Y1 ~{2OE} VCC".split()       # TI SCAS414 table 4-1
SHEET["SN74LVC244APW"] = ic("SN74LVC244APW", "\n".join(f"{i} {n} {'power_in' if n in ('VCC', 'GND') else 'output' if 'Y' in n else 'input'} {'R' if 'Y' in n else 'L'}" for i, n in enumerate(LVC, 1)), "Eight-line driver")
SUPPLY["SN74LVC244APW"] = {20: V3, 10: "GND", 1: "*GND", 19: "*GND"}
for u, a, b, na, nb in (("U5", ["VSCLK"] * 4, [f"VSDI{i}" for i in (1, 2, 3, 4)], "SCLK", "SDI"), ("U6", ["VCS_DAC"] * 4, ["VCS_SW"] * 4, "CS_DAC", "CS_SW")):
    q = {"~{1OE}": "GND", "~{2OE}": "GND", "GND": "GND", "VCC": V3}
    for i in range(4):
        q.update({f"1A{i + 1}": a[i], f"1Y{i + 1}": f"B{i + 1}{na}", f"2A{i + 1}": b[i], f"2Y{i + 1}": f"B{i + 1}{nb}"})
    add(u, "paraSynth:SN74LVC244APW", TS20, "SN74LVC244APW", {i: q[n] for i, n in enumerate(LVC, 1)}, B, mpn="SN74LVC244APWR")
    decouple(u, 20, V3, block=B)
for v in (1, 2, 3, 4):
    ser4([(f"B{v}{s}", f"V{v}{s}") for s in ("SCLK", "SDI", "CS_DAC", "CS_SW")], B)

# ---------------------------------------------------------------- RP2350B: pin order read from figure 16 of Raspberry Pi's hardware guide
B = "RP2350"
g = lambda a, b: " ".join(f"GPIO{i}" + (f"/ADC{i - 40}" if i > 39 else "") for i in range(a, b + 1))
RPIN = f"""{g(4, 7)} IOVDD {g(8, 11)} DVDD {g(12, 15)} IOVDD {g(16, 20)} {g(21, 23)} IOVDD {g(24, 27)} IOVDD XIN XOUT DVDD SWCLK SWDIO RUN {g(28, 32)}
IOVDD {g(33, 40)} IOVDD DVDD {g(41, 47)} ADC_AVDD IOVDD VREG_AVDD VREG_PGND VREG_LX VREG_VIN VREG_FB USB_DM USB_DP USB_OTP_VDD QSPI_IOVDD QSPI_SD3 QSPI_SCLK QSPI_SD0 QSPI_SD2 QSPI_SD1 ~{{QSPI_SS}} IOVDD {g(0, 3)} GND""".split()
assert len(RPIN) == 81
SHEET["RP2350B"] = {i: n for i, n in enumerate(RPIN, 1)}
GP = {0: "SD_DET", 1: "USB_EN", 2: "SD_CLK", 3: "SD_CMD", 4: "SD_D0", 5: "SD_D1", 6: "SD_D2", 7: "SD_D3", 8: "MIDI_TX", 9: "MIDI_RX", 10: "USB_FLT", 11: "X_RESET", 12: "SDA", 13: "SCL",
      14: "LNK_SYNC", 15: "LNK_IRQ", 16: "LNK_MISO", 17: "LNK_CS", 18: "LNK_SCK", 19: "LNK_MOSI", 20: "CODEC_RST", 21: "UNMUTE", 22: "PGOOD", 23: "SUSTAIN", 24: "CLKIN", 25: "CLKOUT", 26: "GATE",
      27: "S0", 28: "S1", 29: "S2", 30: "S3", 31: "LED_3V", 32: "CLK_R", 33: "LATCH_R", 34: "SDATA", 35: "LCD_RST", 36: "LCD_DC", 37: "LCD_CS", 38: "LCD_SCK_R", 39: "LCD_MOSI_R",
      40: "AI0", 41: "AI1", 42: "AI2", 43: "AI3", 44: "AI4", 45: "AI5", 46: "EXPR", 47: "LCD_BL"}
assert len(GP) == 48 and len(set(GP.values())) == 48
RU = {"IOVDD": V3, "DVDD": "+1V1", "XIN": "XTI", "XOUT": "XTO", "SWCLK": "SWCLK", "SWDIO": "SWDIO", "RUN": "RUN", "ADC_AVDD": "+3V3A", "VREG_AVDD": "VREG_AVDD", "VREG_PGND": "GND", "VREG_LX": "VREG_LX", "VREG_VIN": V3, "VREG_FB": "+1V1",
      "USB_DM": "RU_DM", "USB_DP": "RU_DP", "USB_OTP_VDD": V3, "QSPI_IOVDD": V3, "QSPI_SD0": "RF_D0", "QSPI_SD1": "RF_D1", "QSPI_SD2": "RF_D2", "QSPI_SD3": "RF_D3", "QSPI_SCLK": "RF_CLK", "~{QSPI_SS}": "RF_CS", "GND": "GND"}
rp = {i: RU[n] if n in RU else GP[int(n[4:].split("/")[0])] for i, n in enumerate(RPIN, 1)}
add("U2", "MCU_RaspberryPi:RP2350B", "Package_DFN_QFN:QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm", "RP2350B", rp, B, mpn="RP2350B", at=(*RP, 0))
heatpad("GND", *RP, n=3, pitch=1.0)
SUPPLY["RP2350B"] = {i: ("*" if n in ("GND", "VREG_PGND") else "") + RU[n] for i, n in enumerate(RPIN, 1) if n in ("IOVDD", "DVDD", "ADC_AVDD", "VREG_AVDD", "VREG_PGND", "VREG_VIN", "USB_OTP_VDD", "QSPI_IOVDD", "GND")}
for i, n in enumerate(RPIN, 1):
    if n in ("IOVDD", "DVDD", "ADC_AVDD", "USB_OTP_VDD", "QSPI_IOVDD"):
        decouple("U2", i, RU[n], value="100n 0402", fp=C0402)
# regulator: positions and copper scaled from figure 4 of the guide
rx = lambda x, y: (round(RP[0] + x, 3), round(RP[1] + y, 3))
CR = "paraSynth:C_0402_RP2350"
add("L1", "Device:L", "Inductor_SMD:L_Changjiang_FTC201610S", "3.3u AOTA", {1: "+1V1", 2: "VREG_LX"}, B, mpn="AOTA-B201610S3R3-101-T", at=(*rx(3.0, -8.72), 0))
add("C201", "Device:C", CR, "4u7 0402", {1: "+1V1", 2: "GND"}, B, at=(*rx(3.0, -7.05), 0))
add("C202", "Device:C", CR, "4u7 0402", {1: V3, 2: "GND"}, B, near=("U2", 64), at=(*rx(3.0, -6.11), 0))
add("C203", "Device:C", CR, "4u7 0402", {1: "VREG_AVDD", 2: "GND"}, B, near=("U2", 61), at=(*rx(5.3, -6.55), 3))
add("R201", "Device:R", R0402, "33R", {1: V3, 2: "VREG_AVDD"}, B, at=(*rx(5.3, -8.5), 3))
wire("VREG_LX", .26, rx(3.0, -4.95), rx(3.0, -7.6), rx(3.4, -8.0), rx(3.65, -8.72))
wire("+1V1", .45, rx(2.35, -8.72), rx(2.485, -7.05)); wire("+1V1", .4, rx(2.485, -7.05), rx(1.5, -7.05)); wire("+1V1", .5, rx(1.5, -7.36), rx(1.5, -6.71))
wire("+1V1", .2, rx(2.2, -4.95), rx(2.2, -5.55), rx(1.9, -5.85), rx(1.9, -6.31), rx(1.5, -6.71))
wire(V3, .2, rx(2.6, -3.65), rx(2.6, -5.6), rx(2.485, -6.11)); via(V3, rx(2.6, -3.65))
wire("GND", .2, rx(3.4, -4.95), rx(3.4, -5.6), rx(3.515, -6.11)); wire("GND", .4, rx(3.515, -6.11), rx(3.515, -7.05), rx(4.1, -7.07)); wire("GND", .4, rx(4.1, -7.07), rx(4.1, -6.41), rx(3.515, -6.11))
via("GND", rx(4.1, -7.07), rx(4.1, -6.41))
wire("VREG_AVDD", .2, rx(3.8, -4.95), rx(3.8, -5.25), rx(4.65, -6.1), rx(4.65, -6.415), rx(5.3, -7.065), rx(5.3, -8.02))
wire("GND", .3, rx(5.3, -6.035), rx(5.0, -5.35)); via("GND", rx(5.0, -5.35))
CFG["keep"].append((*rx(.9, -9.9), *rx(6.0, -4.9)))
add("Y2", "Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "12 MHz ABM8-272", {1: "XTI", 2: "GND", 3: "R_XO", 4: "GND"}, B, mpn="ABM8-272-T3")
R("1k", "XTO", "R_XO", B); C("15p", "XTI", "GND", B); C("15p", "R_XO", "GND", B)
R("10k", V3, "RUN", B); C("100n", "RUN", "GND", B)
add("FB2", "Device:FerriteBead", "Inductor_SMD:L_0805_2012Metric", "600R@100MHz", {1: V3, 2: "+3V3A"}, B); C("10u", "+3V3A", "GND", B, near=("U2", 59))
add("J11", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", "RP2350 DEBUG", {1: "SWCLK", 2: "GND", 3: "SWDIO", "MP": "GND"}, B, mpn="SM03B-SRSS-TB(LF)(SN)")

B = "RP2350 memory"
flash("U8", "RF_", B); decouple("U8", 8, V3, block=B); R("10k", "RF_CS", V3, B)
add("SW1", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92", "Tact 6x6x5", {1: "BOOT", 2: "GND"}, B); R("1k", "RF_CS", "BOOT", B)

# ---------------------------------------------------------------- panel boards
B = "Panel"
ser4([("LCD_SCK_R", "LCD_SCK"), ("LCD_MOSI_R", "LCD_MOSI"), ("CLK_R", "CLK"), ("LATCH_R", "LATCH")], B)
SHEET["74AHCT1G125"] = {1: "", 2: "", 3: "GND", 4: "", 5: "VCC"}                       # TI SCLS378: /OE A GND Y VCC
SUPPLY["74AHCT1G125"] = {5: "+5V", 3: "GND", 1: "*GND"}
add("U9", "74xGxx:74AHCT1G125", S235, "74AHCT1G125", {1: "GND", 2: "LED_3V", 3: "GND", 4: "LED_5V", 5: "+5V"}, B, mpn="SN74AHCT1G125DBVR")
decouple("U9", 5, "+5V", block=B); R("47R", "LED_5V", "LEDDATA", B); R("10k", "LED_3V", "GND", B)
R("10k", "SDATA", V3, B)
for i in range(6):
    R("100R", f"AN{i}", f"AI{i}", B); C("10n", f"AI{i}", "GND", B, near=("U2", 49 if i == 0 else 51 + i))

B = "I2C"
MUX = "A0 A1 ~{RESET} SD0 SC0 SD1 SC1 SD2 SC2 SD3 SC3 GND SD4 SC4 SD5 SC5 SD6 SC6 SD7 SC7 A2 SCL SDA VCC".split()       # TI SCPS207 table 4-1
SHEET["TCA9548APW"] = {i: n for i, n in enumerate(MUX, 1)}
SUPPLY["TCA9548APW"] = {24: V3, 12: "GND", 1: "*GND", 2: "*GND", 21: "*GND"}
q = {"A0": "GND", "A1": "GND", "A2": "GND", "GND": "GND", "VCC": V3, "SCL": "SCL", "SDA": "SDA", "~{RESET}": "MUX_RST", **{f"S{a}{i}": f"V{i + 1}S{b}" for i in range(4) for a, b in (("D", "DA"), ("C", "CL"))}}
add("U7", "Interface_Expansion:TCA9548APWR", "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", "TCA9548APW", {i: q.get(n) for i, n in enumerate(MUX, 1)}, B, mpn="PCA9548APW,118")   # NXP PCA9548A table 3: same 24 pins and address, 2.3-5.5 V
decouple("U7", 24, V3, block=B); R("10k", "MUX_RST", V3, B); R("2k2", "SDA", V3, B); R("2k2", "SCL", V3, B)

# ---------------------------------------------------------------- USB
B = "USB computer"
SHEET["USBLC6-2SC6"] = {1: "I/O1", 2: "GND", 3: "I/O2", 4: "I/O2", 5: "VBUS", 6: "I/O1"}
SUPPLY["USBLC6-2SC6"] = {2: "GND", 5: "*VBUS_C|VBUS_A"}
socket("J12", BRD, "USB computer", {**{k: "GND" for k in ("A1", "A12", "B1", "B12", "SH")}, **{k: "VBUS_C" for k in ("A4", "A9", "B4", "B9")}, "A5": "CC1", "B5": "CC2", "A6": "UA_DP", "B6": "UA_DP", "A7": "UA_DM", "B7": "UA_DM", "A8": None, "B8": None}, B)
R("5k1", "CC1", "GND", B); R("5k1", "CC2", "GND", B)
add("U10", "Power_Protection:USBLC6-2SC6", S236, "USBLC6-2SC6", {1: "UA_DM", 6: "UA_DM", 3: "UA_DP", 4: "UA_DP", 2: "GND", 5: "VBUS_C"}, B, mpn="USBLC6-2SC6", at=(23, 11.6, 3))
C("2u2", "VBUS_C", "GND", B); R("47k", "VBUS_C", "GND", B); R("220k", "VBUS_C", "VBUS_DET", B); R("330k", "VBUS_DET", "GND", B)
# the high-speed pair, laid by hand: 0.25 mm tracks, 0.15 mm apart, over solid ground, no vias
py = 3.13 + 3.68
ax, ay, bx = XU[0] - 7.662, XU[1] + 4.2, 0.4            # USB_DM pad; USB_DP is 0.4 lower
wire("UA_DP", .2, (23.25, py), (23.25, 5.72), (22.25, 5.72), (22.25, py)); wire("UA_DM", .2, (22.75, py), (22.75, 7.95), (23.75, 7.95), (23.75, py))
wire("UA_DP", .25, (22.25, py), (22.25, 9.6), (22.05, 9.8), (22.05, 11.6 - 1.137), (22.05, 11.6 + 1.137), (22.05, 14.0), (22.8, 14.75), (22.8, ay + .4 - 1.0), (23.8, ay + .4), (ax, ay + .4))
wire("UA_DM", .25, (23.75, 7.95), (23.75, 9.6), (23.95, 9.8), (23.95, 11.6 - 1.137), (23.95, 11.6 + 1.137), (23.95, 14.0), (23.2, 14.75), (23.2, ay + .4 - 1.166), (23.966, ay), (ax, ay))
CFG["keep"] += [(21.6, 13.6, 24.4, 46.2), (21.6, ay - .8, 28.4, ay + 1.2)]

B = "USB host"
socket("J13", BRD, "USB host", {1: "VBUS_A", 2: "UH_DM", 3: "UH_DP", 4: "GND", "SH": "GND"}, B)
R("27R", "RU_DP", "UH_DP", B, near=("U2", 67)); R("27R", "RU_DM", "UH_DM", B, near=("U2", 66))
add("U11", "Power_Protection:USBLC6-2SC6", S236, "USBLC6-2SC6", {1: "UH_DP", 6: "UH_DP", 3: "UH_DM", 4: "UH_DM", 2: "GND", 5: "VBUS_A"}, B, mpn="USBLC6-2SC6")
SHEET["TPS2051CDBV"] = {1: "OUT", 2: "GND", 3: "~{FLT}", 4: "EN", 5: "IN"}               # TI SLVSAU6 table 5-2
SUPPLY["TPS2051CDBV"] = {5: "+5V", 2: "GND"}
add("U12", "Power_Management:TPS2051CDBV", S235, "TPS2051CDBV", {1: "VBUS_A", 2: "GND", 3: "USB_FLT", 4: "USB_EN", 5: "+5V"}, B, mpn="TPS2051CDBVR")
decouple("U12", 5, "+5V", block=B); R("10k", "USB_FLT", V3, B); R("10k", "USB_EN", "GND", B)
add("C204", "Device:C_Polarized", "Capacitor_SMD:CP_Elec_8x10.5", "220u 25V hybrid", {1: "VBUS_A", 2: "GND"}, B, at=(59.85, 8.2, 1))

B = "Card"
socket("J14", BRD, "microSD", {1: "SD_D2", 2: "SD_D3", 3: "SD_CMD", 4: V3, 5: "SD_CLK", 6: "GND", 7: "SD_D0", 8: "SD_D1", 9: "SD_DET", 10: "GND", "SH": "GND"}, B)
pull4(["SD_D0", "SD_D1", "SD_D2", "SD_D3"], V3, B); R("10k", "SD_CMD", V3, B); R("10k", "SD_DET", V3, B)
decouple("J14", 4, V3, block=B); C("10u", V3, "GND", B, near=("J14", 4))


# ---------------------------------------------------------------- supplies
def buck(ox, oy, u, l, out, en, fb, sw, r1, r2, cff, refs, blk):
    """TLV62569 cell: input capacitor at the chip, inductor below it, output capacitors beside the inductor, divider above."""
    t = lambda x, y, q=None: (round(ox + x, 3), round(oy + y, 3)) + (() if q is None else (q,))
    add(u, "Regulator_Switching:TLV62569DBV", S235, "TLV62569DBV", {1: en, 2: "GND", 3: sw, 4: "+5V", 5: fb}, blk, mpn="TLV62569DBVR", at=t(0, 0, 0))
    add(refs[0], "Device:C", C1206, "10u 25V", {1: "+5V", 2: "GND"}, blk, near=(u, 4), at=t(3.6, -.35, 1))
    add(l, "Device:L", "Inductor_SMD:L_Bourns-SRN4018", "2u2 SRN4018", {1: sw, 2: out}, blk, mpn="SRN4018-2R2M", at=t(.385, 4.3, 0))
    for k, x in ((1, 4.1), (2, 6.2)):
        add(refs[k], "Device:C", C0805, "22u", {1: out, 2: "GND"}, blk, at=t(x, 4.3, 1))
    add(refs[3], "Device:R", R0603, r2, {1: fb, 2: "GND"}, blk, at=t(.3, -2.6, 2)); add(refs[4], "Device:R", R0603, r1, {1: fb, 2: out}, blk, at=t(.3, -4.1, 2)); add(refs[5], "Device:C", C0603, cff, {1: fb, 2: out}, blk, at=t(.3, -5.6, 2))
    wire(fb, .2, t(1.137, -.95), t(1.137, -5.6)); wire(out, .3, t(-.5, -4.1), t(-.5, -5.6))
    wire(sw, .8, t(-1.137, .95), t(-1.137, 4.3)); wire("+5V", .6, t(1.137, .95), t(3.6, 1.125)); wire(out, 1.2, t(1.91, 5.25), t(6.2, 5.25)); wire(out, .8, t(3.3, 5.25), t(3.3, 6.6), t(6.3, 6.6), t(6.3, 5.25))
    wire("GND", .5, t(-1.137, 0), t(-2.5, 0)); wire("GND", .6, t(4.1, 3.35), t(6.2, 3.35)); wire("GND", .8, t(3.6, -1.825), t(5.2, -1.825))
    via("GND", t(-2.5, 0), t(5.15, 3.35), t(5.15, 2.6), t(5.2, -1.825), t(5.2, -1.1)); wire("GND", .6, t(5.15, 3.35), t(5.15, 2.6)); wire("GND", .6, t(5.2, -1.825), t(5.2, -1.1))
    via(out, *[t(3.3 + i, 6.6) for i in range(4)])
    CFG["keep"].append((*t(-3.0, -6.4), *t(7.3, 7.1)))
    SHEET["TLV62569DBV"] = {1: "EN", 2: "GND", 3: "SW", 4: "VIN", 5: "FB"}                    # TI SLVSDG1
    SUPPLY["TLV62569DBV"] = {4: "+5V", 2: "GND"}


buck(19.5, 61.5, "U13", "L2", V9, V3, "FB9", "SW9", "10k", "20k", "100p", ("C210", "C211", "C212", "R210", "R211", "C213"), "+0.9 V")
buck(73.5, 63.0, "U14", "L3", V3, V8, "FB3", "SW3", "45k3", "10k", "22p", ("C220", "C221", "C222", "R220", "R221", "C223"), "+3.3 V")
B = "+1.8 V"
SHEET["TLV75518PDBV"] = {1: "IN", 2: "GND", 3: "EN", 4: "NC", 5: "OUT"}                     # TI SBVS320 table 4-1
SUPPLY["TLV75518PDBV"] = {1: "+5V", 5: V8, 2: "GND", 3: "*+5V"}
add("U15", "Regulator_Linear:TLV75518PDBV", S235, "TLV75518PDBV", {1: "+5V", 2: "GND", 3: "+5V", 4: None, 5: V8}, B, mpn="TLV75518PDBVR")
C("1u", "+5V", "GND", B, near=("U15", 1)); C("10u", V8, "GND", B, near=("U15", 5))
C("22u", "+5V", "GND", B, fp=C0805, near=("J5", 1)); C("22u", V3, "GND", B, fp=C0805, near=("J8", 4))
for n in (V3, V8, V9, "+1V1", "+5V", "GND"):
    tp(n)

CATALOG.update({"100n 0402": ("CL05B104KO5NNNC", "100 nF 16 V X7R 0402"), "MMBT3904": ("MMBT3904", "NPN SOT-23"), "220u 25V hybrid": ("EEHZC1E221P", "220 uF 25 V hybrid 8 x 10.2"),
                "3.3u AOTA": ("AOTA-B201610S3R3-101-T", "3.3 uH for RP2350, dot towards the +1V1 pad"), "24 MHz 12 pF": ("X322524MOB4SI", "24 MHz crystal 3225, 12 pF, 50 ohm max, for the XU316")})


# ---------------------------------------------------------------- sums checked on every build
def extra_checks():
    from catalog import ohms
    bad = []
    v3, v9 = .6 * (1 + ohms("45k3") / ohms("10k")), .6 * (1 + ohms("10k") / ohms("20k"))
    lo, hi = .588 * (1 + 1.5 / 3 * .98) , .612 * (1 + 1.5 / 3 * 1.02)                      # +-2 % reference, 1 % resistors
    det = 5.25 * 330 / 550
    volt = {"VDDIOL": V3, "VDDIOR": V3, "VDDIOT": V3}
    print(f"3.3 V rail {v3:.2f} V; 0.9 V rail {v9:.3f} V, {lo:.3f} to {hi:.3f} worst case (allowed 0.855 to 0.945); USB sense {4.4 * 330 / 550:.2f} to {det:.2f} V")
    if not 3.2 < v3 < 3.4 or lo < .855 or hi > .945 or det > 3.3:
        bad.append("supply voltages out of range")
    # XMOS: an output and an input may not share a multi-bit port, and the USB block takes these tile 0 ports
    taken = {"X0D12", "X0D13", "X0D23", "X0D24", "X0D25", "X0D34"} | {f"X0D{i}" for i in range(14, 22)}
    hit = [n for n in taken if n in USE]
    if hit:
        bad.append(f"USB block needs {hit}")
    low = [n for n in ("X0D12", "X0D13", "X0D22", "X0D23", "X1D12", "X1D23") if n in USE]
    if low:
        bad.append(f"1.8 V pins on 3.3 V signals: {low}")
    return bad
