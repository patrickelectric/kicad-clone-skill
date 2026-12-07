# <Board>

<One sentence: what the board does and where it goes.>

Follow the `kicad-clone-skill` skill for every schematic, layout and JLCPCB task: read its `SKILL.md`
first and the file its workflow table points to. This file holds only what is specific to this board.

## Board

- Project: `<board>/<board>.kicad_pro`, schematic root `<board>/<board>.kicad_sch`.
- Size: <W> × <H> mm, <N> layers, <thickness> mm, <finish>, <mask colour>.
- Stackup: <F.Cu signal + pour, In1.Cu GND, In2.Cu power planes, B.Cu signal + pour>.
- Net classes in use: <Default, Power, ...> (`scripts/jlc_setup.py --class ...`).
- PCBA: <Standard or Economic>, because <the part that decides it>.
- Hand-soldered parts: <headers, jumpers, mounting holes>.

## Sheets

- <Root: overview page, or the circuit itself>.
- <Sub-sheets and what each holds>.

## Decisions

- <Each decision the user made that the skill does not cover, with the date and the reason.>

## Exceptions

- <Each `.kicad_dru` exception, ERC exclusion or accepted check finding, with the reason.>

## Hard rules

These come from the skill and are repeated here because they are the ones most often broken:

- Never edit a `.kicad_pro` while KiCad is open, and never write a file KiCad holds a lock on. Work on a copy.
- Commit only what the working tree holds; never stage content from somewhere else.
- No via in pad, no part over the price cap without asking, no new value or package when one in the BOM fits.
- ERC and DRC clean, netlist compared around every refactor, production files regenerated after every board change.
