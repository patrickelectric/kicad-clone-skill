#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Scripted hand routing: every track and via is given explicitly, written straight into the .kicad_pcb (no pcbnew).

Never an autorouter.  One stage script per block of the board (power, sensors, a connector...), each clearing
and laying its own nets, so the whole board can be laid again in minutes after a placement change (refs, pads
and coordinates below are an example):

    import sys; sys.path.insert(0, '<this repository>/scripts')
    import pcb_route
    B = pcb_route.Route(sys.argv[1])
    B.clear(['XIN', 'XOUT'])
    P = B.pad
    B.track('XIN', 'F', [P('U1', '21'), P('Y1', '1'), P('C1', '1')])       # load cap chained through the crystal pad
    B.track('XOUT', 'F', [P('U1', '22'), (115.6, 120.35), (118.3, 120.35)], cut=[0.2])   # smaller cut next to pin 23
    B.via('XOUT', 118.3, 121.2)
    B.save()
    B.check(['XIN', 'XOUT'])

track() makes the path octilinear (octo: a segment off 45 degrees becomes a straight run plus a 45 degree run,
straight first unless diag_first) and cuts every corner of 100 degrees or less at 45 degrees, house.pcb.corner_cut
back along each leg (chamfer), capped at 0.45 of the shorter leg.  Corners on a pad centre, a via, an existing
track end or a point another path shares are left uncut, so nothing disconnects.  cut takes one size or one per
corner.  Lay a concentric outer cut on a short leg by hand (two points, cut=0): the cap makes it too small.
Net names match with or without the leading '/' and any sheet prefix ('/Circuit/XIN' is found as 'XIN').

Command line:
    pcb_route.py --self-test                run the geometry tests
    pcb_route.py clear <board> NET...       delete every track and via of these nets (--dry-run to count)

Close the PCB editor first, and work on a copy: check the lock file right before each write."""
import argparse
import json
import math
import os
import re
import sys
import tempfile
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, fmt, load_profile, replace_spans, run_cli, top_items  # noqa: E402

LAYER = {'F': 'F.Cu', 'B': 'B.Cu', 'In1': 'In1.Cu', 'In2': 'In2.Cu', 'In3': 'In3.Cu', 'In4': 'In4.Cu'}
COPPER = {'clearance', 'shorting_items', 'tracks_crossing', 'hole_clearance', 'via_dangling', 'track_dangling',
          'copper_edge_clearance', 'hole_to_hole', 'annular_width', 'track_width', 'via_diameter', 'drill_out_of_range'}


def octo(pts, diag_first=False):
    """split every segment that is not a multiple of 45 degrees into a straight run and a 45 degree run"""
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        ax, ay = abs(dx), abs(dy)
        if min(ax, ay) > 0.001 and abs(ax - ay) > 0.001:
            d = min(ax, ay)
            sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
            out.append((round(x0 + sx * d, 4), round(y0 + sy * d, 4)) if diag_first else (round(x1 - sx * d, 4), round(y1 - sy * d, 4)))
        out.append((x1, y1))
    return out


def chamfer(pts, c, keep=()):
    """cut every corner of 100 degrees or less with a 45 degree segment c mm back along each leg (at most 0.45 of
    the leg); c is one size, or a list with one size per corner; corners in keep stay"""
    cs = c if isinstance(c, (list, tuple)) else [c] * len(pts)
    cs = list(cs) + [cs[-1] if cs else 0] * len(pts)
    out = [pts[0]]
    for a, b, d, c in zip(pts, pts[1:], pts[2:], cs):
        la, ld = math.dist(a, b), math.dist(b, d)
        dot = (a[0] - b[0]) * (d[0] - b[0]) + (a[1] - b[1]) * (d[1] - b[1])
        sharp = la and ld and dot / (la * ld) > -0.17
        k = min(c, 0.45 * la, 0.45 * ld) if sharp and (round(b[0], 3), round(b[1], 3)) not in keep else 0
        if not k:
            out.append(b)
            continue
        out.append((round(b[0] + (a[0] - b[0]) * k / la, 4), round(b[1] + (a[1] - b[1]) * k / la, 4)))
        out.append((round(b[0] + (d[0] - b[0]) * k / ld, 4), round(b[1] + (d[1] - b[1]) * k / ld, 4)))
    out.append(pts[-1])
    return out


def self_test():
    assert octo([(0, 0), (3, 1)]) == [(0, 0), (2, 0), (3, 1)]
    assert octo([(0, 0), (3, 1)], True) == [(0, 0), (1, 1), (3, 1)]
    assert octo([(0, 0), (2, 2), (2, 5)]) == [(0, 0), (2, 2), (2, 5)]
    assert chamfer([(0, 0), (2, 0), (2, 2)], 0.5) == [(0, 0), (1.5, 0.0), (2.0, 0.5), (2, 2)]
    assert chamfer([(0, 0), (2, 0), (2, 2)], 0.5, {(2, 0)}) == [(0, 0), (2, 0), (2, 2)]
    assert chamfer([(0, 0), (2, 0), (3, 1)], 0.5) == [(0, 0), (2, 0), (3, 1)]     # already 45
    print('ok')


class Route:
    def __init__(self, path):
        self.path = path
        self.text = open(path).read()
        self.board = Board(path)
        prof = load_profile()['house']
        self.cut = prof['pcb']['corner_cut']
        self.width = prof['netclasses']['Default']['track']
        self.via_size = prof['pcb']['via']
        self.codes = {n[2]: n[1] for n in self.board.tree[1:] if isinstance(n, list) and n[0] == 'net' and len(n) > 2}
        names = set(self.codes) | {x['net'] for x in self.board.pads + self.board.tracks + self.board.vias + self.board.zones}
        self.names = {n for n in names if n}
        self.paths, self.vias = [], []

    def net(self, name):
        if name in self.names:
            return name
        hits = [n for n in self.names if n.rsplit('/', 1)[-1] == name.rsplit('/', 1)[-1]]
        if len(hits) != 1:
            raise SystemExit('net %s: %s' % (name, 'not on the board' if not hits else 'ambiguous ' + ', '.join(sorted(hits))))
        return hits[0]

    def net_ref(self, name):
        return '(net %s)' % self.codes[name] if self.codes else '(net "%s")' % name.replace('"', '\\"')

    def pad(self, ref, num):
        p = [p for p in self.board.pads if p['ref'] == ref and p['num'] == str(num)]
        if not p:
            raise SystemExit('no pad %s.%s' % (ref, num))
        return round(p[0]['at'][0], 3), round(p[0]['at'][1], 3)

    def clear(self, nets):
        want = {self.net(n) for n in nets}
        refs = {self.net_ref(n) for n in want}
        spans = []
        for a, b, k in top_items(self.text):
            if k in ('segment', 'arc', 'via'):
                m = re.search(r'\(net (?:\d+|"(?:[^"\\]|\\.)*")\)', self.text[a:b])
                if m and m.group(0) in refs:
                    while a > 0 and self.text[a - 1] in ' \t':
                        a -= 1
                    spans.append((a - 1 if self.text[a - 1] == '\n' else a, b, ''))
        self.text = replace_spans(self.text, spans)
        self.board.tracks = [t for t in self.board.tracks if t['net'] not in want]
        self.board.vias = [v for v in self.board.vias if v['net'] not in want]
        return len(spans)

    def track(self, net, layer, pts, w=None, cut=None, diag_first=False):
        self.paths.append((self.net(net), LAYER.get(layer, layer), octo(pts, diag_first), w or self.width,
                           self.cut if cut is None else cut))

    def via(self, net, x, y, d=None, drill=None, free=False):
        self.vias.append((self.net(net), x, y, d or self.via_size[0], drill or self.via_size[1], free))

    def save(self, path=None):
        keep = {p['at'] for p in self.board.pads} | {e for t in self.board.tracks for e in (t['a'], t['b'])}
        keep |= {v['at'] for v in self.board.vias} | {(x, y) for _, x, y, _, _, _ in self.vias}
        seen = set()
        for _, _, pts, _, _ in self.paths:
            keep |= {pts[0], pts[-1]} | (set(pts) & seen)
            seen |= set(pts)
        keep = {(round(x, 3), round(y, 3)) for x, y in keep}
        out = []
        for net, layer, pts, w, cut in self.paths:
            pts = chamfer(pts, cut, keep) if cut else pts
            for a, b in zip(pts, pts[1:]):
                if math.dist(a, b) > 1e-6:
                    out.append('\t(segment\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(width %s)\n\t\t(layer "%s")\n\t\t%s\n'
                               '\t\t(uuid "%s")\n\t)\n' % (fmt(a[0]), fmt(a[1]), fmt(b[0]), fmt(b[1]), fmt(w), layer,
                                                          self.net_ref(net), uuid.uuid4()))
        for net, x, y, d, drill, free in self.vias:
            out.append('\t(via\n\t\t(at %s %s)\n\t\t(size %s)\n\t\t(drill %s)\n\t\t(layers "F.Cu" "B.Cu")\n%s\t\t%s\n'
                       '\t\t(uuid "%s")\n\t)\n' % (fmt(x), fmt(y), fmt(d), fmt(drill), '\t\t(free yes)\n' if free else '',
                                                  self.net_ref(net), uuid.uuid4()))
        items = top_items(self.text)
        zone = [a for a, b, k in items if k == 'zone']
        at = zone[0] if zone else self.text.rindex(')')
        while at > 0 and self.text[at - 1] in ' \t':
            at -= 1
        self.text = self.text[:at] + ''.join(out) + self.text[at:]
        open(path or self.path, 'w').write(self.text)
        self.paths, self.vias = [], []
        return len(out)

    def check(self, nets=()):
        """DRC (kicad-cli) of the saved board: copper problems, and what is still unconnected on these nets"""
        out = os.path.join(tempfile.mkdtemp(prefix='route-'), 'drc.json')
        run_cli(['pcb', 'drc', '--format', 'json', '--schematic-parity', '-o', out, os.path.basename(self.path)],
                os.path.dirname(os.path.abspath(self.path)))
        d = json.load(open(out))
        bad = [v for v in d['violations'] if v['type'] in COPPER]
        for v in bad:
            print(' ', v['type'], v['description'][:70], '|', ' / '.join(i['description'][:45] for i in v['items']))
        want = {self.net(n).rsplit('/', 1)[-1] for n in nets}
        left = [u for u in d.get('unconnected_items', [])
                if any(m and m.group(1).rsplit('/', 1)[-1] in want for m in (re.search(r'\[([^\]]+)\]', i['description']) for i in u['items']))]
        print('copper problems: %d; unconnected in stage: %d; unconnected total: %d; parity: %d'
              % (len(bad), len(left), len(d.get('unconnected_items', [])), len(d.get('schematic_parity', []))))
        for u in left[:12]:
            print('   unconnected:', ' / '.join(i['description'][:50] for i in u['items']))
        return bad, left


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--self-test', action='store_true', help='run the geometry tests')
    ap.add_argument('--dry-run', action='store_true', help='clear: count, write nothing; exit 1 if anything would go')
    ap.add_argument('args', nargs='*', help='clear <board> NET...')
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if len(a.args) < 3 or a.args[0] != 'clear':
        ap.error('nothing to do: --self-test, or clear <board> NET...')
    r = Route(a.args[1])
    n = r.clear(a.args[2:])
    print('%d tracks and vias of %s' % (n, ', '.join(a.args[2:])))
    if a.dry_run:
        sys.exit(1 if n else 0)
    if n:
        open(r.path, 'w').write(r.text)
        print('written', r.path)


if __name__ == '__main__':
    main()
