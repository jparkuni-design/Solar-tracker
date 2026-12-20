#!/usr/bin/env python3
"""
Generator for the RCD / earth-leakage circuit-breaker trip module.

Single source of truth for the netlist: the PARTS table below. Running this
script (with KiCad 7's bundled python, which provides `pcbnew`) writes:

  rcd_breaker.kicad_sch   schematic (all pins tied to nets by labels)
  rcd_breaker.kicad_pcb   placed board, UNROUTED (re-run route.py afterwards)
  rcd_breaker.kicad_sym   project symbol library (SCR + leakage detector IC)
  sym-lib-table           points KiCad at the project library

Usage (from the project directory):
    python3 tools/generate.py
    python3 tools/route.py freerouting.jar   # autoroute (Freerouting 2.x)
"""
import os
import re
import uuid

PROJ = "rcd_breaker"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
KSYM = os.environ.get("KICAD7_SYMBOL_DIR", "/usr/share/kicad/symbols")
KFP = os.environ.get("KICAD7_FOOTPRINT_DIR", "/usr/share/kicad/footprints")

# Fixed namespace so regenerating gives stable UUIDs (clean git diffs).
NS = uuid.UUID("5a3c1e2f-8b7d-4c6a-9e01-0123456789ab")


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


SHEET_UUID = uid("sheet")

# --------------------------------------------------------------------------
# Netlist / BOM
#   ref, lib_id, value, footprint, {pin: net}, sch (x, y), pcb (x, y, rot, side)
#   pcb coordinates are relative to the board's top-left corner.
# --------------------------------------------------------------------------
HV = ["AC_L", "AC_N", "VDC", "TEST"]           # mains-potential nets
PWR = ["GND"]                                   # carries the SCR trip pulse

PARTS = [
    # --- connections to the breaker mechanism --------------------------------
    ("J1", "Connector_Generic:Conn_01x02", "AC IN (L from trip coil / N)",
     "Connector_Wire:SolderWire-0.75sqmm_1x02_P7mm_D1.25mm_OD3.5mm",
     {"1": "AC_L", "2": "AC_N"}, (33.02, 50.8), (55.5, 6.0, 270, "F")),
    ("J2", "Connector_Generic:Conn_01x01", "TEST button",
     "Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.3mm",
     {"1": "TEST"}, (33.02, 93.98), (4.0, 3.5, 0, "F")),
    ("ZCT1", "Connector_Generic:Conn_01x02", "ZCT secondary",
     "Connector_Wire:SolderWire-0.25sqmm_1x02_P4.2mm_D0.65mm_OD1.7mm",
     {"1": "ZCT_A", "2": "ZCT_B"}, (33.02, 132.08), (3.0, 31.0, 0, "F")),

    # --- surge protection + bridge rectifier -----------------------------------
    ("RV1", "Device:Varistor", "10D471K",
     "Varistor:RV_Disc_D12mm_W4.2mm_P7.5mm",
     {"1": "AC_L", "2": "AC_N"}, (58.42, 50.8), (38.0, 28.5, 0, "F")),
    ("D1", "Device:D", "1N4007", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
     {"1": "VDC", "2": "AC_L"}, (88.9, 40.64), (37.0, 4.5, 0, "F")),
    ("D2", "Device:D", "1N4007", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
     {"1": "VDC", "2": "AC_N"}, (88.9, 53.34), (37.0, 10.5, 0, "F")),
    ("D3", "Device:D", "1N4007", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
     {"1": "AC_L", "2": "GND"}, (88.9, 66.04), (37.0, 16.5, 0, "F")),
    ("D4", "Device:D", "1N4007", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
     {"1": "AC_N", "2": "GND"}, (88.9, 78.74), (37.0, 22.5, 0, "F")),

    # --- trip SCR (fires the solenoid) -----------------------------------------
    ("Q1", "RCD_Breaker:SCR", "BT169D",
     "Package_TO_SOT_THT:TO-92_Inline_Wide",
     {"1": "GND", "2": "TRIG", "3": "VDC"}, (127.0, 60.96), (26.0, 13.0, 0, "F")),

    # --- detector supply -------------------------------------------------------
    ("RD1", "Device:R", "100k 1W",
     "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal",
     {"1": "VDC", "2": "VS"}, (154.94, 50.8), (13.0, 31.5, 0, "F")),
    ("CS1", "Device:C_Polarized", "10uF 25V",
     "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
     {"1": "VS", "2": "GND"}, (175.26, 60.96), (25.0, 22.0, 0, "F")),

    # --- test circuit ----------------------------------------------------------
    ("RT1", "Device:R", "3k9 1W (set for IΔn)",
     "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal",
     {"1": "TEST", "2": "AC_N"}, (58.42, 99.06), (12.0, 4.0, 0, "F")),

    # --- leakage detector ------------------------------------------------------
    ("C1", "Device:C", "10nF 50V",
     "Capacitor_THT:C_Disc_D7.5mm_W5.0mm_P5.00mm",
     {"1": "ZCT_A", "2": "ZCT_B"}, (58.42, 134.62), (4.0, 23.5, 0, "F")),
    ("U1", "RCD_Breaker:Leakage_Detector", "54123-type (replaces COB1)",
     "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "ZCT_A", "2": "ZCT_B", "3": "GND", "4": None, "5": "NR",
      "6": "SC", "7": "TRIG", "8": "VS"}, (114.3, 134.62), (16.0, 22.0, 0, "B")),
    ("C2", "Device:C", "10nF", "Capacitor_SMD:C_0805_2012Metric",
     {"1": "NR", "2": "GND"}, (88.9, 157.48), (13.5, 16.5, 90, "B")),
    ("C3", "Device:C", "47nF", "Capacitor_SMD:C_0805_2012Metric",
     {"1": "SC", "2": "GND"}, (101.6, 157.48), (17.0, 16.5, 90, "B")),
    ("C4", "Device:C", "4.7nF", "Capacitor_SMD:C_0805_2012Metric",
     {"1": "TRIG", "2": "GND"}, (142.24, 157.48), (21.0, 16.5, 90, "B")),

    # --- mechanical ------------------------------------------------------------
    ("H1", "Mechanical:MountingHole", "Rivet hole",
     "MountingHole:MountingHole_6.4mm_M6", {}, (195.58, 134.62), (8.0, 13.0, 0, "F")),
]

BOARD_W, BOARD_H = 60.0, 36.0
BOARD_ORIGIN = (100.0, 100.0)

NOTES = [
    ((20.32, 22.86), "AC INPUT, SURGE PROTECTION, BRIDGE RECTIFIER AND TRIP SCR", 2.0),
    ((20.32, 116.84), "EARTH-LEAKAGE DETECTOR", 2.0),
    ((20.32, 180.34),
     "L (line) passes through the trip-coil solenoid before J1-1; the SCR shorts the bridge "
     "DC output, energising the coil and tripping the breaker.", 1.27),
    ((20.32, 184.15),
     "U1 pin-out follows the 54123/FM2145 class of RCD ICs (VR, IN, GND, OD, NR, SC, OS, VS). "
     "Confirm against the datasheet of the IC you fit.", 1.27),
    ((20.32, 187.96),
     "RT1 sets the TEST-button current: size it for ~1.5-2.5 x IΔn of the breaker rating "
     "(3k9 suits 30 mA @ 230 V).", 1.27),
    ((20.32, 191.77),
     "WARNING: the whole circuit is at mains potential (non-isolated). HV nets use 1.0 mm "
     "clearance; conformal-coat the finished board.", 1.27),
]


# --------------------------------------------------------------------------
# Symbol library handling
# --------------------------------------------------------------------------
def sexpr_block(text, start):
    depth = 0
    for j in range(start, len(text)):
        c = text[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:j + 1]
    raise ValueError("unbalanced")


def stock_symbol(lib, name):
    text = open(os.path.join(KSYM, lib + ".kicad_sym")).read()
    i = text.index('(symbol "%s"' % name)
    blk = sexpr_block(text, i)
    if "(extends" in blk.split("\n")[0]:
        raise ValueError("%s:%s uses extends; pick a base symbol" % (lib, name))
    return blk


def prop(name, value, at=(0, 0), hide=False, size=1.27):
    h = " hide" if hide else ""
    return ('    (property "%s" "%s" (at %g %g 0)\n      (effects (font (size %g %g))%s)\n    )'
            % (name, value, at[0], at[1], size, size, h))


def pin(ptype, num, name, x, y, ang, length=2.54):
    return ('      (pin %s line (at %g %g %d) (length %g)\n'
            '        (name "%s" (effects (font (size 1.27 1.27))))\n'
            '        (number "%s" (effects (font (size 1.27 1.27))))\n      )'
            % (ptype, x, y, ang, length, name, num))


def custom_symbols():
    scr = "\n".join([
        '  (symbol "SCR" (pin_numbers hide) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)',
        prop("Reference", "Q", (2.54, 2.54)),
        prop("Value", "SCR", (2.54, 0.635)),
        prop("Footprint", "Package_TO_SOT_THT:TO-92_Inline_Wide", hide=True),
        prop("Datasheet", "~", hide=True),
        prop("ki_description", "Sensitive-gate thyristor (SCR), TO-92 pinout 1=K 2=G 3=A", hide=True),
        prop("ki_keywords", "thyristor SCR", hide=True),
        '    (symbol "SCR_0_1"',
        '      (polyline (pts (xy -1.27 1.27) (xy 1.27 1.27) (xy 0 -1.27) (xy -1.27 1.27))'
        ' (stroke (width 0.254) (type default)) (fill (type outline)))',
        '      (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      (polyline (pts (xy 0 1.27) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))',
        '      (polyline (pts (xy 0.254 -1.27) (xy 1.27 -2.54)) (stroke (width 0) (type default)) (fill (type none)))',
        '    )',
        '    (symbol "SCR_1_1"',
        pin("passive", "1", "K", 0, -3.81, 90),
        pin("input", "2", "G", 3.81, -2.54, 180),
        pin("passive", "3", "A", 0, 3.81, 270),
        '    )',
        '  )',
    ])
    ic = "\n".join([
        '  (symbol "Leakage_Detector" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
        prop("Reference", "U", (-7.62, 8.89)),
        prop("Value", "Leakage_Detector", (0, -8.89)),
        prop("Footprint", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", hide=True),
        prop("Datasheet", "~", hide=True),
        prop("ki_description", "Earth-leakage current detector IC, 54123 / FM2145 style pin-out", hide=True),
        prop("ki_keywords", "RCD RCCB ELCB leakage ZCT", hide=True),
        '    (symbol "Leakage_Detector_0_1"',
        '      (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background)))',
        '    )',
        '    (symbol "Leakage_Detector_1_1"',
        pin("input", "1", "VR", -10.16, 5.08, 0),
        pin("input", "2", "IN", -10.16, 2.54, 0),
        pin("passive", "5", "NR", -10.16, -2.54, 0),
        pin("passive", "6", "SC", -10.16, -5.08, 0),
        pin("passive", "8", "VS", 10.16, 5.08, 180),
        pin("output", "7", "OS", 10.16, 2.54, 180),
        pin("output", "4", "OD", 10.16, -2.54, 180),
        pin("passive", "3", "GND", 10.16, -5.08, 180),
        '    )',
        '  )',
    ])
    return {"SCR": scr, "Leakage_Detector": ic}


CUSTOM = custom_symbols()


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    blk = CUSTOM[name] if lib == "RCD_Breaker" else stock_symbol(lib, name)
    blk = blk.replace('(symbol "%s"' % name, '(symbol "%s"' % lib_id, 1)
    return blk


def pin_positions(blk):
    """{pin_number: (x, y, angle)} in symbol coordinates (y up)."""
    out = {}
    for m in re.finditer(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"',
                         blk, re.S):
        out[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
    return out


# --------------------------------------------------------------------------
# Schematic
# --------------------------------------------------------------------------
def write_schematic():
    lib_ids = sorted({p[1] for p in PARTS})
    libs = {lid: lib_symbol(lid) for lid in lib_ids}
    o = []
    o.append('(kicad_sch (version 20230121) (generator eeschema)')
    o.append('  (uuid %s)' % SHEET_UUID)
    o.append('  (paper "A4")')
    o.append('  (title_block\n    (title "RCD / Earth-Leakage Circuit Breaker - Trip Module")\n'
             '    (date "2026-12-20")\n    (rev "A")\n'
             '    (comment 1 "Custom re-design of an RCCB/RCBO electronic trip board")\n'
             '    (comment 2 "ZCT -> leakage detector IC -> SCR -> trip solenoid")\n  )')
    o.append('  (lib_symbols')
    for lid in lib_ids:
        o.append("\n".join("  " + l for l in libs[lid].split("\n")))
    o.append('  )')

    for (x, y), txt, size in NOTES:
        o.append('  (text "%s" (at %g %g 0)\n    (effects (font (size %g %g) %s) (justify left bottom))\n'
                 '    (uuid %s)\n  )' % (txt, x, y, size, size, "bold" if size > 1.5 else "", uid("note", txt)))

    for ref, lib_id, value, fp, pins, (sx, sy), _pcb in PARTS:
        pp = pin_positions(libs[lib_id])
        # wires + labels at every pin
        for num, (px, py, ang) in pp.items():
            ax, ay = sx + px, sy - py
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]
            net = pins.get(num)
            if net is None:
                o.append('  (no_connect (at %g %g) (uuid %s))' % (ax, ay, uid("nc", ref, num)))
                continue
            bx, by = ax + dx * 2.54, ay + dy * 2.54
            o.append('  (wire (pts (xy %g %g) (xy %g %g))\n    (stroke (width 0) (type default))\n'
                     '    (uuid %s)\n  )' % (ax, ay, bx, by, uid("w", ref, num)))
            lang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
            just = "right" if lang in (180, 270) else "left"
            o.append('  (label "%s" (at %g %g %d) (fields_autoplaced)\n'
                     '    (effects (font (size 1.27 1.27)) (justify %s bottom))\n    (uuid %s)\n  )'
                     % (net, bx, by, lang, just, uid("l", ref, num)))

        vertical = all(a in (90, 270) for _, _, a in pp.values()) and pp
        if vertical:
            rpos, vpos, j = (sx + 2.54, sy - 1.27), (sx + 2.54, sy + 1.27), "left"
        elif lib_id == "RCD_Breaker:SCR":
            rpos, vpos, j = (sx - 2.54, sy - 1.27), (sx - 2.54, sy + 1.27), "right"
        elif lib_id.startswith("RCD_Breaker:Leakage"):
            rpos, vpos, j = (sx, sy - 10.16), (sx, sy + 10.16), ""
        elif lib_id.startswith("Connector"):
            rpos, vpos, j = (sx, sy - 3.81), (sx, sy + 5.08), ""
        else:
            rpos, vpos, j = (sx, sy - 3.81), (sx, sy + 3.81), ""
        jj = (" (justify %s)" % j) if j else ""
        o.append('  (symbol (lib_id "%s") (at %g %g 0) (unit 1)\n    (in_bom yes) (on_board yes) (dnp no)\n'
                 '    (uuid %s)' % (lib_id, sx, sy, uid("sym", ref)))
        for name, val, pos, hide in (("Reference", ref, rpos, False), ("Value", value, vpos, False),
                                     ("Footprint", fp, (sx, sy), True), ("Datasheet", "~", (sx, sy), True)):
            o.append('    (property "%s" "%s" (at %g %g 0)\n      (effects (font (size 1.27 1.27))%s%s)\n    )'
                     % (name, val, pos[0], pos[1], jj if not hide else "", " hide" if hide else ""))
        for num in pp:
            o.append('    (pin "%s" (uuid %s))' % (num, uid("pin", ref, num)))
        o.append('    (instances\n      (project "%s"\n        (path "/%s"\n'
                 '          (reference "%s") (unit 1)\n        )\n      )\n    )\n  )'
                 % (PROJ, SHEET_UUID, ref))

    o.append('  (sheet_instances\n    (path "/" (page "1"))\n  )')
    o.append(')')
    open(os.path.join(OUT, PROJ + ".kicad_sch"), "w").write("\n".join(o) + "\n")


def write_symbol_lib():
    body = "\n".join(CUSTOM.values())
    open(os.path.join(OUT, PROJ + ".kicad_sym"), "w").write(
        "(kicad_symbol_lib (version 20220914) (generator rcd_breaker_generate)\n%s\n)\n" % body)
    open(os.path.join(OUT, "sym-lib-table"), "w").write(
        '(sym_lib_table\n  (lib (name "RCD_Breaker")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")'
        '(options "")(descr "RCD breaker project symbols"))\n)\n' % PROJ)


# --------------------------------------------------------------------------
# PCB
# --------------------------------------------------------------------------
def write_pcb():
    import pcbnew
    mm = pcbnew.FromMM
    path = os.path.join(OUT, PROJ + ".kicad_pcb")
    board = pcbnew.NewBoard(path)  # loads rcd_breaker.kicad_pro (net classes)
    board.SetCopperLayerCount(2)
    ox, oy = BOARD_ORIGIN

    nets = {}
    for p in PARTS:
        for n in p[4].values():
            if n and n not in nets:
                ni = pcbnew.NETINFO_ITEM(board, "/" + n)
                board.Add(ni)
                nets[n] = ni

    for ref, lib_id, value, fpid, pins, _sch, (x, y, rot, side) in PARTS:
        lib, name = fpid.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(KFP, lib + ".pretty"), name)
        fp.SetFPIDAsString(fpid)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPath(pcbnew.KIID_PATH("/" + uid("sym", ref)))
        fp.SetProperty("Sheetname", "")
        fp.SetProperty("Sheetfile", PROJ + ".kicad_sch")
        board.Add(fp)
        pos = pcbnew.VECTOR2I(mm(ox + x), mm(oy + y))
        fp.SetPosition(pos)
        if side == "B":
            fp.Flip(pos, False)
        fp.SetOrientationDegrees(rot)
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            n = pins.get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])

    # outline with 1 mm corner radius
    w, h, r = BOARD_W, BOARD_H, 1.0
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(ox + a[0]), mm(oy + a[1])))
        s.SetEnd(pcbnew.VECTOR2I(mm(ox + b[0]), mm(oy + b[1])))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
    def arc(c, start, ang):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetCenter(pcbnew.VECTOR2I(mm(ox + c[0]), mm(oy + c[1])))
        s.SetStart(pcbnew.VECTOR2I(mm(ox + start[0]), mm(oy + start[1])))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T), True)
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
    seg((r, 0), (w - r, 0)); seg((w, r), (w, h - r)); seg((w - r, h), (r, h)); seg((0, h - r), (0, r))
    arc((w - r, r), (w - r, 0), 90); arc((w - r, h - r), (w, h - r), 90)
    arc((r, h - r), (r, h), 90); arc((r, r), (0, r), 90)

    def text(s, x, y, layer, size=1.0, mirror=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s); t.SetPosition(pcbnew.VECTOR2I(mm(ox + x), mm(oy + y)))
        t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * 0.15)); t.SetMirrored(mirror)
        board.Add(t)
    text("RCD TRIP MODULE rev A", 49.0, 34.6, pcbnew.F_SilkS, 0.8)
    text("! MAINS - NON ISOLATED", 49.0, 34.6, pcbnew.B_SilkS, 0.8, True)
    text("L", 52.0, 6.0, pcbnew.F_SilkS); text("N", 52.0, 13.0, pcbnew.F_SilkS)
    text("TEST", 4.0, 6.3, pcbnew.F_SilkS, 0.8)
    text("ZCT", 5.1, 33.4, pcbnew.F_SilkS, 0.8)

    pcbnew.SaveBoard(path, board)


def write_project():
    """Minimal KiCad 7 project with HV / PWR net classes."""
    import json
    proj_path = os.path.join(OUT, PROJ + ".kicad_pro")
    nc = lambda name, clr, w, via=0.8, drill=0.4: {
        "name": name, "clearance": clr, "track_width": w, "via_diameter": via, "via_drill": drill,
        "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_gap": 0.25,
        "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
        "schematic_color": "rgba(0, 0, 0, 0.000)", "bus_width": 12, "wire_width": 6, "priority": 2147483647}
    proj = {
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2},
            "rules": {"min_clearance": 0.2, "min_track_width": 0.25, "min_via_diameter": 0.6,
                      "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.25,
                      "min_copper_edge_clearance": 0.5, "min_hole_to_hole": 0.25,
                      "solder_mask_to_copper_clearance": 0.0},
            "track_widths": [0.0, 0.3, 0.5, 0.8, 1.0],
            "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.8, "drill": 0.4}],
        }},
        "meta": {"filename": PROJ + ".kicad_pro", "version": 1},
        "net_settings": {
            "classes": [dict(nc("Default", 0.2, 0.3), priority=2147483647),
                        dict(nc("HV", 1.0, 0.8, 1.6, 0.8), priority=0),
                        dict(nc("PWR", 0.25, 0.8, 1.2, 0.6), priority=1)],
            "meta": {"version": 3},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [{"netclass": "HV", "pattern": "/" + n} for n in HV]
                                 + [{"netclass": "PWR", "pattern": "/" + n} for n in PWR],
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[SHEET_UUID, "Root"]],
        "text_variables": {},
    }
    with open(proj_path, "w") as f:
        json.dump(proj, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    write_project()
    write_symbol_lib()
    write_schematic()
    write_pcb()
    print("wrote", PROJ, "project to", OUT)
