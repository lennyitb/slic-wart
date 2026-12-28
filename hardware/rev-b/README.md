# slic-wart rev B (draft)

Rev A with the Ag1171 replaced by the full circuit of the [super-slic](https://github.com/lennyitb/super-slic) (its
double-sided board), and the RP2350 and W5500 trading places. The aim is to try the super-slic cheaply. **Nothing here has been built, and there is no firmware.** Rev A
(`../slic-wart`, `../slic-wart-core`) is unchanged.

| Board | Size | What is on it | Machine-placed parts |
|---|---|---|---|
| `main-board/` | same outline as rev A | mains input and 5 V module, RP2350A, flash, PSRAM, microSD, both jacks, and the super-slic's controller, audio chip, receive amplifier, lamp gate, lockout and surge clamp | 119, all on the back |
| `network-card/` | 46.5 x 25.3 mm, same outline and place as the rev A core card | W5500, RM2, 3.3 V supply | 33, all on one side (the RM2 is hand-soldered) |
| `line-card/` | 66 x 25 mm, stands where the Ag1171 was | 28 to 118 V converter, TIP and RING amplifiers | 96, all on the side facing the case wall |

Open each folder's `.kicad_pro` in KiCad 10. Each folder also has its schematic as a PDF, and `docs/` has pictures. All
three are 4 layers. Symbols and footprints are shared, in `libraries/`.

## J10, network card (2x16, 1.27 mm)

Rev A sent 27 signals through J10. Rev B sends 16, so most even pins are ground.

| Pins | Signal | Pins | Signal |
|---|---|---|---|
| 1, 2 | +5V to the card | 18 | ETH_INT |
| 5, 7 | ETH_RDP, ETH_RDN | 19 | ETH_MISO |
| 9 | ETH_CT (transmit center tap) | 20 | ETH_RST |
| 10 | ETH_ACTLED | 21 | ETH_CS |
| 11, 13 | ETH_TXP, ETH_TXN | 23, 25, 27, 29 | WL_CLK, WL_DATA, WL_CS, WL_ON |
| 15, 17 | ETH_SCK, ETH_MOSI | 31, 32 | +3V3 from the card |

All other pins are GND. The 3.3 V supply is on the network card, so **the RP2350 only runs with that card fitted**.

## J12 and J13, line card (2.54 mm)

J12, pins 1 to 15: 5V, GND, HV_EN, HV_SET, S_VHV, QUIET, DAC_RING, DAC_TIP, S_AMP_RING, S_AMP_TIP, GND, +5VA, +2V5,
VOICE_N, VOICE_P. J13: AMP_TIP, AMP_RING. The board labels shorten these (for example SNSR is S_AMP_RING, VOIP is VOICE_P).

## RP2350 pins that changed from rev A

| GPIO | Rev B | GPIO | Rev B |
|---|---|---|---|
| 1 | BCLK | 7 | CMD |
| 2 | FS | 26 | super-slic SWDIO |
| 3 | DIN (to the super-slic) | 27 | super-slic SWCLK |
| 6 | DOUT (from the super-slic) | 28 | super-slic reset |

The RP2350 can program the super-slic's controller through GPIO26 to 28, and the same signals are on TP202 to TP204.
microSD keeps its 4-bit bus and card detect. The 5 V monitor is gone.

## Left out compared with the module

- Its own 3.3 V regulator for the controller (the board's 3.3 V is used), USB, the programming connector and the bus
  protection resistors.
- Address pins A0 to A3 are open. Firmware must turn on the internal pull-downs, which makes it module 0.

## Changed from the module

- C513 (the audio chip's quiet input) goes to +2V5 instead of GND. The 2.5 V reference is made on the line card, so any
  voltage between the two boards' grounds would otherwise be heard as noise. In simulation this cuts it about 100 times.

## Safety and layout rules

- Mains copper keeps 6 mm from everything else. Nets that can reach 124 V keep 0.6 mm on the outer layers and 0.3 mm on the
  inner ones. The rules are in each board's `.kicad_dru`: keep it beside the board when refilling zones.
- The line card carries up to 124 V while a phone rings or a neon lamp is lit. Do not touch it with the case open.
- On the main board, the planes on all four layers end 6.1 mm from the nearest mains copper on any layer, drawn as arcs in the
  zone outlines. If a mains part or track moves, redraw them.
- PS1 sits 1.5 mm closer to the prongs than in rev A, which widens the 5 V run beside the mains gap. The microSD socket stops
  it from going further: PS1's GND pin is 0.8 mm from it.
- On the main board, 5 V runs around the outside on the 3.3 V plane layer (In1), as the zone `+5V run`: from PS1 down the left,
  along the bottom edge past J10 and C1, and up beside the mains gap to J12. Keep other nets' vias out of it, because each one
  narrows it.
- For bench work, feed 5 V into TP3 (+) and TP4 (GND) with the mains side disconnected.
- The group "RP2350 power" is the Raspberry Pi reference layout, copied from the core card. Move it as one piece.
- Tracks are at least 0.15 mm wide. U1, U201, U501 and U301 have vias in their center pads: ask the maker to plug or tent them.

## Checked

- Joining the three schematics at their connectors gives the same circuit as the old boards for every part carried over. The
  one difference is on purpose: the Ethernet receive center tap has its own capacitor on each board (C43, C44).
- `check_boards.py` does the same from the finished boards: it plugs them together, checks that every connector pin lands on
  its partner, and compares the joined circuit with the super-slic (saved in `super-slic-nets.json`) and rev A. KiCad checks one project at a time, so
  **run this after any change to any of the three boards** (it needs KiCad's Python).
- The module's audio, ringing, lamp and distortion simulations, repeated on the netlist of the joined boards, give the same
  results as the module. They use generic transistor and op-amp models, and leave out the controller, the audio chip and the
  converter.
- ERC, DRC and schematic parity: no errors and no open connections. The warnings left are silkscreen overlaps, plus two
  symbols that differ from KiCad's own library copies.
- Mains and high-voltage spacing, measured again from the finished copper with a separate script.
- Fit in Polycase's STEP model of the PM2414. The tightest gaps are K601 on the back to the case floor (0.27 mm), the network
  card's top edge to the case front (0.47 mm) and L301 to the case wall (0.8 mm). J3, J4, F1, the RM2, U1, U201, U501 and U301 had no 3D
  model in this check.

## Not checked, or still to do

- Heat, audio noise and Ethernet signal quality. The audio parts now share a board with the RP2350.
- Trim the PS1, J10, J12 and J13 pins to about 2 mm below the main board, or they touch the case.
- No order files yet. After review, run Fabrication Toolkit on each board, then check part directions in JLCPCB's preview.
  C404 and C434 stay empty on purpose, and R12 is not fitted.
