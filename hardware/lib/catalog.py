"""Orderable part for each value used in the designs. LCSC codes are exact part-number matches
in the JLCPCB/LCSC catalogue, looked up in December 2026."""
import re
CAPS = {"4p7": ("0603CG4R7C500NT", "4.7 pF 50 V C0G"), "10p": ("CL10C100JB8NNNC", "10 pF 50 V C0G"), "12p": ("CL10C120JB8NNNC", "12 pF 50 V C0G"),
        "15p": ("CL10C150JB8NNNC", "15 pF 50 V C0G"), "18p": ("CL10C180JB8NNNC", "18 pF 50 V C0G"),
        "22p": ("CL10C220JB8NNNC", "22 pF 50 V C0G"), "47p": ("CL10C470JB8NNNC", "47 pF 50 V C0G"), "100p": ("CL10C101JB8NNNC", "100 pF 50 V C0G"), "220p": ("CL10C221JB8NNNC", "220 pF 50 V C0G"),
        "470p": ("CL10C471JB8NNNC", "470 pF 50 V C0G"), "680p": ("CL10C681JB8NNNC", "680 pF 50 V C0G"), "2u2": ("CL10A225KO8NNNC", "2.2 uF 16 V X5R"), "10n C0G": ("GRM2195C1H103JA01D", "10 nF 50 V C0G 0805"), "1n": ("CL10B102KB8NNNC", "1 nF 50 V X7R"), "2n2": ("GRM1885C1H222JA01D", "2.2 nF 50 V C0G"),
        "3n3": ("CC0603JRNPO9BN332", "3.3 nF 50 V C0G"), "4n7": ("CL10B472KB8NNNC", "4.7 nF 50 V X7R"), "10n": ("CL10B103KB8NNNC", "10 nF 50 V X7R"),
        "47n": ("CL10B473KB8NNNC", "47 nF 50 V X7R"), "100n": ("CL10B104KB8NNNC", "100 nF 50 V X7R"), "330n": ("CC0603KRX7R8BB334", "330 nF 25 V X7R"), "1u": ("CL10A105KB8NNNC", "1 uF 50 V X5R"),
        "4u7": ("CL10A475KO8NNNC", "4.7 uF 16 V X5R"), "10u": ("CL10A106KP8NNNC", "10 uF 10 V X5R 0603"), "10u 0805": ("CL21A106KAYNNNE", "10 uF 25 V X5R 0805"),
        "4u7 0402": ("CL05A475KP5NRNC", "4.7 uF 10 V X5R 0402"), "100n 0402": ("CL05B104KO5NNNC", "100 nF 16 V X7R 0402"), "10u 25V": ("CL31A106KBHNNNE", "10 uF 50 V X5R 1206 (25 V or more)"),
        "22u": ("CL21A226MAQNNNE", "22 uF 25 V X5R 0805")}
PARTS_ = {
    "74HC165": ("74HC165PW,118", "8-bit input shift register TSSOP-16"),
    "74LVC2G17": ("74LVC2G17GW,125", "Dual Schmitt buffer SC-88"),
    "CD74HC4067": ("CD74HC4067M96", "16-way analog switch SOIC-24 wide"),
    "MCP6001": ("MCP6001T-I/OT", "Rail-to-rail op-amp SOT-23-5"),
    "10k x4": ("4D03WGJ0103T5E", "4 x 10 k resistor array 0603x4"),
    "33R x4": ("4D03WGJ0330T5E", "4 x 33 ohm resistor array 0603x4"),
    "RK09K 10k": ("RK09K1130A5R or D-shaft equal, 10 k linear, 20 mm shaft", "9 mm vertical potentiometer"),
    "EC11E": ("EC11E15244B2 (H20, D-shaft, with switch)", "Rotary encoder with push switch"),
    "Tact 6x6x5": ("PTS645SH50SMTR92LFS", "6 x 6 mm push button, 5.0 mm high, 2 N"),
    "SK6812MINI": ("SK6812mini-012", "Addressable RGB light 3.7 x 3.5 x 1.1 mm; not the -HS or -E version, their pins differ"),
    "MSP2807 screen": ("MSP2807", "2.8 inch 320x240 SPI screen module, ILI9341"),
    "600R@100MHz": ("BLM21AG601SN1D", "Ferrite bead 600 ohm at 100 MHz 0805"),
    "OPA1679": ("OPA1679IDR", "Quad audio op-amp SOIC-14"), "OPA1678": ("OPA1678IDR", "Dual audio op-amp SOIC-8"),
    "BZT52C2V7": ("BZT52C2V7", "2.7 V zener SOD-123"), "1N4148W": ("1N4148W", "Signal diode SOD-123"),
}
LCSC = {"0603WAF1002T5E": "C25804", "0603WAF1001T5E": "C21190", "0603WAF1000T5E": "C22775", "BZT52C2V7": "C173419", "1N4148W": "C81598", "OPA1679IDR": "C2878631",
        "CL10B104KB8NNNC": "C1591", "CL10A105KB8NNNC": "C15849", "CL10B103KB8NNNC": "C1589", "CL10C101JB8NNNC": "C14858", "CL10C220JB8NNNC": "C1653",
        "CL10C221JB8NNNC": "C27675", "CL31A106KBHNNNE": "C13585", "0603WAF3302T5E": "C4216", "0603WAF2002T5E": "C4184", "0603WAF3002T5E": "C22984", "0603WAF2200T5E": "C22962",
        "0603WAF1003T5E": "C25803", "4D03WGJ0103T5E": "C29718", "4D03WGJ0101T5E": "C25506", "4D03WGJ0330T5E": "C25508", "0603WAF1004T5E": "C22935", "0603WAF1100T5E": "C22781",
        "0603WAF1502T5E": "C22809", "0603WAF2000T5E": "C8218", "0603WAF2201T5E": "C4190", "0603WAF2202T5E": "C31850", "0603WAF2203T5E": "C22961", "0603WAF270JT5E": "C25190",
        "0603WAF3241T5E": "C22994", "0603WAF3301T5E": "C22978", "0603WAF3303T5E": "C23137", "0603WAF330JT5E": "C23140", "0603WAF3602T5E": "C23147", "0603WAF4532T5E": "C23058",
        "0603WAF4700T5E": "C23179", "0603WAF4701T5E": "C23162", "0603WAF4702T5E": "C25819", "0603WAF470JT5E": "C23182", "0603WAF4990T5E": "C23065", "0603WAF4991T5E": "C23046",
        "0603WAF5101T5E": "C23186", "0603WAF6800T5E": "C23228", "0603WAF9312T5E": "C23266", "0603WAF9530T5E": "C93622", "1206W4F1000T5E": "C17901", "1206W4F470JT5E": "C17969",
        "0805W8F100JT5E": "C17415", "0805W8F1001T5E": "C17513", "0805W8F330JT5E": "C17634", "0805W8F4700T5E": "C17710", "25121WF300JT4E": "C620878", "0402WGF330JTCE": "C25105",
        "CL05A475KP5NRNC": "C368809", "CL05B104KO5NNNC": "C1525", "CL10A106KP8NNNC": "C19702", "CL21A106KAYNNNE": "C15850", "CL10A225KO8NNNC": "C23630",
        "CL10B224KA8NNNC": "C21120", "CL10C150JB8NNNC": "C1644", "CL10C471JB8NNNC": "C27694", "CL10C681JB8NNNC": "C30816", "CL21A226MAQNNNE": "C45783",
        "GRM1885C1H222JA01D": "C77033", "GRM2195C1H103JA01D": "C97905", "EEHZC1E221P": "C128444", "74HC165PW,118": "C80696", "74LVC2G17GW,125": "C80500",
        "ABM8-272-T3": "C20625731", "APS6404L-3SQR-SN": "C5333729", "ASE-24.576MHZ-LC-T": "C6159263", "B340A-13-F": "C85098", "BAT54S": "C7420333", "BLM21AG601SN1D": "C85837",
        "BLM21PG121SN1D": "C79382", "BZT52C20": "C727009", "CD74HC4067M96": "C496123", "DAC80501ZDGSR": "C1852033", "DM3AT-SF-PEJM5": "C114218", "FDS9435A": "C87670",
        "G6K-2F-Y DC12": "C397194", "H11L1SR2M": "C20082", "MCP4728T-E/UN": "C478093", "MCP6001T-I/OT": "C116490", "MF-LSMF300/24X-2": "C719172", "MMBT3904": "C20526",
        "MMBT3906": "C7420354", "OPA1678IDR": "C192421", "PCM3168APAPR": "C529289", "PCM5102APWR": "C107671", "RP2350B": "C42415655", "RT0603BRD0710KL": "C95204",
        "RT0603BRD0720KL": "C723637", "RT0603BRD076K65L": "C861536", "SM03B-SRSS-TB(LF)(SN)": "C160403", "SMBJ15CA": "C113989", "SN74AHCT1G125DBVR": "C7484",
        "SN74LVC244APWR": "C7668", "SRN4018-2R2M": "C913207", "SRR1260-220M": "C3224283", "TLV62569DBVR": "C141836", "TLV75518PDBVR": "C2877863", "TLV75533PDBVR": "C404027",
        "TLV803SDBZR": "C132016", "TPS2051CDBVR": "C129581", "TPS5430DDAR": "C9864", "TPS7A3301RGWR": "C90082", "TPS7A4701RGWR": "C90084", "USB4105-GF-A": "C3020560",
        "USBLC6-2SC6": "C7519", "W25Q128JVSIQ": "C97521", "XU316-1024-TQ128-C24": "C6362698", "X322524MOB4SI": "C70590", "CC0603KRX7R8BB334": "C107070",
        "0603CG4R7C500NT": "C1669", "CC0603JRNPO9BN561": "C107054", "0603CG122J500NT": "C68659", "CC0603JRNPO9BN332": "C107048", "PTS645SH50SMTR92LFS": "C221869",
        "SK6812mini-012": "C2886570", "PCA9548APW,118": "C21198", "HX PZ1.27-2x5P TP": "C41376037", "AOTA-B201610S3R3-101-T": "C42411119", "PJ-102AH": "C3096093",
        "SDS-50J": "C6216157", "67643-0910": "C2798029", "RK09K1130A5R or D-shaft equal, 10 k linear, 20 mm shaft": "C209779",
        "2x5 2.54 mm shrouded IDC box header, straight": "C2977596", "2x7 2.54 mm shrouded IDC box header, straight": "C2977595",
        "2x8 2.54 mm shrouded IDC box header, straight": "C2977594", "2x10 2.54 mm shrouded IDC box header, straight": "C2977593",
        "2x15 2.54 mm shrouded IDC box header, straight": "C49568045"}
MULT = {"R": 1, "k": 1e3, "M": 1e6}


def ohms(v):
    m = re.fullmatch(r"(\d+)([RkM])(\d*)", v)
    assert m, v
    return float(m[1] + "." + (m[3] or "0")) * MULT[m[2]]


def uniohm_code(o):
    """UniOhm 1% code: three digits and a power of ten; below 100 ohm the last character is J (33 ohm = 330J)."""
    if o < 1:
        return None
    if o < 100:
        assert o >= 10, "codes below 10 ohm are not handled"
        return f"{round(o * 10)}J"
    e = 0
    while o >= 1000:
        o, e = o / 10, e + 1
    return f"{round(o)}{e}"


def info(p, extra):
    if p.value in extra:
        return extra[p.value]
    if p.value in PARTS_:
        return PARTS_[p.value]
    pkg = (p.fp.split(":")[1].split("_") + [""])[1]
    if p.ref[0] == "R" and p.sym == "Device:R":
        if p.value == "0R":
            return f"0 ohm jumper {pkg}", f"0 ohm {pkg}"
        c = uniohm_code(ohms(p.value))
        return {"0402": f"0402WGF{c}TCE", "0603": f"0603WAF{c}T5E", "0805": f"0805W8F{c}T5E", "1206": f"1206W4F{c}T5E", "2512": f"25121WF{c}T4E"}[pkg], f"{p.value} 1% {pkg}"
    if p.ref[0] == "C":
        m, d = CAPS.get(f"{p.value} {pkg}") or CAPS[p.value]
        return m, d if pkg in d else f"{d} {pkg}"
    return p.mpn, p.value
