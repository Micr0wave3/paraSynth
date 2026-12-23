"""Every size the case and the boards share. Writes dimensions.json and checks that it all fits.
Millimetres. X = left to right, Y = front to back, Z = up; panel items use Y along the sloping panel."""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, D, HF, HR = 424, 214, 66, 94              # outside width, depth, front and rear height
WALL, FLOOR, PANEL = 3, 3, 3
COL = [59 + 102 * c for c in range(4)]       # centres of the four board columns; the case splits between 2 and 3
SPLIT = 212
slope = math.atan2(HR - HF, D)
L = D / math.cos(slope)                      # panel length along the slope

boards, items, sockets = [], [], []


def board(name, design, cx, y0, w, h, level, holes):
    boards.append(dict(name=name, design=design, x=round(cx - w / 2, 3), y=y0, w=w, h=h, level=level,
                       holes=[[round(cx - w / 2 + a, 3), round(y0 + b, 3)] for a, b in holes]))


def corners(w, h, i=4):
    return [(i, i), (w - i, i), (i, h - i), (w - i, h - i)]


def item(kind, label, x, y, w, h=None):      # h None = round
    items.append(dict(kind=kind, label=label, x=round(x, 3), y=round(y, 3), w=w, h=h))


# ---------------------------------------------------------------- panel: 12 small boards, 4 designs
STEP_Y, LOW_Y, TOP_Y = 8, 40, 124            # front edges of the three rows of boards
for c, cx in enumerate(COL):
    board(f"steps {c + 1}", "step board", cx, STEP_Y, 98, 28, "panel", [(24.5, 4), (73.5, 4), (24.5, 24.5), (73.5, 24.5)]   # back pair stops the board tipping when a step is pressed
         )
    for k in range(4):
        item("step", str(c * 4 + k + 1), cx + (k - 1.5) * 25.5, STEP_Y + 15, 15, 15)
KNOBS = {(0, TOP_Y): (["A coarse", "A fine", "A wave", "A shape", "A level"], ["B coarse", "B fine", "B wave", "B shape", "B level"]),
         (1, TOP_Y): (["FM", "Ring / sync", "Noise / ext", "Detune"], ["Blend", "Width", "Feedback", "FB tone"]),
         (3, TOP_Y): (["Delay time", "Delay FB", "Reverb", "FX mix"], ["Glide", "Input gain", "Volume"]),
         (0, LOW_Y): (["F1 cutoff", "F1 reso", "F1 env", "F1 key", "Drive"], ["F2 cutoff", "F2 reso", "F2 env", "F2 key"]),
         (1, LOW_Y): ([f"E1 {s}" for s in "ADSR"], [f"E2 {s}" for s in "ADSR"]),
         (2, LOW_Y): ([f"E3 {s}" for s in "ADSR"], ["LFO1 rate", "LFO1 depth", "LFO2 rate", "LFO2 depth"])}
for (c, y), rows in KNOBS.items():
    board(f"knobs {c + 1}{'T' if y == TOP_Y else 'L'}", "knob board", COL[c], y, 98, 80, "panel", corners(98, 80))
    for r, names in enumerate(rows):
        for k, n in enumerate(names):
            item("knob", n, COL[c] + (k - 2) * 20.4, y + (59 if r == 0 else 21), 14)
board("screen", "screen board", COL[2], TOP_Y, 98, 80, "panel", corners(98, 80))
item("screen", "display", COL[2], TOP_Y + 46.8, 58, 44)
# MSP2807 module drawing v1.0: landscape, 86 x 50 x 5.6, display centre 38.1 from the end without the 14-pin header
MODULE = dict(name="MSP2807", x=COL[2] - 38.1, y=TOP_Y + 21.8, w=86, h=50, thick=5.6, parts_behind=2.2, header_x=COL[2] + 45.9)
for k in range(6):
    item("encoder", f"Enc {k + 1}", COL[2] + (k - 2.5) * 15.2, TOP_Y + 14.5, 11)
board("functions", "function board", COL[3], LOW_Y, 98, 80, "panel", corners(98, 80))
for k, n in enumerate(["Track 1", "Track 2", "Track 3", "Track 4", "Osc A", "Osc B", "Filter mode", "Routing",
                       "Arp", "Preset", "Menu", "Page", "Play", "Stop", "Record", "Shift"]):
    item("function", n, COL[3] + (k % 4 - 1.5) * 20.4, LOW_Y + 67 - (k // 4) * 18, 9, 9)

# ---------------------------------------------------------------- floor: voice cards in front, main boards behind
VOICE_Y, REAR = 6, D - WALL - 2              # rear edge of the main boards, 2 mm inside the back wall
for c, cx in enumerate(COL):                 # cards lie with their cable connectors towards the back
    board(f"voice {c + 1}", "voice card", cx, VOICE_Y, 98, 80, "floor", corners(98, 80))
for name, c, h in (("audio", 0, 98), ("digital", 1, 98), ("sockets", 2, 40), ("power and MIDI", 3, 98)):
    board(name, name + " board", COL[c], REAR - h, 98, h, "floor", corners(98, h))
# rear sockets, from the makers' drawings: opening width, height (None = round), middle above the board top, face beyond the board edge
SOCKET = {"jack6": (11.4, None, 6.5, 2.0),        # Neutrik NRJ4HF / NRJ6HF: shoulder touches the wall inside, threaded nose passes through for its nut
          "jack3": (6.5, None, 2.5, 2.9),         # CUI SJ1-3523N: 6 mm nose; needs a 12 mm wide, 2 mm deep sink outside so the plug seats
          "midi": (18.5, None, 10.0, 1.0),        # CUI SDS-50J: the plug's body passes through the opening
          "dc": (9.6, 11.6, 5.5, 4.5),            # CUI PJ-102AH: body passes through the wall
          "usb_c": (13, 7.5, 1.7, 0.6), "usb_a": (17, 9, 3.6, 0.6), "sd": (18, 12, 5.0, -0.55)}    # openings sized for the plug's grip or a fingertip; the card socket sits back so its solder tabs clear the board edge
SINK = {"jack3": (12, 2)}                         # round sink on the outside: diameter, depth
for b, row in (("audio", [("In L", "jack6", 17.53), ("In R", "jack6", 33.86), ("Phones", "jack6", 50.2), ("Out L", "jack6", 66.53), ("Out R", "jack6", 82.87)]),
               ("digital", [("USB computer", "usb_c", 23), ("USB host", "usb_a", 46.5), ("microSD", "sd", 72.5)]),
               ("sockets", [("Sustain", "jack6", 17.2), ("Expression", "jack6", 33.6), ("Clock in", "jack3", 46.7), ("Clock out", "jack3", 59.2), ("CV", "jack3", 71.7), ("Gate", "jack3", 84.2)]),
               ("power and MIDI", [("MIDI in", "midi", 19.9), ("MIDI out", "midi", 42.3), ("MIDI thru", "midi", 64.7), ("15 V DC", "dc", 82.6)])):
    bd = next(x for x in boards if x["name"] == b)
    for label, kind, x in row:
        w, h, up, face = SOCKET[kind]
        sockets.append(dict(board=b, label=label, kind=kind, x=round(bd["x"] + x, 2), w=w, h=h, up=up, face_past_board=face, sink=SINK.get(kind)))

STACK = dict(standoff=6, pcb=1.6, cable_plug=17, main_parts=17, panel_to_pcb=11, panel_plug=17, spare=4)
out = dict(units="mm", outside=dict(width=W, depth=D, height_front=HF, height_rear=HR, panel_length=round(L, 2), slope_deg=round(math.degrees(slope), 2)),
           wall=WALL, floor=FLOOR, panel=PANEL, split_x=SPLIT, stack=STACK, screen_module=MODULE, screw="M3", boards=boards, panel_items=items, sockets=sockets,
           estimates=["jack, MIDI and DC openings follow the makers' drawings; USB, card and ribbon plug sizes are typical values",
                      "only the voice card is a finished board; the other outlines are reservations"])
json.dump(out, open(os.path.join(HERE, "dimensions.json"), "w"), indent=1)

# ---------------------------------------------------------------- checks
bad = 0


def check(name, problems, ok="ok"):
    global bad
    bad += bool(problems)
    print(("FAIL " if problems else "PASS ") + name + ": " + ("; ".join(problems) if problems else ok))


def rect(o, m=0):                            # boards are corner based, panel items centre based
    if "design" in o:
        return o["x"] - m, o["y"] - m, o["x"] + o["w"] + m, o["y"] + o["h"] + m
    h = o["h"] or o["w"]
    return o["x"] - o["w"] / 2 - m, o["y"] - h / 2 - m, o["x"] + o["w"] / 2 + m, o["y"] + h / 2 + m


hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
nm = lambda o: o.get("name") or o["label"]
check("boards under 100 x 100", [nm(b) for b in boards if max(b["w"], b["h"]) >= 100], f"{len(boards)} boards, {len({b['design'] for b in boards})} designs")
for lv, limit in (("panel", L), ("floor", D)):
    bs = [b for b in boards if b["level"] == lv]
    check(f"{lv} boards apart", [f"{nm(a)} / {nm(b)}" for i, a in enumerate(bs) for b in bs[i + 1:] if hit(rect(a, 1), rect(b, .99))])
    check(f"{lv} boards inside walls", [nm(b) for b in bs if rect(b)[0] < WALL + 1 or rect(b)[2] > W - WALL - 1 or rect(b)[1] < WALL + 1 or rect(b)[3] > limit - WALL - 1])
    check(f"{lv} boards clear of the split", [nm(b) for b in bs if rect(b)[0] < SPLIT + 1 and rect(b)[2] > SPLIT - 1])
check("finger room between controls (3 mm)", [f"{nm(a)} / {nm(b)}" for i, a in enumerate(items) for b in items[i + 1:] if hit(rect(a, 1.5), rect(b, 1.49))])
check("every control sits on a panel board", [nm(i) for i in items if not any(b["level"] == "panel" and rect(b)[0] <= rect(i)[0] and rect(b)[2] >= rect(i)[2] and rect(b)[1] <= rect(i)[1] and rect(b)[3] >= rect(i)[3] for b in boards)])
check("panel screws clear of controls", [f"{nm(b)} / {nm(i)}" for b in boards if b["level"] == "panel" for h in b["holes"] for i in items
                                         if hit((h[0] - 3, h[1] - 3, h[0] + 3, h[1] + 3), rect(i))])
mod = (MODULE["x"], MODULE["y"], MODULE["x"] + MODULE["w"], MODULE["y"] + MODULE["h"])
check("screen module clear of board screw posts and encoders", [str(h) for b in boards if b["level"] == "panel" for h in b["holes"] if hit(mod, (h[0] - 3.5, h[1] - 3.5, h[0] + 3.5, h[1] + 3.5))]
      + [i["label"] for i in items if i["kind"] == "encoder" and hit(mod, (i["x"] - 6, i["y"] - 6.2, i["x"] + 6, i["y"] + 6.2))])
n = {k: sum(i["kind"] == k for i in items) for k in ("knob", "encoder", "step", "function", "screen")}
check("control counts match the spec", [] if n == dict(knob=50, encoder=6, step=16, function=16, screen=1) else [str(n)], str(n))
room = {"jack6": (9.32, 6.43), "jack3": (6.05, 6.05), "midi": (10, 10), "dc": (6, 4.5), "usb_c": (6.5, 6.5), "usb_a": (8.5, 8.5), "sd": (9, 9)}      # body each side of the socket's middle, seen from above with the rear on top
bodies = [(s["board"], s["label"], s["x"] - room[s["kind"]][0], s["x"] + room[s["kind"]][1]) for s in sockets]
check("socket bodies clear of each other", [f"{a[1]} / {b[1]}" for a, b in zip(bodies, bodies[1:]) if a[0] == b[0] and a[3] + .4 > b[2]])
check("socket bodies clear of the corner screws", [l for b, l, x0, x1 in bodies for bd in boards if bd["name"] == b and (x0 < bd["x"] + 7.5 or x1 > bd["x"] + 90.6)])
check("wall left between openings (2 mm)", [f"{a['label']} / {b['label']}" for a, b in zip(sockets, sockets[1:]) if a["board"] == b["board"]
      and b["x"] - a["x"] - (max(a["w"], (a["sink"] or [0])[0]) + max(b["w"], (b["sink"] or [0])[0])) / 2 < (2 if not a["sink"] and not b["sink"] else 1 if not a["sink"] or not b["sink"] else .4)])
S = STACK
under = lambda y: HF + (HR - HF) * y / D - PANEL / math.cos(slope) - S["panel_to_pcb"] - S["pcb"] - S["panel_plug"]
tight = min((under(b["y"]) - (FLOOR + S["standoff"] + S["pcb"] + (S["cable_plug"] if "voice" in nm(b) else S["main_parts"])), nm(b)) for b in boards if b["level"] == "floor")
check("height clearance", [] if tight[0] >= S["spare"] else [f"{tight[0]:.1f} mm at {tight[1]}"], f"{tight[0]:.1f} mm spare at the tightest place ({tight[1]})")
check("halves fit a 220 x 220 printer", [] if SPLIT <= 218 and L <= 218 and HR <= 220 else [f"{SPLIT} x {L:.1f}"], f"{SPLIT} x {L:.1f} mm")
sys.path.insert(0, os.path.join(HERE, "..", "voice-card", "gen"))
pl = {l.split()[0]: tuple(map(float, l.split()[1:3])) for l in open(os.path.join(HERE, "..", "voice-card", "gen", "placement.txt")) if l[0] == "H"}
v = next(b for b in boards if b["name"] == "voice 1")
check("voice card holes match the real board", [] if sorted(pl.values()) == sorted((round(a - v["x"], 3), round(b - v["y"], 3)) for a, b in v["holes"]) else [str(pl)])
sys.exit(bool(bad))
