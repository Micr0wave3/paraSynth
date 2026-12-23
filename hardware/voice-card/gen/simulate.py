"""Checks the analog behaviour of the card using the parts and nets in design.py.

The Sound Semiconductor chips are modelled from datasheet control laws, not from
manufacturer models, so this proves scaling, responses and stability margins, not tone.
"""
import re, sys, json
import numpy as np
from design import PARTS
from spice import run

MODELS = """
.model dz d(is=1e-14 n=1.0 bv=2.7 ibv=5m rs=10 cjo=200p)
.model dsig d(is=2.5n n=1.75 rs=0.6 cjo=1p tt=4n)
.subckt opa p n o
Cd p n 6p
Cn n 0 6p
Rin p n 100meg
G1 0 x p n 1m
R1 x 0 501.2meg
C1 x 0 9.95p
B1 o1 0 V=11*tanh(V(x)/11)
Ro o1 o 45
.ends
.subckt vca iin vc iout
Vs iin 0 0
Rc vc 0 10k
B1 0 iout I=I(Vs)*exp(-V(vc)/0.28665)
Co iout 0 8p
.ends
.subckt ladder inp inn out fc q vp vm
Rb1 inp 0 10meg
B1 0 out I=400u*tanh((V(inp)-V(inn))/38.9m)
Vq q 0 0
Rf fc 0 1meg
Ib 0 fc 4u
.ends
""".strip().splitlines()

UNIT = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "k": 1e3, "R": 1.0, "M": 1e6}


def val(s):
    s = s.split()[0]
    m = re.fullmatch(r"(\d+)([pnukRM])(\d*)", s)
    if m:
        return float(m[1] + "." + (m[3] or "0")) * UNIT[m[2]]
    raise ValueError(s)


def deck(dac, modes, ac=None, drive=None):
    """dac: 8 output voltages; modes: set of HP UBP LBP LP SER; ac: codec channel with the test signal."""
    n = lambda x: "0" if x == "GND" else x.replace("+", "P").replace("-", "N")
    L = list(MODELS)
    L += ["Vp P12V 0 12", "Vm N12V 0 -12", "V5 P5VA 0 5", "Vr VREF 0 2.5"]
    for ch in "AB":
        a = 0.5 if ac == ch else 0
        L += [f"V{ch}p {ch}_P 0 dc 2.5 ac {a}", f"V{ch}n {ch}_N 0 dc 2.5 ac {-a}"]
    names = [PARTS["U8"].pins[str(p)] for p in (2, 3, 4, 5, 8, 9, 10, 11)]
    L += [f"Vd{i} {c} 0 {v}" for i, (c, v) in enumerate(zip(names, dac))]
    for p in PARTS.values():
        q = {k: n(v) if v else None for k, v in p.pins.items()}
        r = p.ref
        if any(v in ("SDA", "SCL", "P3V3", "SDO_R", "CS_SW", "P12V_IN", "N12V_IN") for v in q.values()):
            continue
        if r[0] == "R":
            L.append(f"{r} {q['1']} {q['2']} {val(p.value)}")
        elif r[0] == "C":
            L.append(f"{r} {q['1']} {q['2']} {val(p.value)}")
        elif p.value.startswith("BZT"):
            L.append(f"{r} {q['2']} {q['1']} dz")
        elif p.value == "1N4148W":
            L.append(f"{r} {q['2']} {q['1']} dsig")
        elif p.value == "OPA1679":
            for u, (o, i, pp) in zip("ABCD", ((1, 2, 3), (7, 6, 5), (8, 9, 10), (14, 13, 12))):
                L.append(f"X{r}{u} {q[str(pp)]} {q[str(i)]} {q[str(o)]} opa")
        elif p.value == "SSI2164":
            for u, (i, c, o) in zip("1234", ((2, 3, 4), (7, 6, 5), (10, 11, 12), (15, 14, 13))):
                L.append(f"X{r}{u} {q[str(i)]} {q[str(c)]} {q[str(o)]} vca")
        elif p.value == "SSI2144":
            L.append(f"X{r} {q['1']} {q['2']} {q['3']} {q['15']} {q['14']} 0 0 ladder")
        elif p.value == "74HC4053":
            for z, y1, y0, s in ((14, 13, 12, 11), (15, 1, 2, 10), (4, 3, 5, 9)):
                sel = q[str(s)]
                if q[str(z)] == "0":
                    continue
                on = sel[3:] in modes
                L += [f"R{r}a{z} {q[str(z)]} {q[str(y1)]} {80 if on else 1e10}",
                      f"R{r}b{z} {q[str(z)]} {q[str(y0)]} {1e10 if on else 80}",
                      f"C{r}a{z} {q[str(z)]} 0 25p", f"C{r}b{z} {q[str(y1)]} 0 8p"]
    # nets whose only drivers were skipped
    # the ladder model has no internal filter, so its capacitor pins need a DC path
    L += [f"Rl{i} F1_C{i // 2 + 1}{'AB'[i % 2]} 0 1meg" for i in range(8)]
    return L + [".options rshunt=1e12 gmin=1e-11 itl1=500"]


OPEN = [2.5, 0, 0, 0, 3.3, 3.3, 0, 3.3]          # filter 2 straight to L, everything else shut
MODES = {"LP3": {"LP"}, "LP2": {"LBP", "LP"}, "HP3": {"HP"}, "HP2": {"HP", "UBP"}, "BP2": {"UBP", "LBP"},
         "NP2": {"HP", "UBP", "LBP", "LP"}, "AP1": {"HP", "LP"}, "LBP": {"LBP"}, "UBP": {"UBP"},
         "HP1NP2": {"HP", "LBP"}, "LP1NP2": {"LP", "UBP"}}
fails = []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok:
        fails.append(name)


def sweep(dac, modes, src="B", node="VO_L", lo=5, hi=5e6, pts=60):
    g = run(deck(dac, modes, ac=src), f"ac dec {pts} {lo} {hi}")
    return g("frequency").real, 20 * np.log10(np.abs(g(node)) + 1e-15)


def d(**k):
    v = list(OPEN)
    for a, b in k.items():
        v[int(a[1:])] = b
    return v


if __name__ == "__main__":
    at = lambda f, m, x: float(np.interp(np.log10(x), np.log10(f), m))
    # cutoff tracking, measured as the -3 dB point of the 3-pole low-pass
    fc = {}
    for v in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5):
        f, m = sweep(d(d2=v), MODES["LP3"], lo=0.5, hi=1e6)
        top = int(np.argmax(m)); fc[v] = float(f[top + np.argmax(m[top:] < m[top] - 3)])
    check("filter 2 sweep", fc[0.0] > 20e3 and fc[2.5] < 20, ", ".join(f"{k} V={x:.4g} Hz" for k, x in fc.items()))
    step = np.log2(fc[0.5] / fc[1.5])
    check("filter 2 octaves per volt", 4.7 < step < 5.4, f"{step:.2f}")

    curves = {}
    slope = {"LP3": (-18, 0), "LP2": (-12, 0), "HP3": (0, 18), "HP2": (0, 12), "BP2": (-6, 6), "LBP": (-12, 6), "UBP": (-6, 12)}
    for name, s in MODES.items():
        f, m = sweep(d(d2=1.0), s, lo=10, hi=1e5)
        curves[name] = [f.tolist(), m.tolist()]
        F = fc[1.0]
        if name in slope:
            up = (at(f, m, F * 16) - at(f, m, F * 8))
            dn = (at(f, m, F / 8) - at(f, m, F / 16))
            hs, ls = slope[name]
            check(f"mode {name}", abs(up - hs) < 3 and abs(dn - ls) < 3, f"{dn:+.1f} dB/oct below, {up:+.1f} above")
        elif "NP" in name:
            check(f"mode {name}", m.min() < max(at(f, m, F / 10), at(f, m, F * 10)) - 25, f"deepest point {m.min():.0f} dB")
        else:
            band = m[(f > F / 10) & (f < F * 10)]
            print(f"info mode {name}: {band.min():.1f} to {band.max():.1f} dB at minimum resonance")
    pk = []
    for q in (0, 0.2, 0.5, 0.7, 0.9):
        f, m = sweep(d(d2=1.0, d3=q), MODES["LP3"], lo=20, hi=2e4, pts=300)
        pk.append(float(m.max() - m[0]))
    curves["_q"] = pk
    check("filter 2 resonance rises", all(b >= a - 0.1 for a, b in zip(pk, pk[1:])) and pk[-1] > 20, " ".join(f"{x:.1f}" for x in pk) + " dB peak")

    # above about 1 V the filter should oscillate by itself at a controlled level
    L = deck(d(d2=1.0, d3=1.75), MODES["LP3"]) + ["Ikick 0 F2_SUM pulse(0 20u 0 1u 1u 200u 1)"]
    g = run(L, "tran 5u 120m 80m 5u")
    x, tm = g("F2_LP"), g("time")
    z = np.where((x[:-1] < x.mean()) & (x[1:] >= x.mean()))[0]
    f0 = (len(z) - 1) / (tm[z[-1]] - tm[z[0]]) if len(z) > 2 else 0
    # 33k with 120p, times the cell's gain at 1.0 V (-33 mV per dB)
    want = 1 / (2 * np.pi * 33e3 * 120e-12) * 10 ** (-1.0 / 0.033 / 20)
    check("self-oscillation", 2 < np.ptp(x) < 9 and abs(f0 / want - 1) < 0.2, f"{np.ptp(x):.1f} V peak to peak at {f0:.0f} Hz with 1.0 V cutoff, {want:.0f} Hz calculated")

    # the same at the very top of the range: still a clean tone at the filter's own frequency, not a megahertz howl
    L = deck(d(d2=0.0, d3=1.75), MODES["LP3"]) + ["Ikick 0 F2_SUM pulse(0 20u 0 100n 100n 5u 1)"]
    g = run(L, "tran 100n 3m 2m 100n")
    x, tm = g("F2_LP"), g("time")
    z = np.where((x[:-1] < x.mean()) & (x[1:] >= x.mean()))[0]
    f0 = (len(z) - 1) / (tm[z[-1]] - tm[z[0]]) if len(z) > 2 else 0
    check("self-oscillation fully open", 1 < np.ptp(x) < 12 and 20e3 < f0 < 80e3, f"{np.ptp(x):.1f} V peak to peak at {f0:.0f} Hz with 0 V cutoff")
    f, m = sweep(d(d2=0.0, d3=0.9), MODES["LP3"], lo=1e3, hi=5e7, pts=200)
    top = f[int(np.argmax(m))]
    check("resonant peak fully open", 20e3 < top < 80e3 and m[f > 1e6].max() < m[0] - 40, f"peak {m.max() - m[0]:.1f} dB at {top:.0f} Hz; above 1 MHz {m[f > 1e6].max() - m[0]:.0f} dB")

    # hidden instability: look for peaks far above the audio band on every op-amp output
    worst = (-999, "")
    for modes in (set(), MODES["NP2"], MODES["NP2"] | {"SER"}):
        g = run(deck(d(d2=0.0), modes, ac="B"), "ac dec 40 50k 50meg")
        f = g("frequency").real
        for net in ("RXB", "F2_HP", "F2_UBP", "F2_LBP", "F2_LP", "F2_LOOP", "F2_DIFF", "F2_OUT", "VO_L", "RET_A"):
            m = 20 * np.log10(np.abs(g(net)) + 1e-15)
            i = f > 2e5
            rise = float(np.max(m[i] - np.minimum.accumulate(m[i])))
            worst = max(worst, (rise if m[i].max() > -40 else -999, net))
    check("no ultrasonic peaking", worst[0] < 6, f"largest rise {worst[0]:.1f} dB on {worst[1]}")

    # control scaling
    for v, want in ((0, 89.1), (2.5, 0), (5, -89.1)):
        g = run(deck(d(d0=v), set()), "op")
        x = float(g("F1_FC")[0]) * 1e3
        check(f"SSI2144 pin 15 at DAC {v} V", abs(x - want) < 6 and -120 < x < 150, f"{x:+.1f} mV")
    print(f"info pin 15 with op-amp stuck at +-12 V rail: +-{12 / 101 * 1e3 + 4:.0f} mV (limit -120/+150)")
    check("pin 15 safe at rails", 12 / 101 * 1e3 + 4 < 150 and 12 / 101 * 1e3 - 4 < 120, "ok")
    g = run(deck(d(d1=4.9), set()), "op")
    iq = float(g("CV_F1_Q")[0] - g("F1_Q")[0]) / 10e3 * 1e6
    check("resonance current reaches oscillation", 450 < iq < 1000, f"{iq:.0f} uA")

    # reset and mute
    r = [2.5] * 8
    g = run(deck(r, set()), "op")
    for c in ("VC_F1L", "VC_F1R", "VC_F2L", "VC_F2R"):
        att = -float(g(c)[0]) / 0.033
        check(f"VCA {c} at reset", att < -70, f"{att:.0f} dB")
    for src, modes in (("A", set()), ("B", MODES["NP2"]), ("A", MODES["NP2"] | {"SER"})):
        for node in ("VO_L", "VO_R"):
            f, m = sweep(r, modes, src=src, node=node, lo=20, hi=2e4)
            check(f"silent at reset ({src}, {len(modes)} switches on, {node})", m.max() < -65, f"{m.max():.0f} dB whole path, full-scale input")
    f, m = sweep(d(d2=0.0), set(), lo=20, hi=2e4)
    check("silent with all modes off", m.max() < -80, f"{m.max():.0f} dB")
    # levels
    f, m = sweep([2.5, 0, 0, 0, 0, 3.3, 3.3, 3.3], set(), src="A", lo=20, hi=2e4)
    print(f"info filter 1 path gain, no filtering: {at(f, m, 1000):+.1f} dB; droop at 20 Hz {at(f, m, 20) - at(f, m, 1000):+.2f} dB, 20 kHz {at(f, m, 2e4) - at(f, m, 1000):+.2f} dB")
    f, m = sweep(d(d2=0.0), MODES["LP3"], lo=20, hi=2e4)
    print(f"info filter 2 path gain, wide open: {at(f, m, 1000):+.1f} dB")
    json.dump(curves, open("sim_curves.json", "w"))
    print("\nFAILED: " + ", ".join(fails) if fails else "\nALL CHECKS PASSED")
    sys.exit(bool(fails))
