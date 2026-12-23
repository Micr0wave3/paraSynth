"""Writes our few own footprints into paraSynth.pretty. Run once with KiCad's Python."""
import os
import pcbnew
F = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paraSynth.pretty")
mm = pcbnew.FromMM


def save(f, name, desc):
    f.SetFPID(pcbnew.LIB_ID("paraSynth", name))
    f.SetLibDescription(desc)
    f.SetExcludedFromBOM(False); f.SetExcludedFromPosFiles(False)
    pcbnew.PCB_IO_KICAD_SEXPR().FootprintSave(OUT, f)


def courtyard(f, pts):
    for g in list(f.GraphicalItems()):
        if g.GetLayer() == pcbnew.F_CrtYd:
            f.Delete(g)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.F_CrtYd); s.SetWidth(mm(.05))
        s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
        f.Add(s)


def bare(f, layers=(pcbnew.F_SilkS,)):
    """Sockets overhang the board edge, so their printed outline goes; the board prints each socket's name instead."""
    for g in list(f.GraphicalItems()):
        if g.GetLayer() in layers and not isinstance(g, pcbnew.PCB_TEXT):
            f.Delete(g)


if __name__ == "__main__":
    f = pcbnew.FootprintLoad(F + r"\Rotary_Encoder.pretty", "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm")
    courtyard(f, [(-1.2, -1.2), (1.1, -1.2), (1.1, -4.64), (16.05, -4.64), (16.05, 9.64), (1.1, 9.64), (1.1, 6.2), (-1.2, 6.2)])
    save(f, "EC11E_Switch_TightCourtyard", "KiCad's Alps EC11E switch encoder footprint with the courtyard cut in around the three pins")

    # Neutrik slim jacks (drawing ST-NRJ4HF): body 15.75 wide, shoulder plane at x = 16.95, axis at y = 7.23
    for n in ("NRJ4HF", "NRJ6HF"):
        f = pcbnew.FootprintLoad(F + r"\Connector_Audio.pretty", f"Jack_6.35mm_Neutrik_{n}_Horizontal")
        courtyard(f, [(-7.6, -2.25), (17.0, -2.25), (17.0, 13.8), (-7.6, 13.8)])
        bare(f)
        save(f, n, f"KiCad's Neutrik {n} footprint, courtyard drawn to the body so sockets can sit 16.3 mm apart")
    f = pcbnew.FootprintLoad(F + r"\Connector_Audio.pretty", "Jack_3.5mm_CUI_SJ1-3523N_Horizontal")
    courtyard(f, [(-6.1, -7.85), (6.1, -7.85), (6.1, 6.5), (-6.1, 6.5)])
    bare(f, (pcbnew.F_SilkS, pcbnew.Edge_Cuts))
    for p in f.Pads():                                     # the maker's drawing asks for 0.8 x 1.5 slots
        if p.GetNumber():
            a, c = (1.5, .8) if p.GetNumber() == "S" else (.8, 1.5)
            p.SetShape(pcbnew.PAD_SHAPE_OVAL); p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
            p.SetDrillSize(pcbnew.VECTOR2I(mm(a), mm(c))); p.SetSize(pcbnew.VECTOR2I(mm(a + .8), mm(c + .8)))
    save(f, "SJ1-3523N", "CUI SJ1-3523N, KiCad's footprint with the drawing's 0.8 x 1.5 slots and a plain courtyard")
    f = pcbnew.FootprintLoad(F + r"\Connector_BarrelJack.pretty", "BarrelJack_CUI_PJ-102AH_Horizontal")
    bare(f)
    save(f, "PJ-102AH", "KiCad's CUI PJ-102AH footprint without the printed outline")

    # CUI SDS-50J, drawing of 04/26/2012: 5-pin DIN for MIDI. Origin on the face, face towards -y, pin names as in the drawing.
    f = pcbnew.FOOTPRINT(None)
    f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for num, x, y, d in (("SH", -2.5, 2.5, 1.3), ("SH", 2.5, 2.5, 1.3), ("1", -7.5, 12.5, 1.3), ("2", 0, 12.5, 1.3), ("3", 7.5, 12.5, 1.3),
                         ("4", -5, 15, 1.3), ("5", 5, 15, 1.3), ("", -7.5, 7.5, 2.4), ("", 7.5, 7.5, 2.4)):
        p = pcbnew.PAD(f)
        p.SetNumber(num); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); p.SetDrillSize(pcbnew.VECTOR2I(mm(d), mm(d)))
        size = d if not num else 2.0
        p.SetSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH if num else pcbnew.PAD_ATTRIB_NPTH)
        p.SetLayerSet(p.PTHMask() if num else p.UnplatedHoleMask())
        f.Add(p)
    for layer, w, pts in ((pcbnew.F_Fab, .1, [(-10, 0), (10, 0), (10, 15.8), (-10, 15.8)]), (pcbnew.F_CrtYd, .05, [(-10.25, -.25), (10.25, -.25), (10.25, 16.3), (-10.25, 16.3)])):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if a and b:
                g = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_SEGMENT)
                g.SetLayer(layer); g.SetWidth(mm(w))
                g.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); g.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
                f.Add(g)
    save(f, "DIN5_SDS-50J", "CUI SDS-50J 5-pin 180 degree DIN socket, from the maker's PCB layout")

    # XMOS XU316-1024-TQ128: 14 x 14 mm body, 0.4 mm pitch, 4.7 mm metal pad (datasheet package drawing: 4.4 to 5.0)
    f = pcbnew.FootprintLoad(F + r"\Package_QFP.pretty", "TQFP-128_14x14mm_P0.4mm")
    p = pcbnew.PAD(f)
    p.SetNumber("129"); p.SetShape(pcbnew.PAD_SHAPE_RECT); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetSize(pcbnew.VECTOR2I(mm(4.7), mm(4.7))); p.SetPosition(pcbnew.VECTOR2I(0, 0))
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); p.SetLayerSet(ls)
    f.Add(p)
    for x in (-1.15, 1.15):                                # solder paste in four windows, about two thirds of the pad
        for y in (-1.15, 1.15):
            p = pcbnew.PAD(f)
            p.SetNumber(""); p.SetShape(pcbnew.PAD_SHAPE_RECT); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            p.SetSize(pcbnew.VECTOR2I(mm(1.9), mm(1.9))); p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Paste); p.SetLayerSet(ls)
            f.Add(p)
    save(f, "XU316_TQFP-128_EP4.7", "KiCad's TQFP-128 14x14 0.4 mm footprint with the XU316's 4.7 mm metal pad")

    # 0402 with the slightly narrower pads Raspberry Pi uses, so the switching track fits between them
    f = pcbnew.FootprintLoad(F + r"\Capacitor_SMD.pretty", "C_0402_1005Metric")
    for p in f.Pads():
        p.SetSize(pcbnew.VECTOR2I(mm(.47), mm(.54)))
        p.SetPosition(pcbnew.VECTOR2I(mm(-.515 if p.GetNumber() == "1" else .515), 0))
    save(f, "C_0402_RP2350", "0402 with 0.56 mm between the pads, after the RP2350 hardware design guide's regulator layout")
    for lib, n, new in (("Connector_USB", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "USB4105"),
                        ("Connector_USB", "USB_A_Molex_67643_Horizontal", "USB_A_67643"), ("Connector_Card", "microSD_HC_Hirose_DM3AT-SF-PEJM5", "DM3AT")):
        f = pcbnew.FootprintLoad(F + "\\" + lib + ".pretty", n)
        bare(f)
        if new == "USB4105":                     # the outer ground pads sit 0.19 mm from the locating holes; shorten them there to leave 0.26 mm
            for p in f.Pads():
                if p.GetNumber() in ("A1", "A12", "B1", "B12"):
                    p.SetSize(pcbnew.VECTOR2I(mm(.6), mm(1.08))); p.SetPosition(pcbnew.VECTOR2I(p.GetPosition().x, mm(-3.715)))
        save(f, new, f"KiCad's {n} without the printed outline" + (", outer ground pads 0.07 mm shorter" if new == "USB4105" else ""))
