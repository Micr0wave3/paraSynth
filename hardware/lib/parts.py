"""Shared part helpers. A board's design.py does `from parts import *`, calls board() once, then adds parts."""
import json, os
from collections import namedtuple, OrderedDict
from cables import CABLES

Part = namedtuple("Part", "ref sym fp value pins block near mpn at side hand")
PARTS, CFG, _n = OrderedDict(), {}, {}
SM = lambda k, n: f"{k}_SMD:{k[0]}_{n}"
R0603, C0603 = SM("Resistor", "0603_1608Metric"), SM("Capacitor", "0603_1608Metric")
R0805, R1206, R2512 = (SM("Resistor", s) for s in ("0805_2012Metric", "1206_3216Metric", "2512_6332Metric"))
R0402 = SM("Resistor", "0402_1005Metric")
C0402, C0805, C1206, C1210 = (SM("Capacitor", s) for s in ("0402_1005Metric", "0805_2012Metric", "1206_3216Metric", "1210_3225Metric"))
SO8, SO14, SO16 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
TS16, TS20 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"
S235, S236, S23 = "Package_TO_SOT_SMD:SOT-23-5", "Package_TO_SOT_SMD:SOT-23-6", "Package_TO_SOT_SMD:SOT-23"
MECH = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mechanical", "dimensions.json")))


def board(name, title, w, h, **k):
    CFG.update(dict(name=name, title=title, w=w, h=h, layers=2, planes=[], zones=None, flags=["GND"], blocks=[], seeds={}, texts=[],
                    heavy="", light="", wide="", viapad=[], half=[0.1, 0.2], keep=[], radius=3.0, clearance=0.2, classes={}, passes=40, stitch=[], prewire=[]), **k)
    if not CFG["zones"]:
        CFG["zones"] = [("F.Cu", "GND"), ("B.Cu", "GND")]


def add(ref, sym, fp, value, pins, block, near=None, mpn="", at=None, side="F", hand=False):
    assert ref not in PARTS, ref
    PARTS[ref] = Part(ref, sym, fp, value, {str(k): v for k, v in pins.items()}, block, near and (near[0], str(near[1])), mpn, at, side, hand)


def nxt(p):
    _n[p] = _n.get(p, 0) + 1
    return f"{p}{_n[p]}"


def R(value, a, b, block, near=None, fp=R0603):
    add(nxt("R"), "Device:R", fp, value, {1: a, 2: b}, block, near)


def C(value, a, b, block, near=None, fp=C0603):
    add(nxt("C"), "Device:C", fp, value, {1: a, 2: b}, block, near)


def decouple(ref, pin, net, value="100n", fp=C0603, block="Decoupling"):
    C(value, net, "GND", block, near=(ref, str(pin)), fp=fp)


def pull4(nets_, rail, block, value="10k x4"):
    """Four pull-ups in one package; element k is pins k and 9-k."""
    pins = {}
    for i, n in enumerate(nets_ + [None] * (4 - len(nets_))):
        pins.update({i + 1: n, 8 - i: rail if n else None})
    add(nxt("RN"), "Device:R_Pack04", "Resistor_SMD:R_Array_Convex_4x0603", value, pins, block)


def cable(ref, name, block="Connectors", at=None, side="F", label=None, **rename):
    """Shrouded header carrying one of the shared cables. rename maps a ribbon name to this board's net."""
    n = CABLES[name]
    half = len(n) // 2
    add(ref, f"Connector_Generic:Conn_02x{half:02d}_Odd_Even", f"Connector_IDC:IDC-Header_2x{half:02d}_P2.54mm_Vertical",
        label or f"{name} {len(n)}-way", {i + 1: rename.get(ALIAS.get(x, x), x) for i, x in enumerate(n)}, block, at=at, side=side, hand=True)
    PARTS[ref].pins["_cable"] = name


ALIAS = {"+12V": "P12", "-12V": "N12", "+5V": "P5", "+3V3": "P3V3", "+3V3A": "P3V3A"}


def idc(ref, cx, cy, ways, horizontal=True, side="F", flip=False):
    """Footprint origin (pin 1) that puts a header's middle at cx, cy."""
    L = (ways // 2 - 1) * 2.54
    q = 1 if horizontal else 0
    s = -1 if side == "B" else 1                      # flipped to the back, KiCad's row runs the other way
    mx, my = 1.27, s * L / 2                          # middle of the pins from pin 1, unturned
    if q:
        mx, my = my, -mx
    if flip:
        mx, my, q = -mx, -my, q + 2
    return round(cx - mx, 3), round(cy - my, 3), q


def holes(pts, fp="MountingHole:MountingHole_3.2mm_M3"):
    for x, y in pts:
        add(nxt("H"), "Mechanical:MountingHole", fp, "M3", {}, "Mounting", at=(x, y, 0))


def tp(net, block="Test points"):
    add(nxt("TP"), "Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.5mm", net, {1: net}, block)


def panel_items(board_name):
    """Controls on one panel board, in board coordinates (y down, rear edge at the top)."""
    b = next(x for x in MECH["boards"] if x["name"] == board_name)
    return [(i["label"], round(i["x"] - b["x"], 3), round(b["h"] - (i["y"] - b["y"]), 3)) for i in MECH["panel_items"]
            if b["x"] <= i["x"] <= b["x"] + b["w"] and b["y"] <= i["y"] <= b["y"] + b["h"]]


def panel_holes(board_name):
    b = next(x for x in MECH["boards"] if x["name"] == board_name)
    return [(round(x - b["x"], 3), round(b["h"] - (y - b["y"]), 3)) for x, y in b["holes"]]


def nets():
    d = OrderedDict()
    for p in PARTS.values():
        for k, v in p.pins.items():
            if v and k != "_cable":
                d.setdefault(v, []).append((p.ref, k))
    return d


def socket(ref, board_name, label, pins, block, value=None):
    """A rear socket at the place the case expects it. Every kind turned so its opening faces the rear edge (the top of the board)."""
    s = next(x for x in MECH["sockets"] if x["board"] == board_name and x["label"] == label)
    x = s["x"] - next(b["x"] for b in MECH["boards"] if b["name"] == board_name)
    k, out = s["kind"], s["face_past_board"]
    sym, fp, v, dx, dy, q = {
        "jack6": (("AudioJack3_Switch", "NRJ6HF") if "R" in pins else ("AudioJack2_Switch", "NRJ4HF")) + (None, -7.23, 16.95, 1),
        "jack3": ("AudioJack3", "SJ1-3523N", None, 0, 6.5, 2), "midi": ("SDS-50J", "DIN5_SDS-50J", "SDS-50J", 0, 0, 0),
        "dc": ("Barrel_Jack_Switch", "PJ-102AH", "PJ-102AH", 0, 13.7, 2),
        "usb_c": ("USB_C_Receptacle_USB2.0_16P", "USB4105", "USB4105-GF-A", 0, 3.73, 2), "usb_a": ("USB_A", "USB_A_67643", "67643-0910", 3.5, 13.04, 2),
        "sd": ("Micro_SD_Card_Det2", "DM3AT", "DM3AT-SF-PEJM5", 0, 8.32, 2)}[k]
    lib = {"jack6": "Connector_Audio", "jack3": "Connector_Audio", "midi": "paraSynth", "dc": "Connector", "usb_c": "Connector", "usb_a": "Connector", "sd": "Connector"}[k]
    add(ref, f"{lib}:{sym}", "paraSynth:" + fp, label, pins, block, at=(round(x + dx, 3), round(dy - out, 3), q), hand=k not in ("usb_c", "sd"), mpn=v or fp)


def heatpad(net, x, y, n=3, pitch=1.0):
    """0.3 mm vias under a chip's metal pad (KiCad's ready-made ones are 0.2 mm, which costs extra to drill)."""
    m = (n - 1) / 2
    CFG["stitch"] += [(net, round(x + (i - m) * pitch, 2), round(y + (j - m) * pitch, 2)) for i in range(n) for j in range(n)]


def ic(name, table, desc="", types=""):
    """Our own symbol from a maker's pin table: 'PIN name type side' entries; returns the matching SHEET entry."""
    from symbols import make
    rows = [t.split() for t in table.strip().split("\n")]
    make(name, [None if r == ["-"] else (r[0], r[1], r[2], r[3]) for r in rows], desc)
    return {r[0]: r[1] for r in rows if r != ["-"]}
