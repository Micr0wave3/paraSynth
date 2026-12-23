"""Pin tables typed from the manufacturers' datasheets (not from KiCad), plus which supply pins need their own 100 nF."""
# value -> pin names in pin order, in the symbol's wording
SHEET = {
    # TI SCLS116H table: SH/LD CLK E F G H QH' GND QH SER A B C D CLK_INH VCC
    "74HC165": "~{PL} CP D4 D5 D6 D7 ~{Q7} GND Q7 DS D0 D1 D2 D3 ~{CE} VCC",
}
# value -> {supply pin: allowed nets}
SUPPLY = {"74HC165": {16: "+3V3", 8: "GND"}}
SHEET.update({
    # TI SCES381: 1A GND 2A 2Y VCC 1Y, drawn by KiCad without names on the gate pins
    "74LVC2G17": {"1": "", "2": "GND", "3": "", "4": "", "5": "VCC", "6": ""},
    # TI SCHS209: COM I7..I0 S0 S1 GND S3 S2 E I15..I8 VCC
    "CD74HC4067": "COM I7 I6 I5 I4 I3 I2 I1 I0 S0 S1 GND S3 S2 ~{E} I15 I14 I13 I12 I11 I10 I9 I8 VCC",
    # Microchip DS20001733 table 3-1, SOT-23-5: VOUT VSS VIN+ VIN- VDD
    "MCP6001": {"1": "", "2": "V-", "3": "+", "4": "-", "5": "V+"},
})
SUPPLY.update({"74LVC2G17": {5: "+3V3", 2: "GND"}, "CD74HC4067": {24: "+3V3A", 12: "GND"}, "MCP6001": {5: "+3V3A", 2: "GND"}})
