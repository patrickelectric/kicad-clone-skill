#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Set up a KiCad project for JLCPCB from profile.toml: design rules, size presets, net classes and the .kicad_dru.

  board.design_settings.rules   [rules]: JLC limits x margin (Board Setup > Constraints)
  track_widths, via_dimensions  [house.presets]
  net_settings.classes          [house.netclasses]: Default and Power, plus each --class (e.g. --class I2C);
                                existing classes of the same name are replaced, others kept; patterns untouched
  <project>.kicad_dru           templates/jlc.kicad_dru, when the project has none (--force replaces it)

KiCad must be closed, not only the board: the project manager writes its own copy of the .kicad_pro back on close.
The script stops when a ~*.lck file is in the project directory.  After KiCad is reopened and the project saved,
run it again with --dry-run: it must report nothing to do."""
import argparse
import glob
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_sexpr import load_profile  # noqa: E402

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates', 'jlc.kicad_dru')


# the fields KiCad 10 writes for a net class, for a project that has none yet
BLANK = {'bus_width': 12, 'clearance': 0.15, 'diff_pair_gap': 0.15, 'diff_pair_via_gap': 0.25, 'diff_pair_width': 0.25,
         'line_style': 0, 'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'name': 'Default', 'pcb_color': 'rgba(0, 0, 0, 0.000)',
         'priority': 2147483647, 'schematic_color': 'rgba(0, 0, 0, 0.000)', 'track_width': 0.2, 'tuning_profile': '',
         'via_diameter': 0.45, 'via_drill': 0.2, 'wire_width': 6}


def netclass(name, c, base):
    out = dict(BLANK)
    out.update(base)
    out.update(name=name, track_width=c['track'], clearance=c['clearance'], via_diameter=c['via'][0], via_drill=c['via'][1],
               pcb_color=c.get('color', 'rgba(0, 0, 0, 0.000)'), priority=c.get('priority', 2147483647))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project', help='.kicad_pro file')
    ap.add_argument('--class', dest='classes', action='append', default=[], help='extra net class from the profile (repeatable)')
    ap.add_argument('--force', action='store_true', help='replace an existing .kicad_dru with the template')
    ap.add_argument('--dry-run', action='store_true', help='report the changes, write nothing; exit 1 if there are any')
    a = ap.parse_args()
    prof = load_profile()
    d = os.path.dirname(os.path.abspath(a.project))
    if not a.dry_run and glob.glob(os.path.join(d, '~*.lck')):
        raise SystemExit('KiCad has this project open (%s): close it first' % ', '.join(os.path.basename(f) for f in glob.glob(os.path.join(d, '~*.lck'))))
    p = json.load(open(a.project))
    old = json.dumps(p, sort_keys=True)
    ds = p.setdefault('board', {}).setdefault('design_settings', {})
    ds.setdefault('rules', {}).update(prof['rules'])
    ds['track_widths'] = [0.0] + prof['house']['presets']['tracks']
    ds['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}] + [{'diameter': v, 'drill': h} for v, h in prof['house']['presets']['vias']]
    ns = p.setdefault('net_settings', {})
    classes = ns.setdefault('classes', [])
    base = next((c for c in classes if c.get('name') == 'Default'), {})
    known = prof['house']['netclasses']
    unknown = [c for c in a.classes if c not in known]
    if unknown:
        raise SystemExit('no net class %s in profile.toml; known: %s' % (', '.join(unknown), ', '.join(known)))
    for name in ['Default', 'Power'] + a.classes:
        new = netclass(name, known[name], next((c for c in classes if c.get('name') == name), base))
        at = [i for i, c in enumerate(classes) if c.get('name') == name]
        if at:
            classes[at[0]] = new
        else:
            classes.append(new)
    changed = json.dumps(p, sort_keys=True) != old
    dru = os.path.splitext(os.path.abspath(a.project))[0] + '.kicad_dru'
    dru_new = a.force or not os.path.exists(dru)
    if dru_new and os.path.exists(dru) and open(dru).read() == open(TEMPLATE).read():
        dru_new = False
    print('kicad_pro: %s' % ('rules, presets and net classes %s' % ', '.join(['Default', 'Power'] + a.classes) if changed else 'nothing to do'))
    print('kicad_dru: %s' % ('copy templates/jlc.kicad_dru' if dru_new else 'kept'))
    if not changed and not dru_new:
        return
    if a.dry_run:
        sys.exit(1)
    if changed:
        with open(a.project, 'w') as f:
            json.dump(p, f, indent=2)
            f.write('\n')
        print('written', a.project)
    if dru_new:
        shutil.copy(TEMPLATE, dru)
        print('written', dru)


if __name__ == '__main__':
    main()
