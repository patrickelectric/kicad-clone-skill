# Routing

Stackup, planes, how every track is laid, how the pour stays whole, and how to route a board in scripts so it
can be laid again in minutes. Sizes are in `[house.pcb]` and `[house.netclasses]`.

## Stackup and zones

- Outer layers carry a GND pour over the whole board.
- Power goes on an inner plane layer, split into zones by net. A signal inner layer gets a GND fill around its tracks, so the inner layers stay balanced.
- A via that feeds a plane must land inside the zone of its own net. A drop in another net's zone connects to nothing.
- Never put a via in the gap between two plane zones or on a zone border: keep its edge `house.pcb.via_in_zone_margin` or more inside one zone.
- Zone outlines follow the same geometry as tracks: edges at 0°, 45° or 90°, and one gap between neighbouring zones.
  A step between two zones runs at 45°, both outlines offset half the gap from one centre line. A square step opens the gap at its corner.

## Routing

- Route by hand, track by track. Never use an autorouter.
- Every segment runs at 0°, 45° or 90°. When two points are off the 45° grid, join them with a straight run plus a 45° run.
- Every corner is cut at 45°, `house.pcb.corner_cut` back along each leg. No 90° turn anywhere, not even on a via or a junction:
  a branch joins another track at 45°, and a track that only touches a pad on its way enters or leaves it on a 45° diagonal.
  The one exception is a chain turning at the centre of a pad of its net: each leg lines up pad centres, and the corner sits inside the copper.
  A 90° turn or a branch there is fine.
- Use the fewest bends: a track takes the path with the least total turning. No jog that a straight run or one 45° bend can replace.
- Two 45° bends with a short run between them become one diagonal.
- A path from a grid or A* search comes out as a staircase: a chain of 0.05 to 0.3 mm pieces switching between 0°, 45° and 90°.
  Never leave one in the board. Lay the path by hand, or reduce it to the fewest straight and 45° runs, then look at it on the render.
- A pad centre off the 45° grid (QFN, LGA and TSSOP pads at odd pitches) is not a point to aim at: start or end the track on the grid inside the pad. The few µm to the centre make a jog.
- A track over a via runs through its centre: it ends at the centre or passes straight across it.
  On a run with a cut corner, the via sits on the straight part, at least its radius plus half the track width from where the cut starts.
- A track that passes a pad of its own net runs through that pad. Do not branch a separate stub to it.
  Through means the centre line crosses the pad, through its centre where the path allows. A track that cuts across a corner, or only touches the pad with its edge, leaves the pad hanging off the side of the path.
  A run that skims along a pad's edge while the pad gets its own short stub off it is the same fault: move the run onto the pad's centre line and drop the stub.
- A track that ends at a pad ends inside it, near its centre. A track that stops on the pad's edge only overlaps it by half its width.
  Inside is not enough on a long pad: a track that drops onto its side near one end leaves the centre fed through the pad copper.
  Bring the track to the centre: run on along the pad's axis, or come in on a line through the centre.
  A branch to such a pad leaves from the pad's centre and takes the shortest line to its run (square to it, with the T cut into a Y).
- A decoupling cap sits on the path from where the supply comes in to the pin it decouples: via → cap pad → pin.
  When the three are not in a row, route through the centre of the cap pad anyway, even if it costs a few 45° bends.
- Pads of one net in a row share one straight track, at a coordinate that lies inside all of them, with their via on the same line
  (an inductor and its output cap, a cap → via → cap, a pin → its decoupling cap → via). Do not leave a pad from its corner on a diagonal.
  Neighbouring pins of one part on the same net count too: join them centre to centre, then feed the pair from one of them,
  not with a Y from a junction outside the pins.
- A pull-up or a load cap chains through the pad at the end of its line: the track runs on from that pad's centre into the cap or resistor pad.
  When the two pads share a row, the join is one straight track. Branch off the line before the pad only when the chain is blocked or longer,
  and then as close to the pad as clearance allows.
  A Y where both branches leave 45° off the incoming run is fine: the 90° between the two branches is not a turn.
- A T, a track that ends square on the middle of another track of its net, is a 90° corner too.
  When the branch can't come in on a 45° line, keep the route and cut both inside corners of the T:
  the branch stops one short leg (`house.pcb.tee_leg` × the track width) before the run and splits into two 45° legs that land on the run on both sides.
  Split the run where each leg lands, or KiCad reports the leg end as dangling.
  Leave no stub of the old branch inside the triangle, and give both legs the same length.
- A via that feeds several nearby pads chains through them, pad to pad, instead of sending one track per pad out of the via: the total length is shorter.
- No acute turns (a diagonal doubling back): their cut can't be at 45°. Reshape the path into two 45° bends instead.
- No acute angle between two tracks of a net where they meet either: a branch 45° off a run leaves a narrow wedge,
  a notch the pour can't fill and a thin joint. Leave from a point where the arms end up 90° or more apart, or close the wedge
  with a short track from one arm to the other, so the corner is solid copper.
- The same holds for the whole path from source to end, through pads and vias: on one layer it never turns back more than 90° at a pad. Changing layer through a via is free to go any direction.
  A via that brings the net in from another layer is a source: its branches to two pins may leave at any angle.
  A via feeding a cap pad goes on the far side of the pad, straight out from it, not back toward the pin the track came from.
  A short jog between the pad and its via can hide inside the pad: the via itself must sit in line with the pad centre.
  If an inner-layer track takes the in-line spot, move that track (shift its bend) before accepting a jog.
- Lines of a bus bend concentric, so they stay evenly spaced through the bend: on a 90° bend the outer line takes a longer cut,
  `corner_cut` + n × gap × (2 − √2) for n lines inside it (with a 0.5 mm cut, 0.91 mm for the outer line of a pair 0.7 mm apart).
- Signals of one family or one connector (a serial pair, an I2C pair, an SD bus) walk together: side by side, jogging and turning at the same place, one following the other.
  Staggered jogs look messy and fence in a strip of GND between them that the pour drops.
  Keep one gap along the whole shared run, and fan out of a pin row at the pin pitch.
  A group that can't run side by side without fencing in a GND pocket no via can reach splits up there: the pocket rule wins.
- Lines that mirror each other in a fan or a bus take the same shape on both sides.
- A power path keeps one width from source to load, set by its narrowest forced point (a gap between pads, a connector's contact rating).
  A wider piece in the middle carries nothing extra. Neck down only on the last stretch into a pad narrower than the track.
- Size a power layer change to the net's current limit (a `house.pcb.power_via` carries about 1.5 to 2 A), with vias in parallel when one isn't enough.
  Put them in a row on the track's centre line, so the track runs straight through them without jogs.
- Give power and high-voltage nets their own netclasses with a larger clearance than signals, and keep copper `house.pcb.copper_to_edge` or more from the board edge.
- Vias inside a QFN pin ring: measure from the pad's inner edge, not its centre, and keep `house.pcb.qfn_ring_via_to_drop` off a neighbouring drop. A footprint with longer pads pulls the inner edge in and pushes the vias into the pins.
- A GND pad hemmed in by other nets (LGA sensor pads between supply pads) gets a starved thermal: tie it with a short track to the nearest decoupling cap return, or give it a via clear of the neighbouring pads.
  When its thermal needs two spokes that meet at 90° on the pad, keep them: the DRC wins over the corner rule. Say so when listing the corners left.
- Vias are `house.pcb.via` or bigger: smaller ones cost a fab surcharge (`jlc.via_surcharge`). Never put a via in an SMD pad, except the thermal via of an exposed pad.
- An exposed pad gets one thermal via, where the pad has no paste. An open via under a paste window wicks the
  solder down the hole and away from the pad, and several of them starve the joint. Where the footprint pastes
  the whole pad, remove one paste window in a project copy of the footprint (workflow.md, `lib/project`) and put
  the via there.
  Where that via does not fit, feed the pad on the same layer from a neighbouring pad of its net.
- A through via must clear every layer: check the parts on the other side and the inner-layer tracks under it, with their netclass clearance.
- Before moving a via, check its new spot on every layer. The tracks that run between a cap and its IC often fill the obvious place.

## Keeping the pour whole

- If moving tracks keeps a pour from being cut, or widens a narrow neck in it, without adding bends, move them.
  Push a group of tracks as far as its clearances allow toward the side where the pour has room, so the pour between the tracks and the parts stays wide and connected.
- Keep a via off a narrow neck of a GND pour, such as the strip between a via and parallel tracks: the pour pinches there or splits.
  When the via can't move far enough, move the small part that blocks it.
- A track cuts every pour layer it runs on, and the pour closes round again at its end. A via that ends a track on a poured layer
  needs room on the far side for that: when it sits close to another net's copper (a power track, another via), the pour on the two sides
  of the track only meets far away. Slide the via back along the track it continues on, away from that copper, so the pour wraps round it.
  Keep it in line with the pad or track it feeds: no jog for the move.
- KiCad deletes a pour island that touches no ground, without a warning, so a pocket fenced in by tracks just stays empty.
  After every reroute, refill a copy with island removal off and give every GND pocket where a via fits a via to the other GND layers, whatever its size.
  A small pocket at the corner of an IC is still ground next to its pins: fill it.
  If no via fits, move the tracks around it. Only a sliver between two close tracks may stay empty.
  A track that passes another net's via closer than the pour can follow (two clearances and its minimum width) fences the pocket off:
  shift its bend so it clears the via by that much, and the main pour flows in.

## Stitching and pockets

- Stitch the GND layers along rows: the next via sits `house.pcb.stitch_pitch` after the last one, and when that
  spot is blocked, step on in `house.pcb.stitch_step` increments until one is legal. No grid of extra vias between
  them and no off-grid gap vias: more vias than that are not needed.
- After every reroute, run `scripts/pcbnew/pcb_pockets.py` and give every pocket with a via spot its via. Area
  is not the filter, whether a legal via fits is.
- A 0.6 mm gap across one track between a pocket and the main pour is just the track itself, not a fence you can
  fix by nudging it. Fill a copy and plot the layer:

  ```sh
  scripts/pcbnew/kicad-python.sh scripts/pcbnew/pcb_fill.py <board>.kicad_pcb /tmp/filled.kicad_pcb
  kicad-cli pcb export svg --layers In1.Cu,Edge.Cuts --mode-single --fit-page-to-board -o /tmp/In1.svg /tmp/filled.kicad_pcb
  ```

  Then find the real neck: usually a via ring against a pad's thermal gap or another track's clearance, often 0.01
  to 0.05 mm short. Slide the via along its own track so no jog appears.
- GND pads get the thermal gap (`house.pcb.gnd_thermal_gap`), not the clearance: do the neck arithmetic with it.
- A GND stub from a pad into the open pour looks like a dead end, but it is often the second spoke of a pad hemmed
  in by other nets. Deleting it gives a `starved_thermal` error: check the DRC before calling a track useless.
- Pockets that may stay empty: a sliver between two lines of one bus, or a strip between two close vias where no
  move works. Say so and give the reason; never skip one because it is small.

## Scripted routing

Route by hand, but in scripts: every point is written down, so a placement change costs minutes instead of a
day. `scripts/pcb_route.py` is the library; [templates/route_stage.py](templates/route_stage.py) is an example
stage.

- Placement first, approved by the user. Then route block by block, in an order that lays the tight areas first:
  the MCU fan-out and its decoupling, sensors and buses, connectors, then power, then GND.
- One stage script per block (`route_<block>.py`), each clearing and laying only its own nets. One line per
  track, with a comment saying why the path runs there. Points come from pad centres (`B.pad(ref, num)`) where
  they can, explicit coordinates where they must.
- A `run_all.sh` runs every stage in order on a scratch copy, then `scripts/pcb_drc.py` (which fills the zones in
  memory) and `scripts/pcbnew/pcb_pockets.py`. Keep it next to the stage scripts in the board repository: it is
  board specific.
- No tool in this repository writes the T-to-Y cuts, the stitching vias or the pocket vias. Do them by hand, or
  as lines in the stage scripts so the next full run keeps them: cut every T `pcb_tracks.py --check tees` lists
  into a Y, stitch by the rule above, and give each pocket `pcb_pockets.py` reports the via at its spot. Then run
  the checks again.
- `track()` makes the path octilinear and cuts the corners. A corner next to another net's pad may need a smaller
  cut to keep clearance: pass one size per corner. A concentric outer cut on a short leg is capped at 0.45 of the
  leg and comes out too small, opening a pour pocket between the pair: lay that cut by hand as two points with
  `cut=0`.
- A comment after `;` on a script line can swallow the call that follows it: one statement per line.
- After each stage: `pcb_route.check(nets)`, then the geometric checks (checks.md), the bend count per net
  compared with the last commit, and DRC with 0 copper problems and 0 unconnected in the stage.
- When a check fires on something the user fixed by hand, put their fix into the stage script, so the next full run
  keeps it.
