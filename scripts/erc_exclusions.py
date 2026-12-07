#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Keep the ERC exclusions of a project on their items after a layout change.

An exclusion is stored in the .kicad_pro under erc.erc_exclusions as a key
    <type>|<x>|<y>|<item uuid>|<item uuid>|<sheet path>|<sheet path>|
with x and y the marker position in 100 nm units.  The key holds a position, so moving a block (or the whole
sheet) leaves the exclusion behind and the violation shows up again.  For each key whose first item is a symbol
pin, this script runs ERC, finds the violation of the same type on that pin and writes its position into the key.
Keys on other items (labels, wires) are checked against the item's position in the sheet.

Sheet paths are not touched here: move_to_subsheet.py updates them.  Close KiCad before writing the .kicad_pro."""
import argparse
import glob
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import run_cli, top_items  # noqa: E402


def pin_owner(sheets, uid):
    """(ref, pin number) of the symbol pin with this uuid, or the first point of the item with this uuid"""
    for s in sheets:
        i = s.find('(uuid "%s")' % uid)
        if i < 0:
            continue
        for a, b, k in top_items(s):
            if a <= i < b:
                t = s[a:b]
                m = re.search(r'\(pin "([^"]+)"\s+\(uuid "%s"\)' % uid, t)
                if m:
                    return ('pin', re.search(r'\(property "Reference" "([^"]+)"', t).group(1), m.group(1))
                p = re.search(r'\((?:at|xy) ([-\d.]+) ([-\d.]+)', t)
                return ('item', k, (float(p.group(1)), float(p.group(2))))
    return None


def erc(root):
    out = os.path.join(tempfile.mkdtemp(prefix='erc-'), 'erc.rpt')
    run_cli(['sch', 'erc', '--severity-all', '-o', out, os.path.basename(root)], os.path.dirname(os.path.abspath(root)))
    hits = {}
    for m in re.finditer(r'^\[(\w+)\]:.*\n\s+;.*\n\s+@\(([-\d.]+) mm, ([-\d.]+) mm\): Symbol (\S+) Pin (\S+)', open(out).read(), re.M):
        hits.setdefault((m.group(1), m.group(4), m.group(5)), set()).add((round(float(m.group(2)) * 10000), round(float(m.group(3)) * 10000)))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('root', help='root .kicad_sch of the project; the .kicad_pro shares its name')
    ap.add_argument('--dry-run', action='store_true', help='report stale keys, write nothing; exit 1 if any')
    a = ap.parse_args()
    d = os.path.dirname(os.path.abspath(a.root))
    pro = os.path.join(d, os.path.splitext(os.path.basename(a.root))[0] + '.kicad_pro')
    text = open(pro).read()
    keys = [e[0] for e in json.loads(text).get('erc', {}).get('erc_exclusions', [])]
    sheets = [open(f).read() for f in glob.glob(os.path.join(d, '*.kicad_sch'))]
    hits = erc(a.root) if keys else {}
    stale = 0
    for key in keys:
        f = key.split('|')
        typ, x, y, uid = f[0], int(f[1]), int(f[2]), f[3]
        o = pin_owner(sheets, uid)
        if o is None:
            print('GONE: %s: item %s is not in any sheet; remove the exclusion' % (typ, uid)); stale += 1
            continue
        if o[0] == 'pin':
            pos = hits.get((typ, o[1], o[2]), set())
            what = '%s pin %s' % (o[1], o[2])
            if not pos:
                print('ok    %s %s: ERC no longer reports it (keep or remove by hand)' % (typ, what))
                continue
            if (x, y) in pos:
                print('ok    %s %s' % (typ, what))
                continue
            if len(pos) > 1:
                print('AMBIGUOUS %s %s: ERC reports it at %s' % (typ, what, sorted(pos))); stale += 1
                continue
            nx, ny = pos.pop()
        else:
            what = '%s %s' % (o[1], uid)
            nx, ny = round(o[2][0] * 10000), round(o[2][1] * 10000)
            if (nx, ny) == (x, y):
                print('ok    %s %s' % (typ, what))
                continue
        new = '|'.join([typ, str(nx), str(ny)] + f[3:])
        print('MOVE  %s %s: %.2f, %.2f -> %.2f, %.2f mm' % (typ, what, x / 1e4, y / 1e4, nx / 1e4, ny / 1e4))
        stale += 1
        assert text.count(json.dumps(key)) == 1
        text = text.replace(json.dumps(key), json.dumps(new))
    if not stale:
        print('no change')
        return
    if a.dry_run:
        sys.exit(1)
    json.loads(text)
    open(pro, 'w').write(text)
    print('written', os.path.relpath(pro))


if __name__ == '__main__':
    main()
