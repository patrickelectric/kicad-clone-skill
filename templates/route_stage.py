#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Example routing stage: lays one block of a board.  Copy it next to the board as route_<block>.py.

    route_stage.py <board>.kicad_pcb

Clears and lays only the nets of this block, then checks them.  Every line is one track, with a comment saying
why the path runs there.  The refs, pads, nets and coordinates below are an example (a crystal next to an MCU),
not a real board.  Set KICAD_CLONE_SKILL to the skill's directory."""
import os
import sys

SKILL = os.environ.get('KICAD_CLONE_SKILL')
if not SKILL:
    sys.exit("Set KICAD_CLONE_SKILL to the skill's directory")
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import pcb_route  # noqa: E402

NETS = ['XIN', 'XOUT']

B = pcb_route.Route(sys.argv[1])
P = B.pad
B.clear(NETS)

# Example: load caps chained through the crystal pads, so each cap sits on the crystal pin.
B.track('XIN', 'F', [P('U1', '21'), P('Y1', '1'), P('C1', '1')])
# Example: a smaller corner cut next to the neighbouring MCU pin keeps its clearance.
B.track('XOUT', 'F', [P('U1', '22'), P('Y1', '3'), P('C2', '1')], cut=[0.2])

B.save()
bad, left = B.check(NETS)
sys.exit(1 if bad or left else 0)
