# Production

The files JLC builds from, and the traps between a clean DRC and a board that comes back right.

## Fabrication Toolkit

- Generate the gerbers, drill files, BOM and CPL with the Fabrication Toolkit plugin. Its options sit in `<board>/fabrication-toolkit-options.json`; start from
  [templates/fabrication-toolkit-options.json](templates/fabrication-toolkit-options.json).
- The toolkit writes `production/` beside the board: commit it in its own commit after the
  board commit, never mixed with it. `production/backups/` stays out of git.
- Regenerate after every board change. Compare the gerbers with the last commit without their creation-date
  lines: only the layers the change touched may differ.
- Production files carry net names: the copper gerbers as X2 attributes, and the IPC-D-356 netlist, which keeps
  only the last 14 characters of a name, in upper case. Keep net names short, and check the nets stay distinct
  there.

## Placement file (CPL)

- Check every new or swapped part against the JLC footprint of its LCSC number: get it with
  `easyeda2kicad --footprint` into a scratch directory, find the rotation and origin offset that put the KiCad
  pads on it, and set `FT Rotation Offset` and `FT Position Offset` on the symbol and the footprint. A part whose
  JLC footprint matches at 0° with no offset needs neither. Parts in one package share their offsets.
- Match by pad shape as well as by number. A connector with a symmetric pin row can match by number at 0° while
  its tabs sit on the other side of the pins: the tabs decide.
- The toolkit's `transformations.csv` matches the footprint name with a regex, and a KiCad name can miss the rule
  meant for its package (`^VSON-8_` against `VSON-8-1EP_…`). See which rule applies before adding an offset on
  top.
- `FT Position Offset` is `x,y` in the footprint's frame with y up. After generating, check that the CPL position
  lands on the board where the JLC origin belongs.
- Check every rotation in JLC's online preview after uploading, and pay for "Confirm Parts Placement" on the first
  order of a board. Polarized parts first: diodes, LEDs, electrolytics, ICs, connectors.

## Design rules

- Every project starts from [templates/jlc.kicad_dru](templates/jlc.kicad_dru) and the Board Setup values that
  `scripts/jlc_setup.py` writes: JLC limits plus `margin`.
- A comment in the `.kicad_dru` sits on its own line. kicad-cli silently ignores a file with a comment after a
  rule.
- An exception is a rule with a narrow condition, a reason in a comment above it and, to silence a check,
  `(severity ignore)`. Never loosen a global rule for one part.
- Silk against the board edge is driven by `silk_clearance` with `B.Layer == 'Edge.Cuts'`, not by
  `edge_clearance`.
- No via in pad: it needs POFV, a paid option, and `scripts/pcb_vias.py --check in_pad` catches it. The one
  thermal via of an exposed pad is the exception, at the free via size and where the pad has no paste (routing.md).

## Silkscreen

- Connector names show on the silk beside their connector, centred on it, `house.silk.connector_name_height`
  tall. Where a name does not fit, narrow the font (`house.silk.connector_name_min_width` still passes the rules)
  before hiding it.
- A name that needs markup (a superscript, as in `I^{2}C`) is a board text: a reference can't hold markup, so
  that reference stays hidden.
- Hide a name where the connector explains itself. On a multi-row header, one letter beside a row can mark the
  row that matters.
- Silk on the board edge is fine for edge connectors.
- Keep the library silkscreen as it comes. After moving or swapping a part, place its reference again where it
  touches no pad or other silk.
- A drawing that must not reach the fab (a note, a keep-out sketch) goes on `User.Drawings` with a note saying
  why, never on the silk layers.
- Library silk that has to go (it runs over a pad or off the board) moves to `User.Drawings` on that footprint.
  KiCad then reports `lib_footprint_mismatch` for it, because the footprint no longer matches its library. That
  warning is expected: add a short `Note:` text on `User.Comments` beside the board saying what moved and why, and
  list it as accepted in the board's `AGENTS.md`.

## Ordering

- Read the order options against the board: layer count, thickness, via size option, surface finish, mask colour
  (black and white need the wider mask bridge, `jlc.pcb.mask_bridge_black_white`), and "Remove order number" or a
  marked spot for it.
- Run the cost estimate and the options table first (cost.md). The live quote is the only authoritative price.
