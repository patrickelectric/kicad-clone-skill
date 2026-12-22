# Schematic

How a sheet is drawn, how the front page works, and how a sheet is tidied without changing a single connection.
Grid values are KiCad's 1.27 mm schematic grid and its multiples; the house values are in `[house.schematic]`.

## Wires and labels

- Inside a block, parts connect with wires: pin to pin, pin to cap, cap to GND symbol. A net label stands on the
  pin that leaves the block, never in place of a wire between two parts of the same block.
- Blocks connect to each other through labels. A wire that crosses a frame edge belongs to two blocks: cut it and
  label both ends.
- Pick the decision about the overview page and the sub-sheet before the first part goes down (workflow.md).

## Capacitors sit on the pin they decouple

- Every decoupling cap is wired to its IC pin. Never give a cap its own power label floating somewhere else in the block.
- The net label stays on the IC pin, and the wire continues from the pin to the cap.
- Draw caps vertical, supply on top (pin 1), GND at the bottom. No horizontal caps.
- GND is a `power:GND` symbol 1.27 mm under the cap, on a short wire. Do not use a `GND` net label for cap returns.

## GND on passives

Every capacitor and resistor pin that goes to ground uses the `power:GND` symbol, 1.27 mm from the pin on a short wire, arrow pointing away from the part. Never a `GND` net label.
Pull-downs (USB CC resistors, feedback dividers) follow the same rule as decoupling caps.
`GND` labels are only for IC and connector pins in dense rows, where a symbol would not fit.

## Wiring by side of the IC

The wire leaves the pin straight out, then turns 90° once toward the cap. The cap hangs off the end of the run.

**Left and right pins**: horizontal run at the pin's height, then a 1.27 mm drop into the cap below it.
On one side the runs nest: the pin higher up gets the cap farther out, so no run ever passes over a cap.

```
pin A  ───────────────┐          pin D  ─────────────────┐
pin B  ──────────┐    │          pin E  ──────────┐      │
pin C  ─────┐    │    │                           ┃      ┃
            ┃    ┃    ┃                          GND    GND
           GND  GND  GND
```

Caps decoupling neighbouring pins share a row: same Y for the whole group.

**Top pins**: run up from the pin, then sideways out past the corner of the IC. Each pin turns at its own height, 2.54 mm apart. The pin closest to the corner takes the lowest run and the nearest cap. All caps hang down in one row at the same Y, 12.7 mm apart.

**Bottom pins**: cap straight under the pin, no bend. All bottom caps in one row at the same Y.

## Filters and series parts

An R+C filter is one vertical column on the run: supply label on top, R, junction on the run, C, GND.

## Fields

- Reference and value stacked beside the cap body, 1.27 mm above and below its center, about 2.54 mm off to the side.
- Put them on the side away from the runs and the next cap. Never on the body, a wire or another label.

## The rest of the block

- Mark every unused IC pin with a no-connect flag.
- Group the block's PWR_FLAGs in one corner of the block, each with its net label.
  Every net that feeds a power input pin needs one, including nets that gain a `power_in` pin later.
- Connectors use the KiCad symbols with a mounting pin (`Connector_Generic_MountingPin:Conn_01xNN_MountingPin`, `Connector:Micro_SD_Card`). The `MP` or `SH` pin goes to GND. Do not add numbered pins for the tabs.
- A connector, switch or LED takes the name of what it does (USB, CAN, SERIAL, BOOT), not `Jn`, `SWn` or `Dn`.
  A rename also renames the `unconnected-(REF-…)` nets on the board and the references in the `.kicad_dru`, or parity and the rules break.
- The `Footprint` field of every symbol matches the footprint on the board, or the parity check fails.
- Labels, fields and pins stay inside their block rectangle. A label that crosses the edge means the part moves up, together with its wires and labels.
- If the block gets crowded, move the neighbouring blocks away instead of cramming.
- The block is a dashed rectangle with a bold title in its top-left corner. The scripts find blocks by that shape.
- Block rectangles never overlap or touch: keep at least 2.54 mm between any two blocks. A new block goes in free space; if there is none, move whole blocks (rectangle, title and contents together) to make room.
- No block goes into the title block corner: the bottom-right `house.schematic.title_block` inside the sheet border stays free,
  also when a block is added later. `scripts/sch_blocks.py` reports a frame in that corner.

## Overview page

- KiCad opens the root sheet first, so a front page (an overview or block diagram) is the root sheet and the circuit sits in a sub-sheet.
  See the next section for what that renames.
- The overview is graphics only: rectangles, polylines, circles, arcs and text. No symbols, wires, labels or pins, so the netlist stays the same.
- Every name on it comes from the design: parts, references, values and nets from the exported netlist
  (`kicad-cli sch export netlist --format kicadxml`), part positions from the board.
  Never take a bus, a part or a feature from a datasheet or a brief: check which bus each part really sits on (I2C or SPI),
  and leave out what the design does not have.
- It holds a block diagram, a power tree, notes, a board view, a legend and the filled title block:
  - block diagram: the MCU as one filled block, its interfaces as cells around it, external parts as boxes outside,
    joined by thin double-headed arrows with small bus labels;
  - I2C addresses: every I2C device shows its 7-bit bus address in hex (`0x68`), next to the device or on its bus.
    Take it from the datasheet and from how the device's address pins are wired in the schematic (tied to GND,
    to the supply, or set by a strap), never from the datasheet default alone. Two devices on one bus never share
    an address;
  - power tree: one colour per supply net, thick arrows from source to loads, regulators, ESD parts and switches as boxes;
  - notes: short boxes for behaviour the schematic does not show, such as a boot default or a missing fallback;
  - board view: top and bottom, a box per main part at its courtyard position, the bottom mirrored as seen from below.
- One font, a few sizes and one palette: dark outlines and text, one fill for the MCU, one colour per power net, one colour for notes.
- Section frames are solid thin lines. KiCad's SVG plotter carries a dash style over to the shapes plotted after a dashed one,
  so solid lines and arrows come out dashed in the exported files.
- Export without the theme background (`--no-background-color`), or the PNG comes out tinted.
- Draw it with a script kept out of the project files, so it can be redrawn from the netlist and the board when the design changes.
- Draw the parts, not plain boxes. A connector or card takes its outline from its KiCad library symbol (a microSD with its notch and step).
  A chip glyph or a pin row takes its pads from the footprint on the board: each pad becomes a lead on its own side,
  the exposed pad is left out and a dot marks pin 1. Contacts and pads use one gold everywhere: fill `212 175 55`, edge `150 115 25`.
  A USB-C is a rounded pill with a row of gold contacts and its name above; a button is a square housing with a round cap and four legs;
  a crystal is its real body with the pads and the frequency beside it; an LED is its body with the lens and its pads.
  Draw only what the design has.
- Every connector gets its own colour, picked by measured distance: a CIE76 ΔE of about 25 or more between any two connectors,
  and clear of the power net, MCU and note colours. Look at a contact sheet of the swatches before using them.
  A connector keeps its colour in every view, and the legend gets a group with one swatch per connector.
- Blocks are rounded boxes (arc points on a polyline) with a coloured title band and a 0.6 mm L-shaped shadow at the lower right.
  Pictograms have thin navy outlines (0.2 mm) over light fills. Keep the palette values in one place in the script.
- The plotters, not the file order, decide what lies on top:
  - shapes of one type go through an unstable sort before plotting, so overlapping fills stack in no fixed order (SVG, PDF and screen);
  - every fill is plotted before every outline, and a fill with a stroke gets an outline of its own round it.
- So no two fills overlap:
  - a shape inside another is a hole in it, joined to the outline by a vertical bridge. Merge the holes from the top down, so no bridge crosses one;
  - a box outline is a ring fill, not a stroke; a shadow is an L beside the box; an arrowhead is a fan of strokes;
  - give each fill stroke width -1: KiCad then plots no outline, and the bridges leave no line. A transparent stroke works in the SVG only.
  - The script reports any two fills of different colours that partly overlap.
- After a redraw:
  - `scripts/netlist_compare.py <rev>:<root> <root>` finds the same components and nodes, and ERC the same counts per violation type;
  - `scripts/sch_text_overlap.py` and `check_schematic_legibility` find no new overlap, and the overview holds no symbol, wire or label;
  - render with `scripts/sch_render.sh`, crop every pictogram and look at it;
  - export the PDF too (`kicad-cli sch export pdf --no-background-color`, then `pdftoppm`) and compare it: the plotters differ.

## Moving the circuit into a sub-sheet

Moving the circuit down one level renames every local net: `/X` becomes `/<Sheet>/X`.
Power symbols, global labels, `Net-(…)` and `unconnected-(…)` nets keep their names.
When the renames are not wanted, leave the circuit in the root and say what a front page would cost.

Everything that holds a net name or a sheet path follows; `scripts/move_to_subsheet.py --name <Sheet>` does the first four:

- The sub-sheet: symbol instance paths go from `/<root uuid>` to `/<root uuid>/<sheet uuid>`.
  References and symbol uuids stay, so the footprints stay linked to their symbols.
- The new root keeps the old root uuid and holds the front page and one sheet symbol. It is page 1, the sub-sheet page 2.
- The board: net names, footprint paths (`/<sheet uuid>/<symbol uuid>`), `sheetname` and `sheetfile`. No footprint, track or zone moves.
- The `.kicad_pro`: net class patterns of local nets, and the sheet paths in the ERC exclusion keys.
- By hand: `.kicad_dru` conditions and anything else that quotes a local net name.
- Production: the copper gerbers (X2 net attributes) and the IPC-D-356 netlist carry net names. Back up, regenerate,
  and check that only net names changed by comparing with the prefix mapped back.
  IPC-D-356 keeps the last 14 characters of a long name, in upper case: check the nets stay distinct.

Prove the move before committing:

- `scripts/netlist_compare.py --strip-prefix /<Sheet>/ --classes <old rev>:<root> <root>`: same components, nodes and net classes.
- ERC with the same counts and the exclusions still excluded. DRC with `--schematic-parity`: 0 parity issues, 0 unconnected.
- The board diff holds only net names, footprint paths and sheet fields: tracks, vias, footprints and zones are untouched.
- Run `move_to_subsheet.py --dry-run` again: it must report nothing to do.

## Compacting a sheet

- Blocks sit in rows, grouped by function: one gap between all neighbouring frames, the same gap from the outer frames
  to the drawing border (`house.schematic.block_gap`), and the title block corner kept free (`house.schematic.title_block`,
  or `--title-block` for a custom drawing sheet). The paper is a `User` size that fits the drawing.
- A block moves as a whole by one translation: frame, title, symbols, wires, junctions, labels, no-connects and text.
  Never edit a wire end to make room.
- The contents move by a multiple of 1.27 mm, so pins stay on the grid. Round the move so the contents never come closer
  to the title or to the top or left edge of their frame: a field 0.4 mm under the title ends up on it otherwise.
- Frames may grow to fill their row (they are graphics). Centre the contents in the room the frame gains.
- Blocks connect through labels. A wire that crosses a frame edge belongs to two blocks: cut it and label both ends
  before compacting, and compare the netlist.
- ERC exclusion keys hold the marker position: run `scripts/erc_exclusions.py` after the move, or the excluded violation comes back.
- A hidden field left far from its symbol lies outside the frame and travels with the wrong block. `sch_blocks.py` warns about it:
  move it to its symbol.
- Parse KiCad files by bracket matching, never with a regex on indentation: a block closed with spaces
  (`lib_symbols` after some tools) swallows the next item, and a frame goes missing.
- Workflow: `sch_compact.py --print-layout` writes the layout as it is. Edit the rows, run with `--dry-run`, then for real,
  then `sch_blocks.py --gap <house.schematic.block_gap>`, `erc_exclusions.py` and the checks below.

## Checks

Run these after every schematic change. A layout change must not change the netlist.

- `scripts/sch_text_overlap.py <root>` finds no text touching text. It measures the text as plotted, so it also
  catches text that only touches. With the KiCad MCP server, `check_schematic_legibility` must return 0 problems
  too.
- `scripts/sch_blocks.py` on every sheet with blocks: every item in one frame, no two frames closer than
  `house.schematic.block_min_gap`, and no frame in the title block corner. A sheet without blocks is checked item
  by item. A hidden field far from its symbol shows up here: move it to its symbol.
- `scripts/netlist_compare.py <rev before>:<root> <root>`: the same components and the same `(ref, pin)` set on
  every net.
- `kicad-cli sch erc` from the project directory, with no new violation type.
  - JLC symbols mark their pins `unspecified`, so a KiCad symbol with an input pin on the same net reports
    `pin_not_driven`. Exclude it in eeschema with a comment.
  - Without eeschema, add `["<key>", "<comment>"]` to `erc.erc_exclusions` in the `.kicad_pro`, with KiCad
    closed. The key is
    `pin_not_driven|<x>|<y>|<pin uuid>|00000000-0000-0000-0000-000000000000|<sheet path>|<sheet path>|`, x and y
    in 100 nm units. `kicad-cli sch erc --severity-exclusions` lists it as excluded when the key matches.
  - `scripts/erc_exclusions.py --dry-run` must report every key on its pin.
- Render every sheet with `scripts/sch_render.sh` and look at each PNG for overlaps and balance. Open the pages
  in eeschema as well, and close it before the next write: the SVG plotter does not draw everything the way the
  screen does.
