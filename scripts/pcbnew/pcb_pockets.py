"""pcb_pockets.py <board.kicad_pcb> [options]: pour pockets that KiCad removes as islands, and a via spot for each.
Needs pcbnew: run it with scripts/pcbnew/kicad-python.sh.  Read only: the board file is never written.

KiCad deletes a pour island that touches nothing of its net without a warning, so a pocket fenced in by tracks
stays bare copper where ground should be.  This refills the board in memory with island removal off, keeps the
pieces of the --net pour that touch no pad, track or via of that net, and grid-searches each one (0.05 mm) for
a through via that clears every other net on every copper layer by --clearance, every SMD pad (no via in a
pad), other vias, and the board outline by --edge.  On a layer split into zones of several nets, the via must
also land inside one zone with its edge --margin inside the border.  Prints each pocket with the free spot
nearest its middle, or none: then move the tracks that fence it in.  Area is not a filter: fill every pocket
where a via fits.  Run it from the project directory, so the .kicad_pro and .kicad_dru rules apply.

Exits 1 when a pocket has a via spot (a via to add); pockets with no spot are listed but do not fail."""
import argparse
import math
import sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('board')
ap.add_argument('--net', default='GND', help='pour net (default GND)')
ap.add_argument('--min', type=float, default=0.1, help='smallest pocket listed, mm2 (default 0.1)')
ap.add_argument('--via', type=float, nargs=2, default=[0.45, 0.2], metavar=('D', 'DRILL'), help='via size, mm (default 0.45 0.2)')
ap.add_argument('--clearance', type=float, default=0.2, help='via to other copper, mm (default 0.2)')
ap.add_argument('--edge', type=float, default=0.5, help='via centre to the board outline, mm (default 0.5)')
ap.add_argument('--margin', type=float, default=0.2, help='via edge inside its plane zone, mm (default 0.2)')
a = ap.parse_args()
import pcbnew  # noqa: E402

T, F = pcbnew.ToMM, pcbnew.FromMM
R = a.via[0] / 2
b = pcbnew.LoadBoard(a.board)
bb = b.GetBoardEdgesBoundingBox()
EDGE = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
tracks = list(b.GetTracks())
pads = list(b.GetPads())
mine = [t for t in tracks if t.GetNetname() == a.net] + [p for p in pads if p.GetNetname() == a.net]
other = [t for t in tracks if t.GetNetname() != a.net] + [p for p in pads if p.GetNetname() != a.net]
vias = [t for t in tracks if t.GetClass() == 'PCB_VIA']
smd = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
for z in b.Zones():
    if z.GetNetname() == a.net:
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
planes = {}
for z in b.Zones():
    if not z.GetIsRuleArea():
        planes.setdefault(z.GetLayer(), []).append(z)
planes = {L: zs for L, zs in planes.items() if len({z.GetNetname() for z in zs}) > 1}


def touches(o, g, layer):
    if not g.IsOnLayer(layer):
        return False
    pts = [g.GetStart(), g.GetEnd()] if g.GetClass() == 'PCB_TRACK' else [g.GetPosition()]
    return any(o.PointInside(p) for p in pts)


def in_plane(pt):
    for zs in planes.values():
        z = [z for z in zs if z.Outline().Contains(pt)]
        if not z:
            return False
        o = z[0].Outline().Outline(0)
        n = o.PointCount()
        if min(T(pcbnew.SEG(o.CPoint(i), o.CPoint((i + 1) % n)).Distance(pt)) for i in range(n)) < R + a.margin:
            return False
    return True


def free(pt):
    for it in other:
        sh = it.GetEffectiveShape() if it.GetClass() == 'PCB_TRACK' else it.GetEffectiveShape(pcbnew.UNDEFINED_LAYER)
        if sh.Collide(pcbnew.SEG(pt, pt), F(R + a.clearance)):
            return False
    for p in smd:
        if p.GetEffectiveShape(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu).Collide(pcbnew.SEG(pt, pt), F(R + 0.115)):
            return False
    if not in_plane(pt):
        return False
    return all(T((v.GetPosition() - pt).EuclideanNorm()) > R + T(v.GetWidth(pcbnew.F_Cu)) / 2 + a.clearance for v in vias)


count = spots_found = 0
for z in b.Zones():
    if z.GetNetname() != a.net or z.GetIsRuleArea():
        continue
    for L in z.GetLayerSet().CuStack():
        fp = z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            o = fp.Outline(i)
            area = o.Area() / 1e12
            if area < a.min or any(touches(o, g, L) for g in mine):
                continue
            box = o.BBox()
            cx, cy = (T(box.GetLeft()) + T(box.GetRight())) / 2, (T(box.GetTop()) + T(box.GetBottom())) / 2
            spots = []
            x = math.ceil(T(box.GetLeft()) / 0.05) * 0.05
            while x <= T(box.GetRight()):
                y = math.ceil(T(box.GetTop()) / 0.05) * 0.05
                while y <= T(box.GetBottom()):
                    pt = pcbnew.VECTOR2I(F(x), F(y))
                    if (EDGE[0] + a.edge < x < EDGE[2] - a.edge and EDGE[1] + a.edge < y < EDGE[3] - a.edge
                            and o.PointInside(pt) and free(pt)):
                        spots.append((round(x, 2), round(y, 2)))
                    y += 0.05
                x += 0.05
            best = min(spots, key=lambda s: (s[0] - cx) ** 2 + (s[1] - cy) ** 2) if spots else None
            count += 1
            spots_found += best is not None
            print('%-6s %6.2f mm2  box (%.2f, %.2f)-(%.2f, %.2f)  via: %s' % (
                b.GetLayerName(L), area, T(box.GetLeft()), T(box.GetTop()), T(box.GetRight()), T(box.GetBottom()),
                best or 'none, move the tracks around it'))
print('summary: %d pockets, %d with a via spot' % (count, spots_found))
sys.exit(1 if spots_found else 0)
