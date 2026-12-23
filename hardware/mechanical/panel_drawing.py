"""Draws the front panel from dimensions.json."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(H, "dimensions.json")))
W, L = d["outside"]["width"], d["outside"]["panel_length"]
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 {W+8} {L+8}" width="1500" font-family="Arial" text-anchor="middle">',
     f'<rect x="0" y="0" width="{W}" height="{L}" rx="6" fill="#25282c"/>']
for b in d["boards"]:
    if b["level"] == "panel":
        o.append(f'<rect x="{b["x"]}" y="{L-b["y"]-b["h"]}" width="{b["w"]}" height="{b["h"]}" rx="2" fill="none" stroke="#4a5058" stroke-width=".4" stroke-dasharray="2 1.5"/>')
o.append(f'<line x1="{d["split_x"]}" x2="{d["split_x"]}" y1="0" y2="{L}" stroke="#d8a23a" stroke-width=".4"/>')
C = dict(knob="#d9dde2", encoder="#e08a3c", step="#4fb3a5", function="#8b95a1", screen="#0c1a2a")
for i in d["panel_items"]:
    x, y, w, h = i["x"], L - i["y"], i["w"], i["h"]
    if h:
        o.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="1.5" fill="{C[i["kind"]]}"/>')
    else:
        o.append(f'<circle cx="{x}" cy="{y}" r="{w/2}" fill="{C[i["kind"]]}"/><line x1="{x}" x2="{x}" y1="{y-w/2}" y2="{y-1}" stroke="#25282c" stroke-width="1"/>')
    if i["kind"] != "screen":
        o.append(f'<text x="{x}" y="{y+(h or w)/2+3.6}" font-size="2.9" fill="#e8ebee">{i["label"]}</text>')
open(os.path.join(H, "panel.svg"), "w", encoding="utf8").write("\n".join(o + ["</svg>"]))
