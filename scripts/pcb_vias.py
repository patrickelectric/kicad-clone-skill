#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Via checks on a .kicad_pcb, read directly (no pcbnew).  Read only.  Sizes come from profile.toml.

  size        a via smaller than house.pcb.via (diameter / drill): JLC charges extra below it
  in_pad      a via overlapping an SMD pad by more than 0.01 mm (via in pad needs POFV, a paid option).  The thermal vias of an exposed
              pad, the largest pad of its part and on the via's net, are allowed.
  plane_gap   on a layer split into zones of several nets, a via outside every zone or closer than its radius
              plus house.pcb.via_in_zone_margin to a zone border: it sits in the gap or on its edge.
              It reads the zone outlines, not the fill: with overlapping zones and priorities, a via in the gap
              of the higher-priority zone still lies inside the lower one's outline and is missed.  Check those
              layers on a filled plot (routing.md).
  off_centre  a track that runs over a via of its net without ending at or passing through its centre
  near_bend   a via on a straight run closer to a bend than its radius plus half the track width

Exits 1 when anything is found."""
import argparse
import collections
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, in_poly, load_profile, on_layer, pad_hit, poly_edge_dist, seg_dist  # noqa: E402

CHECKS = ('size', 'in_pad', 'plane_gap', 'off_centre', 'near_bend')


def via_layers(v, copper):
    a, b = v['layers'][0], v['layers'][-1]
    return copper[copper.index(a):copper.index(b) + 1] if a in copper and b in copper else copper


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', help='.kicad_pcb file')
    ap.add_argument('--check', action='append', choices=CHECKS, help='run only this check (repeatable)')
    ap.add_argument('--profile', help='profile.toml to use (default: the one in this repository)')
    a = ap.parse_args()
    run = a.check or CHECKS
    prof = load_profile(a.profile)['house']['pcb']
    b = Board(a.board)
    copper = b.copper_layers()
    found = collections.Counter()

    def report(check, v, text):
        found[check] += 1
        print('%-10s %-24s (%.3f, %.3f)  %s' % (check, v['net'], v['at'][0], v['at'][1], text))

    for v in b.vias:
        r = v['size'] / 2
        if 'size' in run and (v['size'] < prof['via'][0] - 1e-6 or v['drill'] < prof['via'][1] - 1e-6):
            report('size', v, '%.3f/%.3f mm, smaller than %.2f/%.2f' % (v['size'], v['drill'], *prof['via']))
        if 'in_pad' in run:
            for p in b.pads:
                if p['kind'] != 'smd' or not any(on_layer(p['layers'], L) for L in via_layers(v, copper)) or not pad_hit(p, *v['at'], r - 0.01):
                    continue
                area = lambda q: q['size'][0] * q['size'][1]  # noqa: E731
                if p['net'] == v['net'] and len(p['fp']['pads']) >= 5 and area(p) >= max(area(q) for q in p['fp']['pads']) - 1e-9:
                    continue                                   # thermal via of an exposed pad
                report('in_pad', v, 'touches %s.%s (%s)' % (p['ref'], p['num'], p['net'] or 'no net'))
        if 'plane_gap' in run:
            for L in via_layers(v, copper):
                zs = [z for z in b.zones if not z['keepout'] and L in z['layers']]
                if len({z['net'] for z in zs}) < 2:
                    continue
                inside = [z for z in zs if in_poly(v['at'], z['pts'])]
                if not inside:
                    report('plane_gap', v, '%s: in no zone, in the gap between planes' % L)
                else:
                    d = min(poly_edge_dist(v['at'], z['pts']) for z in inside)
                    if d < r + prof['via_in_zone_margin'] - 1e-6:
                        report('plane_gap', v, '%s: %.2f mm from the border of the %s zone, needs %.2f'
                               % (L, d, '/'.join(sorted({z['net'] for z in inside})), r + prof['via_in_zone_margin']))

    tracks = b.tracks
    at = lambda p, c: math.dist(p, c) <= 0.005  # noqa: E731
    if 'off_centre' in run:
        for v in b.vias:
            c, r = v['at'], v['size'] / 2
            for t in tracks:
                if t['net'] != v['net'] or t['layer'] not in via_layers(v, copper):
                    continue
                if seg_dist(c, t['a'], t['b']) > r or at(t['a'], c) or at(t['b'], c) or seg_dist(c, t['a'], t['b']) <= 0.005:
                    continue
                ok = any(math.dist(e, c) <= r and any(u is not t and u['layer'] == t['layer'] and u['net'] == t['net']
                                                      and ((at(u['a'], e) and at(u['b'], c)) or (at(u['b'], e) and at(u['a'], c)))
                                                      for u in tracks) for e in (t['a'], t['b']))
                if not ok:
                    report('off_centre', v, '%s track (%.3f, %.3f)-(%.3f, %.3f) crosses it %.3f mm off its centre'
                           % (t['layer'], *t['a'], *t['b'], seg_dist(c, t['a'], t['b'])))

    if 'near_bend' in run:
        key = lambda p: (round(p[0], 3), round(p[1], 3))  # noqa: E731
        for v in b.vias:
            vc = key(v['at'])
            mine = [t for t in tracks if t['net'] == v['net'] and vc in (key(t['a']), key(t['b']))]
            out = lambda t: ((t['b'] if key(t['a']) == vc else t['a'])[0] - vc[0], (t['b'] if key(t['a']) == vc else t['a'])[1] - vc[1])  # noqa: E731
            runs = {x['layer'] for i, x in enumerate(mine) for y in mine[i + 1:] if x['layer'] == y['layer']
                    and abs(out(x)[0] * out(y)[1] - out(x)[1] * out(y)[0]) < 1e-6 and out(x)[0] * out(y)[0] + out(x)[1] * out(y)[1] < 0}
            for t in [t for t in mine if t['layer'] in runs]:
                far = t['b'] if key(t['a']) == vc else t['a']
                dx, dy = far[0] - vc[0], far[1] - vc[1]
                L = math.hypot(dx, dy)
                need = v['size'] / 2 + t['w'] / 2
                if L < 1e-6 or L >= need - 1e-3:
                    continue
                for u in tracks:
                    if u is t or u['net'] != t['net'] or u['layer'] != t['layer'] or key(far) not in (key(u['a']), key(u['b'])):
                        continue
                    o = u['b'] if key(u['a']) == key(far) else u['a']
                    ex, ey = o[0] - far[0], o[1] - far[1]
                    if abs(dx * ey - dy * ex) > 1e-3 * L * math.hypot(ex, ey):
                        report('near_bend', v, '%s: bend %.2f mm away, needs %.2f' % (t['layer'], L, need))
                        break

    print('summary: ' + ', '.join('%s %d' % (c, found[c]) for c in run))
    sys.exit(1 if sum(found.values()) else 0)


if __name__ == '__main__':
    main()
