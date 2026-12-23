"""Every cable in the synth, once. Both ends take their pinout from here, so they cannot disagree.

Ribbon cables with 2.54 mm keyed plugs, wired 1:1. Names are the nets on the ribbon itself.
"""
ANALOG_PWR = "+12V +12V GND GND GND GND GND GND -12V -12V"
CABLES = {
    # fixed by the finished voice card, J1 and J2
    "VOICE_ANALOG": "A_P A_N GND B_P B_N GND OUT_L GND OUT_R GND RET GND GND GND GND +12V +12V GND -12V -12V",
    "VOICE_DIGITAL": "SCLK GND SDI GND SDO GND CS_DAC GND CS_SW GND SDA SCL +3V3 GND",
    "POWER_ANALOG": ANALOG_PWR,                                                          # power -> audio, power -> sockets
    "POWER_DIGITAL": "+5V +5V +5V +5V GND GND GND GND MIDI_RX GND MIDI_TX GND PGOOD +3V3",  # +3V3 is fed back for the MIDI parts
    "AUDIO": "MCLK GND BCLK GND LRCK GND DIN1 GND DIN2 GND DOUT1 GND DOUT2 GND FX_BCK GND FX_LRCK GND FX_DIN GND "
             "SDA GND SCL GND CODEC_RST UNMUTE +3V3 +3V3 GND GND",                          # audio <-> digital. UNMUTE low or unplugged = outputs silent
    "KNOBS": "+3V3A GND S0 S1 S2 S3 GND AN0 GND AN1 AN2 GND AN3 AN4 GND AN5",             # digital -> six knob boards, one ribbon
    "SCREEN": "+5V +5V GND +3V3 GND LCD_SCK GND LCD_MOSI LCD_CS LCD_DC LCD_RST LCD_BL GND CLK GND LATCH SDATA GND LEDDATA GND",
    "PANEL": "+5V GND +3V3 GND CLK LATCH SDATA GND LEDDATA +5V",                          # screen -> functions -> steps 4,3,2,1
    "SOCKETS": "+3V3 GND +5V GND SDA SCL GND SUSTAIN EXPR GND CLKIN CLKOUT GATE GND",     # digital -> sockets
}
CABLES = {k: v.split() for k, v in CABLES.items()}
# cable, from (board, connector), to [(board, connector)], how many identical cables
RUNS = [
    ("VOICE_ANALOG", ("audio", "J1-J4"), [("voice-card", "J1")], 4),
    ("VOICE_DIGITAL", ("digital", "J1-J4"), [("voice-card", "J2")], 4),
    ("POWER_ANALOG", ("power", "J2"), [("audio", "J5")], 1),
    ("POWER_ANALOG", ("power", "J3"), [("sockets", "J1")], 1),
    ("POWER_DIGITAL", ("power", "J4"), [("digital", "J5")], 1),
    ("AUDIO", ("digital", "J6"), [("audio", "J6")], 1),
    ("KNOBS", ("digital", "J7"), [("knob", "J1")] * 6, 1),
    ("SCREEN", ("digital", "J8"), [("screen", "J1")], 1),
    ("PANEL", ("screen", "J2"), [("function", "J1")], 1),
    ("PANEL", ("function", "J2"), [("step", "J1")], 1),
    ("PANEL", ("step", "J2"), [("step", "J1")], 3),
    ("SOCKETS", ("digital", "J9"), [("sockets", "J2")], 1),
]
for k, v in CABLES.items():
    assert len(v) % 2 == 0, k
