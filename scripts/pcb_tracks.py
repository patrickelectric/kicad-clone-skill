#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Track geometry checks on a .kicad_pcb, read directly (no pcbnew).  Read only.

  off45    a segment that does not run at 0, 45 or 90 degrees
  corners  two track ends meeting at 100 degrees or less (a 90 degree or acute corner), pads and vias included.
           A corner at the centre of a pad of its net (0.1 mm) is a chain turning inside the copper: allowed.
           A point a straight run goes through is a junction, left to tees and acute.  A Y, two branches
           leaving 45 degrees off the run that bisects them, is fine.  A corner on a via is fine only when the
           via is the source feeding both arms from another layer; a via in the middle of a path is not.
  tees     a track end landing square on the middle of another track of its net (a T is a 90 degree corner too:
           cut both inside corners into a Y).  Ends inside a pad or on a via are skipped, and so is a filler
           piece no longer than its width.
  acute    three or more arms of a net meeting with two neighbours under 90 degrees apart and no track closing
           the wedge within 1 mm: a notch the pour can't fill.  Points inside a pad or on a via are skipped.
  jogs     a piece shorter than --jog mm with a bend at both ends.  On a two-pad part it is usually a drop via
           that could sit in line with the pad.

Each finding is one line; the summary counts them per check.  Exits 1 when anything is found.
Compare the counts with the last commit: a change must not add any."""
import argparse
import collections
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import Board, on_layer, pad_hit, seg_dist  # noqa: E402

CHECKS = ('off45', 'corners', 'tees', 'acute', 'jogs')


def key(p):
    return round(p[0], 3), round(p[1], 3)


def unit(p, q):
    d = math.dist(p, q)
    return ((q[0] - p[0]) / d, (q[1] - p[1]) / d) if d > 1e-9 else None


def angle(u, v):
    return math.degrees(math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1]))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', help='.kicad_pcb file')
    ap.add_argument('--check', action='append', choices=CHECKS, help='run only this check (repeatable)')
    ap.add_argument('--jog', type=float, default=0.4, help='longest piece counted as a jog, mm (default 0.4)')
    ap.add_argument('--net', action='append', help='only these nets (repeatable)')
    a = ap.parse_args()
    run = a.check or CHECKS
    b = Board(a.board)
    tracks = [t for t in b.tracks if not a.net or t['net'] in a.net]
    found = collections.Counter()

    def report(check, net, layer, p, text):
        found[check] += 1
        print('%-8s %-24s %-6s (%.3f, %.3f)  %s' % (check, net, layer, p[0], p[1], text))

    def in_pad(net, layer, p, own=False):
        return any(on_layer(pd['layers'], layer) and pad_hit(pd, *p) and (not own or pd['net'] == net) for pd in b.pads)

    def on_via(p):
        return any(math.dist(p, v['at']) <= v['size'] / 2 for v in b.vias)

    def pad_name(layer, p):
        return ' '.join('%s.%s' % (pd['ref'], pd['num']) for pd in b.pads if on_layer(pd['layers'], layer) and pad_hit(pd, *p))

    by = collections.defaultdict(list)
    for t in tracks:
        if math.dist(t['a'], t['b']) > 1e-6:
            by[(t['layer'], t['net'])].append(t)

    if 'off45' in run:
        for t in tracks:
            dx, dy = t['b'][0] - t['a'][0], t['b'][1] - t['a'][1]
            if math.hypot(dx, dy) < 1e-3:
                continue
            ang = math.degrees(math.atan2(dy, dx)) % 45
            if min(ang, 45 - ang) > 0.05:
                report('off45', t['net'], t['layer'], t['a'], 'to (%.3f, %.3f), %.2f deg off the 45 degree grid'
                       % (t['b'][0], t['b'][1], min(ang, 45 - ang)))

    # every point where arms of one net meet on one layer: track ends, and ends lying on another track
    arms = collections.defaultdict(list)          # (layer, net, point) -> [(unit, track, far end, through)]
    for (L, n), ts in by.items():
        ends = {key(e) for t in ts for e in (t['a'], t['b'])}
        for t in ts:
            s, e = key(t['a']), key(t['b'])
            for p in ends:
                if p in (s, e):
                    q = e if p == s else s
                    arms[(L, n, p)].append((unit(p, q), t, q, False))
                elif seg_dist(p, t['a'], t['b']) < 0.001:
                    arms[(L, n, p)] += [(unit(p, s), t, s, True), (unit(p, e), t, e, True)]

    for (L, n, p), arm in arms.items():
        ends = [x for x in arm if not x[3]]
        straight = any(angle(x[0], y[0]) > 179.9 for i, x in enumerate(arm) for y in arm[i + 1:])
        if 'corners' in run and len(ends) >= 2 and not straight and not any(x[3] for x in arm):
            if not any(pd['net'] == n and on_layer(pd['layers'], L) and math.dist(pd['at'], p) <= 0.1 for pd in b.pads):
                for i, x in enumerate(ends):
                    for y in ends[i + 1:]:
                        d = angle(x[0], y[0])
                        bis = unit((0, 0), (x[0][0] + y[0][0], x[0][1] + y[0][1]))
                        is_y = bis and any(angle(z[0], bis) > 179.9 for z in ends if z is not x and z is not y)
                        if d <= 100 and not is_y:
                            where = pad_name(L, p) or ('via' if on_via(p) else '')
                            hint = ' (fine only if the via feeds both arms from another layer)' if where == 'via' else ''
                            report('corners', n, L, p, '%.0f deg between %d arms%s%s' % (d, len(ends), ' on ' + where if where else '', hint))
        if 'tees' in run and any(x[3] for x in arm) and not in_pad(n, L, p) and not on_via(p):
            host = [x for x in arm if x[3]][0]
            for br in ends:
                if math.dist(p, br[2]) <= br[1]['w'] + 1e-6:
                    continue
                d = angle(br[0], host[0])
                if 60 < d < 120:
                    report('tees', n, L, p, 'branch meets the run at %.0f deg' % d)
        if 'acute' in run and len(arm) >= 3 and not in_pad(n, L, p) and not on_via(p):
            srt = sorted(arm, key=lambda x: math.atan2(x[0][1], x[0][0]))
            for i, x in enumerate(srt):
                y = srt[(i + 1) % len(srt)]
                d = (math.degrees(math.atan2(y[0][1], y[0][0]) - math.atan2(x[0][1], x[0][0]))) % 360
                if d < 1 or d > 89:
                    continue

                def along(u):
                    return [k for c in by[(L, n)] for k in (key(c['a']), key(c['b'])) if k != p and math.dist(p, k) <= 1.0
                            and abs((k[0] - p[0]) * u[1] - (k[1] - p[1]) * u[0]) < 0.002
                            and (k[0] - p[0]) * u[0] + (k[1] - p[1]) * u[1] > 0]
                closed = any(seg_dist(k1, c['a'], c['b']) < 0.001 and seg_dist(k2, c['a'], c['b']) < 0.001
                             and seg_dist(p, c['a'], c['b']) >= 0.001
                             for c in by[(L, n)] for k1 in along(x[0]) for k2 in along(y[0]))
                if not closed:
                    report('acute', n, L, p, '%.0f deg wedge with nothing closing it' % d)

    if 'jogs' in run:
        for (L, n), ts in by.items():
            deg = collections.Counter(key(e) for t in ts for e in (t['a'], t['b']))
            for t in ts:
                length = math.dist(t['a'], t['b'])
                if length >= a.jog:
                    continue
                bends = 0
                for e in (key(t['a']), key(t['b'])):
                    other = [o for o in ts if o is not t and e in (key(o['a']), key(o['b']))]
                    if deg[e] == 2 and other:
                        o = other[0]
                        far = key(o['b']) if key(o['a']) == e else key(o['a'])
                        near = key(t['b']) if key(t['a']) == e else key(t['a'])
                        if angle(unit(e, far), unit(e, near)) < 179.9:
                            bends += 1
                if bends == 2:
                    two = sorted({'%s.%s' % (pd['ref'], pd['num']) for pd in b.pads if len(pd['fp']['pads']) == 2 and pd['net'] == n
                                  and on_layer(pd['layers'], L) and (pad_hit(pd, *t['a']) or pad_hit(pd, *t['b']))})
                    report('jogs', n, L, t['a'], '%.2f mm piece to (%.3f, %.3f)%s' % (
                        length, t['b'][0], t['b'][1], ' at %s: can its via sit in line?' % ' '.join(two) if two else ''))

    print('summary: ' + ', '.join('%s %d' % (c, found[c]) for c in run))
    sys.exit(1 if sum(found.values()) else 0)


if __name__ == '__main__':
    main()
