# Placement

Where the parts go, before a single track. The user approves the placement before routing starts: show them a
render (`scripts/pcb_render.sh`) and the open questions.

## Board

- The outline sits on `Edge.Cuts` with rounded corners. The product sets the board size: under `jlc.pcb.panel_min`
  on a side, JLC adds rails or a panel, and the fee shows on the quote (cost.md). Don't grow the board for it.
- Mounting holes are KiCad `MountingHole` footprints with a pad (parts.md). Keep parts and tracks out of the screw
  head and standoff area round each hole, on both sides.
- **Default:** every SMD part on the top side. One SMD part on the bottom adds a second setup and stencil to
  every order; `scripts/jlc_cost.py` lists the bottom parts and shows that cost. When the room needs the bottom
  side, propose it with what it saves and what it costs; the user decides.

## Connectors on the board edge

- The nearest pad of an edge connector, signal pad or mounting tab, sits `house.pcb.edge_connector_pad_to_edge`
  from the board edge.
- Connectors of the same family next to each other keep `house.pcb.connector_courtyard_gap` between their
  courtyards.
- Line them up: signal pins of one column on the same X, tabs facing the board edge on both sides of the board.
  Connectors stacked along one edge share X, rotation and pin 1 side.
- An array connector sits centred on its edge, with the part that drives it centred above it.
- Small parts that sit in a connector's column move out of it. Do not squeeze a part between two connectors.
- No courtyard overlaps between connectors and other parts.
- If a connector can't fit, ask before moving a large block or taking a part off centre.

## Blocks

- **Default:** place block by block, in the order of the schematic: the MCU and its decoupling, the clock, then
  each interface near its connector, then power.
- Decoupling caps sit next to the pin they decouple, on the same side. Choose the side of a cap from the plane
  map: its via sits past the cap pad, away from the pin, and must land in the zone of its net.
- **Default:** a crystal and its load caps sit next to the MCU pins, with nothing else routed under them.
- **Default:** fine-pitch parts keep room round them for the fan-out: a via ring outside a QFN needs about one
  via pitch plus clearance on every side that has signals.
- **Default:** leave room for the GND pour to reach every GND pad and for the stitching vias between parts.

## Swapping a footprint

- Place the new footprint so its pads land on the old ones: pick the rotation that matches pad numbers, then
  line up the pad centroids. Check the worst pad offset.
- The new pads keep their nets by number, and mounting or shield pads (`MP`, `SH`) take GND.
- KiCad courtyards follow IPC and are larger than the EasyEDA ones: expect the neighbouring passives to move by up
  to 0.6 mm, then reroute what touched them.
- The footprint keeps the part's fields (`LCSC`, `MPN`, `Datasheet`), and they match the schematic.
- A bigger package grows from the old centre and can run into its neighbours or its own via. Move the part so pin
  1 stays on the track that feeds it, then rerun the checks.
- A symbol swapped in the schematic keeps the old symbol's uuid: the footprint on the board is linked to it.
- Compare the netlist before and after: only the nets of that part may change.

## Before routing

- `kicad-cli pcb drc` with no courtyard overlap and no parity problem.
- `scripts/pcb_fab.py` clean: mounting rings, SMD attributes, fields.
- Front and back renders, and the 3D render, to the user for approval.
