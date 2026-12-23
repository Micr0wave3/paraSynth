"""Loop stability of the two TPS5430 supplies, from the datasheet's compensation numbers (SLVS632, equation 15) and averaged small-signal models."""
import cmath, math
P2 = 2 * math.pi
FP0, FZ1, FZ2, FP1, FP2, FP3, VREF, GMOD = 2165, 2170, 2590, 24e3, 54e3, 440e3, 1.221, 25


def comp(f):
    z = lambda x: 1 + 1j * f / x
    return z(FZ1) * z(FZ2) / ((1j * f / FP0) * z(FP1) * z(FP2) * z(FP3))


def plant(f, L, C, esr, cer, vin, vo, io, invert, dcr=.04, rds=.11):
    """Output volts per volt at the internal comparator. Load is a constant current: the worst case for damping."""
    s = 1j * P2 * f
    zc = 1 / (1 / (esr + 1 / (s * C)) + (s * cer if cer else 0))
    zl = s * L + dcr + rds / 2
    if not invert:
        return GMOD * zc / (zl + zc)
    vt = vin + vo                              # the chip sees input plus output, and its ramp follows that sum
    D = vo / vt; I = io / (1 - D)
    # zl i = G vc - v ;  v = zc (D' i - I d) ;  d = (G vc - D v)/vt
    # v (1 + zc D'/zl - zc I D/vt) = G vc zc (D'/zl - I/vt)
    return GMOD * zc * ((1 - D) / zl - I / vt) / (1 + zc * (1 - D) / zl - zc * I * D / vt)


def margins(cff, r2, **k):
    r1 = 10e3
    fs = [10 ** (2.7 + i / 60) for i in range(200)]
    div = lambda f: r2 / (r2 + 1 / (1 / r1 + 1j * P2 * f * cff))      # divider with its feed-forward capacitor
    T = [comp(f) * plant(f, **k) * div(f) for f in fs]
    ph, last, acc = [], None, 0
    for t in T:                                # unwrapped phase
        a = math.degrees(cmath.phase(t))
        if last is not None:
            a += 360 * round((last - a) / 360)
        ph.append(a); last = a
    fc = [i for i in range(1, len(T)) if abs(T[i - 1]) >= 1 > abs(T[i])]
    i = fc[-1]
    g = [-20 * math.log10(abs(T[j])) for j in range(1, len(T)) if ph[j - 1] > -180 >= ph[j] and fs[j] > fs[i]]
    return fs[i], 180 + min(ph[j] for j in fc), g[0] if g else 99, len(fc)


bad = 0
for name, base, need in (("+5 V ", dict(cff=680e-12, r2=3240, L=22e-6, C=220e-6, esr=.027, cer=10e-6, vin=15, vo=5, io=2, invert=False), 45),
                         ("-14 V", dict(cff=3.3e-9, r2=953, L=22e-6, C=220e-6, esr=.027, cer=20e-6, vin=15, vo=14, io=.4, invert=True), 45)):
    worst = None
    for l in (.7, 1, 1.2):
        for c in (.7, 1, 1.2):
            for e in (.4, 1, 2):
                for io in (.05, 1, 1.5):
                    for v in (14, 15, 16):
                        k = dict(base, L=base["L"] * l, C=base["C"] * c, esr=base["esr"] * e, io=base["io"] * io, vin=v)
                        r = margins(**k)
                        if worst is None or r[1] < worst[0][1]:
                            worst = (r, (l, c, e, io, v))
    r = margins(**base)
    ok = worst[0][1] >= 45 and r[1] >= need and worst[0][2] > 6
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name} crossover {r[0]/1e3:.1f} kHz, phase margin {r[1]:.0f} deg, gain margin {r[2]:.0f} dB; "
          f"worst over part spread {worst[0][1]:.0f} deg, {worst[0][2]:.0f} dB at L,C,ESR,load x{worst[1][:4]}, {worst[1][4]} V in")
raise SystemExit(bad)
