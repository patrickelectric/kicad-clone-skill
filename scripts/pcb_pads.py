#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Track-to-pad checks on a .kicad_pcb, read directly (no pcbnew).  Read only.

  graze  a pad hanging off the side of a track of its net instead of sitting on its path: the track touches
         the pad, but its centre line passes farther than 0.7 of the pad's half width from the pad centre
         (along an edge, across a corner), and no other track of the net passes through the pad.  The DRC
         counts an edge contact as connected, so only geometry catches it.  Pieces that join the pad's own
         tracks end to end or branch off them (a corner cut leaving the pad) do not count.
  ends   a track that stops in a pad of its net with its line missing the pad centre by more than --off mm
         and its end more than 0.3 mm from the centre: a track dropped onto the side of a long pad.  Nets
         given with --skip (default GND, which the pour feeds) are left out.

Exits 1 when anything is found."""
import argparse
import collections
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, on_layer, pad_hit, seg_dist  # noqa: E402


def line_dist(p, a, b):
    """distance from p to the infinite line through a and b"""
    (px, py), (ax, ay), (bx, by) = p, a, b
    L = math.dist(a, b)
    return math.dist(p, a) if L < 1e-9 else abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', help='.kicad_pcb file')
    ap.add_argument('--check', action='append', choices=('graze', 'ends'), help='run only this check (repeatable)')
    ap.add_argument('--off', type=float, default=0.15, help='ends: largest miss of the centre line, mm (default 0.15)')
    ap.add_argument('--skip', action='append', help='ends: nets to leave out (repeatable, default GND)')
    a = ap.parse_args()
    run = a.check or ('graze', 'ends')
    skip = set(a.skip or ['GND'])
    b = Board(a.board)
    found = collections.Counter()
    by = collections.defaultdict(list)
    for t in b.tracks:
        by[(t['net'], t['layer'])].append(t)

    if 'graze' in run:
        for p in b.pads:
            if not p['net'] or any(v['net'] == p['net'] and pad_hit(p, *v['at']) for v in b.vias):
                continue
            half = min(p['size']) / 2
            for L in [l for l in b.copper_layers() if on_layer(p['layers'], l)]:
                mine = by[(p['net'], L)]
                inside = lambda t: pad_hit(p, *t['a']) or pad_hit(p, *t['b'])  # noqa: E731
                near = lambda t: seg_dist(p['at'], t['a'], t['b']) <= 0.7 * half  # noqa: E731
                if any(near(t) and not inside(t) for t in mine):
                    continue                                   # a track already passes through it
                own = [t for t in mine if inside(t)]

                def touches(t):
                    n = max(2, int(math.dist(t['a'], t['b']) / 0.01))
                    return any(pad_hit(p, t['a'][0] + (t['b'][0] - t['a'][0]) * i / n,
                                       t['a'][1] + (t['b'][1] - t['a'][1]) * i / n, t['w'] / 2) for i in range(n + 1))
                touch = [t for t in mine if t not in own and not near(t) and touches(t)]
                grew = True
                while grew:
                    grew = False
                    for t in touch:
                        if t not in own and any(seg_dist(e, o['a'], o['b']) < 0.001 for o in own for e in (t['a'], t['b'])):
                            own.append(t)
                            grew = True
                for t in touch:
                    if t not in own:
                        found['graze'] += 1
                        print('graze  %-24s %-6s %s.%s  track (%.3f, %.3f)-(%.3f, %.3f) passes %.2f mm from the centre'
                              % (p['net'], L, p['ref'], p['num'], *t['a'], *t['b'], seg_dist(p['at'], t['a'], t['b'])))
                        break

    if 'ends' in run:
        for (n, L), ts in by.items():
            if n in skip:
                continue
            cnt = collections.Counter((round(e[0], 4), round(e[1], 4)) for t in ts for e in (t['a'], t['b']))
            for t in ts:
                for e, o in ((t['a'], t['b']), (t['b'], t['a'])):
                    if cnt[(round(e[0], 4), round(e[1], 4))] > 1:
                        continue
                    if any(u is not t and seg_dist(e, u['a'], u['b']) < 0.001 for u in ts):
                        continue                               # lands on another track: a junction
                    for p in b.pads:
                        if p['net'] != n or not on_layer(p['layers'], L) or not pad_hit(p, *e):
                            continue
                        off = line_dist(p['at'], o, e)
                        if off > a.off and math.dist(e, p['at']) > 0.3:
                            found['ends'] += 1
                            print('ends   %-24s %-6s %s.%s  end (%.3f, %.3f): line passes %.2f mm from the centre, end %.2f mm off'
                                  ' (pad %.2f x %.2f)' % (n, L, p['ref'], p['num'], *e, off, math.dist(e, p['at']), *p['size']))

    print('summary: ' + ', '.join('%s %d' % (c, found[c]) for c in run))
    sys.exit(1 if sum(found.values()) else 0)


if __name__ == '__main__':
    main()
