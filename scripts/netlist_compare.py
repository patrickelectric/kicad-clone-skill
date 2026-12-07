#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Prove two versions of a schematic connect the same: components, and the (ref, pin) set of every net.

Each side is a .net file, a .kicad_sch (exported with kicad-cli), or REV:path/to/root.kicad_sch to export the
project at a git revision.  --strip-prefix maps hierarchical names back (/Circuit/X -> /X) when a sheet moved
down a level.  --classes also compares the net class of every net, matched from the netclass_patterns of the
.kicad_pro next to each schematic (KiCad wildcards: * and ?).

Exit status 1 on any difference.  Read only."""
import argparse
import fnmatch
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import git_project, netlist  # noqa: E402


def load(spec):
    path = spec
    if ':' in spec and not os.path.exists(spec):
        _, path = git_project(spec)
    comps, nets = netlist(path)
    pro = os.path.splitext(path)[0] + '.kicad_pro'
    return comps, nets, pro if os.path.exists(pro) else None


def classes(pro, names):
    pats = json.load(open(pro))['net_settings'].get('netclass_patterns') or []
    return {n: tuple(sorted({p['netclass'] for p in pats if fnmatch.fnmatchcase(n, p['pattern'])})) or ('Default',) for n in names}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('a', help='old: .net, .kicad_sch or REV:path')
    ap.add_argument('b', help='new: .net, .kicad_sch or REV:path')
    ap.add_argument('--strip-prefix', action='append', default=[], metavar='P', help='net name prefix that maps to / (repeatable), e.g. /Circuit/')
    ap.add_argument('--connectivity-only', action='store_true', help='compare the node sets only, not the net names')
    ap.add_argument('--classes', action='store_true', help='also compare the net class of each net (needs the .kicad_pro)')
    a = ap.parse_args()
    ca, na, pa = load(a.a)
    cb, nb, pb = load(a.b)

    def strip(n):
        for p in a.strip_prefix:
            if n.startswith(p):
                return '/' + n[len(p):]
        return n
    ma = {strip(k): v for k, v in na.items()}
    mb = {strip(k): v for k, v in nb.items()}
    fail = False
    if ca != cb:
        fail = True
        for r in sorted(set(ca) | set(cb)):
            if ca.get(r) != cb.get(r):
                print('component %s: %s -> %s' % (r, ca.get(r), cb.get(r)))
    print('components %d -> %d %s' % (len(ca), len(cb), 'same' if ca == cb else 'DIFFER'))
    same_sets = sorted(map(sorted, na.values())) == sorted(map(sorted, nb.values()))
    print('nets %d -> %d, %d renamed by prefix, connectivity %s' % (len(na), len(nb), sum(strip(k) != k for k in nb), 'same' if same_sets else 'DIFFERS'))
    fail |= not same_sets
    if not a.connectivity_only:
        for n in sorted(set(ma) | set(mb)):
            if ma.get(n) != mb.get(n):
                fail = True
                print('net %s: %s -> %s' % (n, sorted(ma.get(n, [])), sorted(mb.get(n, []))))
        print('net names and nodes %s' % ('same' if ma == mb else 'DIFFER'))
    if a.classes:
        if not (pa and pb):
            raise SystemExit('--classes needs a .kicad_pro next to both schematics')
        ka = {strip(k): v for k, v in classes(pa, na).items()}
        kb = {strip(k): v for k, v in classes(pb, nb).items()}
        diff = sorted(n for n in set(ka) | set(kb) if ka.get(n) != kb.get(n))
        for n in diff:
            print('class of %s: %s -> %s' % (n, ka.get(n), kb.get(n)))
        print('net classes %s (%d nets, %d classes used)' % ('same' if not diff else 'DIFFER', len(kb), len(set(kb.values()))))
        fail |= bool(diff)
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
