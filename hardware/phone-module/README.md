# One-line phone module

A general-purpose module that runs one phone line from a shared digital bus: audio, ringing, caller ID and neon message
lamps. How and why it works is on the [design page](https://claude.ai/artifact/ALH5fXVC8Du8qeYUicxkG1). It is separate
from the slic-wart boards, which use the Ag1171.

Open `phone-module.kicad_pro` in KiCad 10. Without KiCad, read `phone-module-schematic.pdf` and
`phone-module-assembly.pdf`, which shows where every part goes.

## Schematic

The first page is a block diagram. Double-click a block to open its sheet:

1. Connections and power: module pins 1 to 12, 3.3 V supplies, programming
2. Controller: STM32G431
3. High-voltage supply: 28 to 118 V from 5 V
4. Line amplifiers: one for TIP, one for RING
5. Audio: ES8311 and the receive amplifier
6. Phone line: lamp safety gate, surge clamp, voltage readings, pins 13 and 14

## Board

66 x 49 mm, four layers, 182 machine-placed parts, all surface-mount parts on the top.

- All 14 pins are in one row along a long edge: J101 (pins 1 to 12), one empty position, then J601 (TIP and RING), at the
  usual 2.54 mm spacing. The empty position keeps the phone line 3.4 mm from pin 12. The holes are 1.5 mm from the board
  edge, so they take straight pins (board lies flat) or right-angle pins (board stands up).
- Layers from the top: parts and signals; ground; power; signals and ground. The power layer is split into 5 V, 3.3 V,
  3.3 V audio, 5 V audio and the high-voltage supply for the output transistors.
- The 5 V converter is at the bottom left, the controller and codec are above it, the two line amplifiers are the matching
  blocks right of center, and the parts that touch the phone line are at the right. TIP and RING run on the back, along the
  right and top edges, to their pins.
- `phone-module.kicad_dru` holds the high-voltage rules. Nets that can reach 124 V keep 0.6 mm from everything else on the
  outer layers and 0.3 mm on the inner layers. IPC-2221B asks for 0.6 mm and 0.2 mm at 101 to 150 V. Keep this file beside
  the board, and refill zones only when it is there.
- Tracks and vias are at least 0.15 mm wide and 0.5 mm across (0.3 mm holes). U201, U301 and U501 have vias in their
  center pads: ask the board maker to plug or tent them.
- The board has reference designators only where there is room. The assembly drawing has all of them.

## Ordering from JLCPCB

The parts were chosen from JLCPCB's basic and "preferred extended" lists wherever one does the job. Every part that is
machine-placed has its LCSC number, maker and maker's part number in the schematic and on the board, so a plugin such as
Fabrication Toolkit can write the parts list and position file.

`jlcpcb/` holds a ready set of files made from this version of the board: the zip for the board, `bom.csv` and
`positions.csv`. Always upload all three together. After any change to the board, make all three again.

- 52 different parts to place: 23 basic, 9 preferred extended, 20 extended. Of the 182 pieces, 153 are basic or preferred.
- C404 and C434 are left empty on purpose, and J101 and J601 are ordinary 2.54 mm headers to solder by hand. All four are
  left out of the parts list and position file.
- All machine-placed parts are on the top, so JLCPCB's cheaper Economic assembly should fit. It charges a loading fee only for
  the extended parts.
- Fabrication Toolkit turns some parts the wrong way. Its corrections for U201, U301, U501, D601 and K601 are stored on
  the board as "FT Rotation Offset". They need the plugin's automatic translations option left on. Checked in JLCPCB's
  placement preview on 2026-12-25 with the files in `jlcpcb/`: all 52 part types matched, and every part with a direction faces
  the right way. Look again after any change.
- Prices and stock change. Check both before ordering.

## Status

Nothing has been built and there is no firmware.

- KiCad's checks: 0 electrical errors, 0 design-rule errors, 0 unconnected pins, and the board matches the schematic.
- The amplifier, audio and phone-line sheets were exported and simulated. Sound levels, ringing and lamp current match the
  design simulations. The transistor and op amp models are generic. The layout itself was not simulated.
- R304, C305 and C306 (the converter's feedback loop) are calculated values. Check them on the bench.
- R312 (33 ohm) and C314 (1 nF) filter the converter's current-sense pin, as the LM5155 datasheet suggests. The values are
  calculated. Check them on the bench too.
- C404 and C434 are empty places for 1 pF across each line amplifier's feedback. The simulated amplifier settles without
  them. Fit them only if the real one rings.
- The controller must trim both line amplifiers from its own readings: 10 mV of input error moves the line by half a volt.
