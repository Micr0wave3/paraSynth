"""python make.py <board> [all|sch|place|route|drc|fab|render] [seconds per placement]   (run with KiCad's Python)"""
import glob, json, os, re, shutil, subprocess, sys
from load import *
LIB = os.path.dirname(os.path.abspath(__file__))
what = sys.argv[2] if len(sys.argv) > 2 else "all"
secs = sys.argv[3] if len(sys.argv) > 3 else "25"
STEPS = ["sch", "place", "route", "drc", "fab"]
todo = STEPS if what == "all" else STEPS[STEPS.index(what.rstrip("+")):] if what.endswith("+") else what.split(",")


def tool(n):
    r = subprocess.run([sys.executable, os.path.join(LIB, n + ".py"), sys.argv[1]], capture_output=True, text=True)
    out = [l for l in (r.stdout + r.stderr).splitlines() if l.strip() and "Debug" not in l and "duplicate image handler" not in l]
    print("\n".join(out[-14:]))
    if r.returncode:
        sys.exit(f"{NAME}: {n} failed")


def java(*a):
    return ["java", "-Xmx1500m", f"-Ddir={GEN}", os.path.join(LIB, "Layout.java"), *a]


def report(kind, f):
    j = json.load(open(f, encoding="utf8"))
    if kind == "erc":
        v = [x for s in j["sheets"] for x in s["violations"]]
        print(f"rule check, schematic: {len(v)} problems")
    else:
        cut = set(open(gen("trimmed.txt")).read().split()) if os.path.exists(gen("trimmed.txt")) else set()
        own = [x for x in j["violations"] if x["type"] == "lib_footprint_mismatch" and x["items"][0]["description"].split()[-1] in cut]
        j["violations"] = [x for x in j["violations"] if x not in own]
        if own:
            print("printed outline trimmed on purpose:", ", ".join(x["items"][0]["description"] for x in own))
        v = j["violations"] + j["unconnected_items"] + j["schematic_parity"]
        print(f"rule check, board: {len(j['violations'])} violations, {len(j['unconnected_items'])} unconnected, {len(j['schematic_parity'])} differences from schematic")
    kinds = {}
    for x in v:
        kinds.setdefault(x["type"], []).append(x)
    for k, l in kinds.items():
        print(f"  {len(l)} x {k}: " + "; ".join(i["description"][:70] + (f" @{i['pos']['x']:.1f},{i['pos']['y']:.1f}" if "pos" in i else "") for i in l[0]["items"][:2]))
    return len(v)


if "sch" in todo:
    tool("sch"); tool("check")
    subprocess.run([CLI, "sch", "erc", "--severity-all", "--format", "json", "-o", gen("erc.json"), at(NAME + ".kicad_sch")], capture_output=True)
    if report("erc", gen("erc.json")):
        sys.exit(f"{NAME}: schematic rule check not clean")
if "place" in todo:
    tool("geom")
    for f in glob.glob(gen("placement_*.txt")):
        os.remove(f)
    ps = [subprocess.Popen(java("place", secs, str(s)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for s in (1, 2, 3)]
    outs = [p.communicate()[0] for p in ps]
    best = None
    for f in glob.glob(gen("placement_*.txt")):
        c = open(f).readline().split()
        k = (int(c[2]), float(c[1]))
        if best is None or k < best[0]:
            best = (k, f)
    if best is None:
        sys.exit(outs[0][-1500:])
    shutil.copy(best[1], gen("placement.txt"))
    n = re.search(r"_(\d+)\.txt", best[1])[1]
    print(next(o for o in outs if f"seed {n} " in o).strip()[-600:])
    if best[0][0]:
        sys.exit(f"{NAME}: parts overlap")
if "route" in todo:
    if os.path.exists(gen("trimmed.txt")):
        os.remove(gen("trimmed.txt"))
    tool("pcb"); tool("freeroute"); tool("widen")
if "drc" in todo:
    tool("trim")
    subprocess.run([CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json", "-o", gen("drc.json"), at(NAME + ".kicad_pcb")], capture_output=True)
    if report("drc", gen("drc.json")):
        sys.exit(f"{NAME}: board rule check not clean")
if "fab" in todo:
    tool("fab")
    subprocess.run([CLI, "sch", "export", "pdf", "-o", at(NAME + "-schematic.pdf"), at(NAME + ".kicad_sch")], capture_output=True)
if "fab" in todo or "render" in todo:
    tool("models")
    for side in ("top", "bottom"):
        subprocess.run([CLI, "pcb", "render", "--side", side, "--zoom", "0.84", "-w", "1600", "-h", "1300", "-o", at(f"render-{side}.png"), at(NAME + ".kicad_pcb")], capture_output=True)
print(f"{NAME}: done ({what})")
