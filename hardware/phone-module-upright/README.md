# One-line phone module, upright version

The same circuit as `../phone-module`, on a 66 x 25 mm board that stands on its long edge inside the Polycase PM2414, where
the slic-wart main board now has the Ag1171. How and why the circuit works is on the
[design page](https://claude.ai/artifact/ALH5fXVC8Du8qeYUicxkG1).

Open `phone-module-upright.kicad_pro` in KiCad 10. Without KiCad, read `phone-module-upright-schematic.pdf` and
`phone-module-upright-assembly.pdf`, which has one page for each face.

## How the board is arranged

The layout starts from the pins. All 14 are in one row along the bottom edge, and the parts on both faces are placed so
that each block ends at its own pins.

- Face toward the case wall: everything with high voltage. Left to right: the 5 V to 118 V converter, the RING amplifier,
  the TIP amplifier, and the lamp gate and surge parts above the TIP and RING pins.
- Face toward the middle of the case: the controller above the bus pins, the audio chip beside it, the op amps, the
  low-voltage supplies, the voltage-reading resistors and the pin headers. The programming pads (J102, TP101 to TP201) are
  on this face, so program the module before it goes in the case.
- J101 (pins 1 to 12), one empty position, then J601 (TIP and RING), 2.54 mm apart, right-angle. Same order as the flat
  board.
- Four layers: wall face, ground, power and signals, inside face.
- `phone-module-upright.kicad_dru` holds the high-voltage rules: nets that can reach 124 V keep 0.6 mm from everything else
  on the outer layers and 0.3 mm on the inner layers. Keep this file beside the board, and refill zones only when it is
  there.
- Tracks are at least 0.15 mm wide and 0.14 mm apart, and vias are 0.5 mm with 0.3 mm holes. U201, U301 and U501 have vias in their center
  pads: ask the board maker to plug or tent them.
- The board has reference designators only where there is room. The assembly drawing has all of them.

## Parts that differ from the flat board

| Part | Flat board | Upright board | Why |
|---|---|---|---|
| L301 | 10 uH, 4.5 mm tall | Coilcraft LPS6235-103MRC, 3.5 mm tall | It has to clear the case wall |
| D101, D401 to D404, D431 to D434, D501 to D504 | 1N4148W (SOD-123) | 1N4148WS (SOD-323) | Half the area |
| U401, U502 | TLV9062IDR (SOIC-8) | TLV9062IDGKR (VSSOP-8) | Half the area |
| Q402, Q403, Q405, Q407, Q432, Q433, Q435, Q437 | KiCad's SOT-23 pads | onsemi's recommended SOT-23 pads | Leaves 1 mm for a track under the part |
| R603, R604 | 30 k in 0805 | 30 k in 1206 | Tracks pass under them |
| J101, J601 | Straight headers | Right-angle headers | The board stands up |

Both faces carry surface-mount parts, so assembly costs more than for the flat board.

## Ordering from JLCPCB

The parts were chosen from JLCPCB's basic and "preferred extended" lists wherever one does the job. Every part that is
machine-placed has its LCSC number, maker and maker's part number in the schematic and on the board, so a plugin such as
Fabrication Toolkit can write the parts list and position file.

`jlcpcb/` holds a ready set of files made from this version of the board: the zip for the board, `bom.csv` and
`positions.csv`. Always upload all three together. After any change to the board, make all three again.

- 52 different parts to place: 22 basic, 9 preferred extended, 21 extended. Of the 182 pieces, 151 are basic or preferred.
- C404 and C434 are left empty on purpose, and J101 and J601 are ordinary 2.54 mm headers to solder by hand. All four are
  left out of the parts list and position file.
- Parts on both faces need JLCPCB's Standard assembly, which charges a loading fee for every part type, basic or not.
- Standard assembly needs boards of at least 70 x 70 mm. Leave "Edge Rails/Fiducials" on "Added by JLCPCB": it adds rails
  that make this board 76 x 71 mm, and they snap off afterwards.
- L301 is the part most likely to run out: JLCPCB had 92 on 2026-12-25.
- Fabrication Toolkit turns some parts the wrong way. Its corrections for U201, U301, U401, U501, U502, D601 and K601 are stored on
  the board as "FT Rotation Offset". They need the plugin's automatic translations option left on. Checked in JLCPCB's
  placement preview on 2026-12-25: all 52 part types matched, and every part with a direction faced the right way. Later that
  day a few parts on the inside face moved to make room for the label, without turning. Look again after any change.
- JLCPCB has no picture for U401 and U502 (TLV9062IDGKR) and draws a small checkerboard instead. That is not an error. Their
  direction was checked with a stand-in part (OPA2333AIDGKR, same package).
- Keep one footprint for each part number. JLCPCB skips a part number that is on two lines of the parts list.
- Prices and stock change. Check both before ordering.

## Fit in the PM2414

Measured in Polycase's STEP file with 3D models of the parts, main board top at the height of the case's four board bosses.
Best position: the module's inside face 19.05 mm from the main board's long center line.

| From | To | Gap |
|---|---|---|
| L301 | Case wall | 0.8 mm |
| Top edge of the board | Case front | 1.0 mm |
| Pin headers | HLK-10M05 | 1.3 mm |
| Pin headers | RJ11 jack | 0.8 mm |
| Module | Nearest mains metal (fuse clip) | 7.1 mm |
| Pins cut 2 mm below the main board | Case back | 1.0 mm |

Cut the pins to 2 mm or less below the main board. At their full length they hit the case back.

The slic-wart main board does not take this module yet. It needs a new row of holes in place of the Ag1171's, with new
tracks, and a few small parts on its back moved out of the pin row. In the main board's KiCad coordinates the pin row is
at y = 82.22, 5V is at x = 154.54, and the others follow to the left every 2.54 mm, ending with TIP at 121.52 and RING at
118.98.

## Status

Nothing has been built and there is no firmware.

- KiCad's checks: 0 electrical errors, 0 design-rule errors, 0 unconnected pins, and the board matches the schematic.
- The high-voltage spacing was also measured from the filled copper with a separate script: 0.6 mm outside, 0.3 mm inside.
- The copper between the 5V pin and the converter is about 3 milliohm, and the ground return is about the same.
- Heat inside the closed case and electrical noise were not simulated.
- The bench checks listed in `../phone-module/README.md` (R304, C305, C306, R312, C314, C404, C434, amplifier trim) apply here too.
