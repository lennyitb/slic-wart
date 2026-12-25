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

70 x 44 mm, four layers, 189 parts, all surface-mount parts on the top.

- J101 (pins 1 to 12) is on the left edge and J601 (TIP and RING) is on the right edge, 66.04 mm (26 x 2.54 mm) apart,
  with every pin on one 2.54 mm grid. Solder the headers from the back, pins down, and the module plugs into perfboard.
- Layers from the top: parts and signals; ground; power; signals and ground. The power layer is split into 5 V, 3.3 V,
  3.3 V audio, 5 V audio and the high-voltage supply for the output transistors.
- The 5 V converter is at the bottom left, the controller and codec are above it, the two line amplifiers are the matching
  blocks right of center, and everything that touches the phone line is at the right edge.
- `phone-module.kicad_dru` holds the high-voltage rules. Nets that can reach 122 V keep 0.6 mm from everything else on the
  outer layers and 0.3 mm on the inner layers. IPC-2221B asks for 0.6 mm and 0.2 mm at 101 to 150 V. Keep this file beside
  the board, and refill zones only when it is there.
- Tracks and vias are at least 0.15 mm wide and 0.5 mm across (0.3 mm holes). U201, U301 and U501 have vias in their
  center pads: ask the board maker to plug or tent them.
- The board has reference designators only where there is room. The assembly drawing has all of them.

## Status

Nothing has been built and there is no firmware.

- KiCad's checks: 0 electrical errors, 0 design-rule errors, 0 unconnected pins, and the board matches the schematic.
- The amplifier, audio and phone-line sheets were exported and simulated. Sound levels, ringing and lamp current match the
  design simulations. The transistor and op amp models are generic. The layout itself was not simulated.
- R304, C305 and C306 (the converter's feedback loop) are calculated values. Check them on the bench.
- The LM5155 datasheet suggests a filter capacitor on the current-sense pin (U301 pin 5). The circuit has none. If the
  converter runs unevenly, add one there first.
- The controller must trim both line amplifiers from its own readings: 10 mV of input error moves the line by half a volt.
