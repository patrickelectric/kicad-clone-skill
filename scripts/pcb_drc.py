#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Full DRC of a board with kicad-cli, summarised: copper problems, unconnected items, schematic parity, and
the warnings by type.

  kicad-cli pcb drc --schematic-parity --severity-all --refill-zones --format json

Runs from the board's directory, so the .kicad_pro and .kicad_dru beside it are used.  A board copied
elsewhere for a check takes both along under the same base name, or the fill uses default rules.
Silkscreen items are counted but not listed unless --all.  Writes the JSON report only to a temporary file
(or --json).  Exits 1 when there is a copper problem, an unconnected item or a parity problem."""
import argparse
import collections
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import run_cli  # noqa: E402

COPPER = {'clearance', 'shorting_items', 'tracks_crossing', 'hole_clearance', 'via_dangling', 'track_dangling',
          'copper_edge_clearance', 'hole_to_hole', 'annular_width', 'track_width', 'via_diameter', 'drill_out_of_range',
          'starved_thermal', 'connection_width'}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', help='.kicad_pcb file')
    ap.add_argument('--net', action='append', help='list only unconnected items of these nets (repeatable)')
    ap.add_argument('--all', action='store_true', help='list silkscreen items too')
    ap.add_argument('--json', help='keep the JSON report here')
    a = ap.parse_args()
    out = os.path.abspath(a.json or os.path.join(tempfile.mkdtemp(prefix='drc-'), 'drc.json'))
    d = os.path.dirname(os.path.abspath(a.board))
    run_cli(['pcb', 'drc', '--schematic-parity', '--severity-all', '--refill-zones', '--format', 'json', '-o', out,
             os.path.basename(a.board)], d)
    r = json.load(open(out))
    v = r.get('violations', [])
    unc = r.get('unconnected_items', [])
    par = r.get('schematic_parity', [])
    copper = [x for x in v if x['type'] in COPPER and x.get('severity') != 'ignore']
    print('types: ' + ', '.join('%s %d' % kv for kv in sorted(collections.Counter(x['type'] for x in v).items())))
    for x in v:
        if a.all or not x['type'].startswith('silk'):
            print('%-8s %-26s %s' % (x.get('severity', ''), x['type'], ' / '.join(i['description'][:70] for i in x['items'])))
    for x in unc:
        text = ' / '.join(i['description'][:70] for i in x['items'])
        if not a.net or any(n.lstrip('/') in text for n in a.net):
            print('unconnected  ' + text)
    for x in par:
        print('parity       %s: %s' % (x['description'], ' / '.join(i['description'][:60] for i in x['items'])))
    print('summary: copper %d, unconnected %d, parity %d, warnings %d' % (len(copper), len(unc), len(par), len(v) - len(copper)))
    sys.exit(1 if copper or unc or par else 0)


if __name__ == '__main__':
    main()
