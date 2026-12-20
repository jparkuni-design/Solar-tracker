#!/usr/bin/env python3
"""Autoroute rcd_breaker.kicad_pcb with Freerouting (Specctra DSN/SES round trip).

    python3 tools/route.py /path/to/freerouting.jar      # route + import
    python3 tools/route.py --ses board.ses               # import an existing session

Needs KiCad 7's python (pcbnew) and, for routing, Java 21+ with Freerouting 2.x.
Existing tracks/vias are replaced; the routed board overwrites rcd_breaker.kicad_pcb.
(KiCad 7's pcbnew.ImportSpecctraSES only works inside the GUI, so the session
file is parsed here.)
"""
import os
import re
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(HERE, "rcd_breaker.kicad_pcb")


def tokens(text):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', text)


def parse(tok, i=0):
    out = []
    while i < len(tok):
        t = tok[i]
        if t == "(":
            sub, i = parse(tok, i + 1)
            out.append(sub)
        elif t == ")":
            return out, i + 1
        else:
            out.append(t.strip('"'))
            i += 1
    return out, i


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def import_ses(board, ses_path):
    tree, _ = parse(tokens(open(ses_path).read()))
    session = tree[0]
    routes = find(session, "routes")[0]
    res = find(routes, "resolution")[0]
    scale = {"um": 1e-3, "mm": 1.0, "mil": 0.0254, "inch": 25.4}[res[1]] / float(res[2])
    mm = lambda v: pcbnew.FromMM(float(v) * scale)
    pt = lambda x, y: pcbnew.VECTOR2I(mm(x), -mm(y))
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}

    for t in list(board.GetTracks()):
        board.Remove(t)

    n_tr = n_via = 0
    for net in find(find(routes, "network_out")[0], "net"):
        ni = board.FindNet(net[1])
        for wire in find(net, "wire"):
            path = find(wire, "path")[0]
            layer, width, coords = path[1], path[2], path[3:]
            pts = [pt(coords[k], coords[k + 1]) for k in range(0, len(coords), 2)]
            for a, b in zip(pts, pts[1:]):
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(a); tr.SetEnd(b)
                tr.SetWidth(mm(width)); tr.SetLayer(layers[layer]); tr.SetNet(ni)
                board.Add(tr); n_tr += 1
        for via in find(net, "via"):
            m = re.search(r"_(\d+):(\d+)_um", via[1])
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pt(via[2], via[3]))
            v.SetWidth(pcbnew.FromMM(int(m.group(1)) / 1000))
            v.SetDrill(pcbnew.FromMM(int(m.group(2)) / 1000))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(ni)
            board.Add(v); n_via += 1
    return n_tr, n_via


def main():
    if sys.argv[1] == "--ses":
        ses = sys.argv[2]
    else:
        tmp = tempfile.mkdtemp()
        dsn, ses = os.path.join(tmp, "board.dsn"), os.path.join(tmp, "board.ses")
        assert pcbnew.ExportSpecctraDSN(pcbnew.LoadBoard(PCB), dsn), "DSN export failed"
        subprocess.run(["java", "-jar", sys.argv[1], "-de", dsn, "-do", ses, "-mp", "30",
                        "--gui.enabled=false"], check=True)
    board = pcbnew.LoadBoard(PCB)
    n_tr, n_via = import_ses(board, ses)
    pcbnew.SaveBoard(PCB, board)
    print("imported %d track segments, %d vias -> %s" % (n_tr, n_via, PCB))


if __name__ == "__main__":
    main()
