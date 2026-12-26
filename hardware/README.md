# slic-wart hardware, rev A

Two KiCad projects (the boards are in KiCad 10 format):

- `slic-wart/`: the main board. It holds the mains input, HLK-10M05, 3.3 V buck, W5500 + RJ45, Ag1171 + RJ11, the ES8311
  audio codec and microSD.
- `slic-wart-core/`: the core card, a 4-layer board with the RP2350A, flash, PSRAM and RM2. It stands on edge on the main
  board's top side, along the long wall, and plugs into the main board at J10.

Also here:

- `phone-module/`: a separate design: a one-line phone module with its own high-voltage supply (schematic and board, not
  built). Not part of rev A. It has its own README.
- `phone-module-upright/`: the same module on a 66 x 25 mm board that stands inside the PM2414 in the Ag1171's place (not
  built; the main board does not have its holes yet). It has its own README.
- `rev-b/`: a draft of the next version, with the phone module's circuit in place of the Ag1171. Three boards: main board,
  network card and line card (not built). It has its own README.
- `docs/`: schematic PDFs for both boards and pictures of both sides of each board.
- `tools/`: the Python that generated both projects (see "Regenerating" below).

## What is done and what is left

Main board, locked: the board outline and its four corner notches, the four PM2414 PCB-boss holes (H1 to H4), the two
prong-tab slots (J1, J2), and the J10 holes for the core card.

Core card: the outline, J10 and the RM2 are locked. The RP2350 power section is copied exactly from Raspberry Pi's
RP2350A minimal design (R4, MIT license) and grouped, not locked, so it moves as one piece (group "RP2350
power"). See "RP2350 power" below. In1 is solid GND and In2 is a solid 3V3 plane.

Both boards are fully routed. DRC shows no open connections and no clearance errors, only silkscreen overlaps and a few pads
that get one thermal spoke instead of two.

**The files in `slic-wart/production/` predate the audio codec.** Run the Fabrication Toolkit on the main board again, then
`tools/partnumbers.py bom`, before ordering it. In JLCPCB's placement preview, check pin 1 of U11, U12 and U13: their
rotations have not been checked there yet.

Assembly: every SMD part on both boards is on one side (the main board's back, the core card's B side), so each board
needs only single-sided SMD assembly. The through-hole parts (HLK-10M05, Ag1171, jacks, fuse clips, MOV, bulk cap and
the J10 header) go in by hand or by wave.

## Main board

- 96.0 x 48.6 mm, 1.6 mm, 4 layers (F, In1 3V3, In2 GND, B), for the Polycase PM2414T02XWT (2-prong) wall-plug case. All dimensions come from
  Polycase's STEP model.
- "Bottom" is the short edge away from the blades. The RJ45 and RJ11 face out of that edge.
- The top (F) side faces the case front and has about 25 mm of headroom: HLK-10M05, Ag1171, both jacks, fuse clips,
  MOV, bulk cap and the core card. The back (B) side faces the plug face and has about 5.6 mm (about 1 mm over the prong
  weld disc). The W5500, buck, SLIC level shifters, audio codec, microSD, user button
  (SW3) and the TC2030 SWD pads (J6) go there, along with every other SMD part.
- microSD (J7, Hirose DM3AT-SF-PEJM5, push-push) is on the back side at the long edge on the core-card side, centered at
  x = -11.5 mm. The card goes in through a slot you cut in the side wall. The wall is about 3.4 mm thick there. Measured
  against the outer face, the card's end sits about 2.9 mm inside when locked, 3.7 mm inside when pushed to release, and
  1.1 mm outside when ejected. So the slot also needs a fingertip-sized scoop in the wall.
- microSD runs in SPI mode: SCK, MOSI and MISO on GPIO10 to 12, chip select on GPIO15. The card's DAT1 and DAT2 and its
  card-detect switch only have pull-ups (R42, R43, R45); their J10 pins went to the audio codec. Firmware finds out whether a
  card is there by trying to talk to it.
- RJ11 line protection is the circuit from the Ag1171 datasheet (section 4.2, figure 4): D1 (MB10S bridge) steers either
  wire into D2 (P6SMB82A, an 82 V clamp). R37 (39k across tip and ring) lets the SLIC send audio while on hook, which
  caller ID needs. It adds about 18 mA of idle current.
- Ag1171 supply caps C55 and C56 sit at pins 12 and 13, and D4 sits at pin 14 (PD), which the datasheet calls a
  sensitive node. Keep that trace short.
- Mains: `slic-wart.kicad_dru` requires 6 mm from mains copper to low-voltage copper and 2.5 mm between mains nets. The
  rules match the net names (`AC_*`), not the `Mains` net class, so they still work if the net classes are lost. Keep the
  `AC_` prefix on any new mains net. The GND pours stop at x = +15.5 mm from the board center
  next to the HLK's AC pins and at +19.5 mm past |z| = 11.5 mm, except around C1, where they reach x = +24.5 mm below z = -17 mm. The 6 mm rule, not
  the pour edge, is the real limit.
- Fuse: a 5x20 mm glass slow-blow (T2A 250 VAC, for example Bel 0652C2000-11) in two Bel FC-203-22 PCB clips, lying across
  the board between the HLK and the blades. The HLK sits 3.5 mm closer to the jacks than before to make room.
  The unfused clip (AC_A) is the one next to its own blade (J1).
- Inrush: RT1, a 5D-9 NTC thermistor (5 ohm, 11 mm disc), sits between the blades in series with the HLK's AC_B input
  (net AC_B_L). The varistor RV1 stays ahead of it. RT1 runs hot, so keep it clear of the case and wiring.
- Jacks: J3 is a Pulse J0011D01BNL and J4 a TE 5555165-1. Both replace Amphenol parts that are out of production.
  Do not swap J3 for the J0011D21BNL: its side springs would hit the case post.
- Bring-up: bench 5 V on TP3 and TP4. SWD is the TC2030 footprint J6 on the main board's back side, wired to the
  RP2350 through J10. UART0 is on test pads TP1/TP2 on the core card.

## Audio

- U11 (ES8311) is a 24-bit audio codec on the main board's back, about 13 mm from the Ag1171's audio pins. It replaces the
  PWM output and the RP2350's own ADC input. Only digital signals cross J10.
- U13 (TLV9062, a dual op-amp) sits between the two. Half A turns the codec's differential output into one signal for the
  Ag1171's VIN (gain 1.2). Half B scales the Ag1171's VOUT for the codec's microphone input (gain 0.83). Both roll off
  around 30 kHz. Both also flip the audio's polarity, which can't be heard.
- U12 (LP5907-3.3) makes a quiet 3.3 V (`+3V3_AUD`) from +5V for U13 and the codec's analog side. Don't join it to +3V3, which
  carries the buck's switching noise, or to +3.3VA, which is the W5500's.
- Digital audio is I2S on GPIO13 (bit clock), GPIO14 (word clock), GPIO7 (to the codec) and GPIO22 (from the codec), driven by
  PIO. Control is I2C1 on GPIO26/27, address 0x18, with pull-ups R59 and R60.
- The codec has no master clock wired (MCLK is grounded). Set bit 7 of register 0x00 so that it uses the bit clock instead.
- Silvertel specifies the Ag1171 only from 300 to 3400 Hz, so how it does above that, and how much of the HLK's and the
  buck's noise reaches the codec, has to be measured on the first board.
- There is no 5 V monitor any more (R3 and R4 are gone).

## Core card

- 46.5 x 25.3 mm, 4 layers (F, In1 GND, In2 3V3, B), 1.6 mm. It stands at z = -20.6 mm, from x = -28.75 to +17.75 mm
  (main-board coordinates, origin at the board center). Its top edge is about 1 mm below the inside of the case front,
  counting 0.4 mm of header body under the card. Check this on the first build before closing the case.
- The bottom edge is 0.8 mm lower than the generator scripts draw it, so tracks from J10's even pins can run out below the
  header. With the XKB X1321WR-2x16J-C40D18 header the card then sits about 0.25 mm above the main board. The RM2, the
  header and the card's top edge did not move.
- All parts are on the B side (faces the HLK): RP2350A, its regulator and decoupling, RM2, flash (W25Q128JVSIQ), PSRAM,
  12 MHz crystal and the header body. The F side is bare GND pour.
- There are no BOOTSEL or RUN buttons. BOOTSEL is test pad TP5 (short it to GND at power-up). RUN comes out on J10 and
  the TC2030, so the debugger can reset the chip, and OTA covers the rest.
- The RM2 antenna is at the card's top edge, pointing at the case front. The card is tall so that the antenna end (about
  the top 5 mm) reaches about 3 mm above the HLK module instead of sitting fully beside it. The
  keep-out (35.5 mm wide, 13.5 mm past the module end) is cut out of all four layers.

### RP2350 power (copied from the Raspberry Pi reference)

- Source: `RPI-RP2350A-MINIMAL_R4-S1` from https://datasheets.raspberrypi.com/rp2350/Minimal-KiCAD.zip (MIT license,
  see `tools/rpi_minimal/LICENSE.txt`). It is KiCad 10 format, so `tools/rpi_minimal/convert.py` rebuilds it in KiCad 9
  (`rp2350a_minimal_r4.kicad_pcb`) and extracts its footprints into `RPi_Minimal.pretty`.
- What is copied: U1 (Raspberry Pi's `rpi_rp2350a_vias` footprint with its 9 EP vias), L1, the regulator caps and
  resistor, all ten 100 nF decaps, every track, via and local pour on +1V1, VREG_LX, VREG_AVDD, +3V3 and GND inside
  that section (the 1V1 and 3V3 rings under the chip, the LX and 1V1 regulator pours, the regulator GND pour), with
  the reference's widths, via sizes (0.6/0.25 mm), pad clearances and thermal settings.
- The reference has every part on its top side. Here every part is on B, so the whole section is mirrored onto B (its
  top copper is our B, its bottom copper is our F) and rotated 90 degrees. Nothing moves relative to anything else.
- Part mapping: RPi C6/C7/C9 -> C21/C22/C23 (4.7 uF), R3 -> R10 (33R), L1 -> L1, C8/C10/C11 -> C18/C19/C20 (1V1),
  C12 to C18 -> C10 to C16 (3V3). The parts follow the reference BOM (Murata GRM155R71E104KE14D,
  GRM155R60J475ME47D, Yageo RC0402FR-0733RL, Abracon AOTA-B201610S3R3-101-T).
- The only additions: the reference floods its whole top side with 3V3, so the card has a 3V3 pour on B over the same
  section, and four 3V3 vias off the chip's corners tie it to the In2 plane, because our 3V3 arrives on J10 instead of
  from an LDO on the same layer.
- The core card's rules allow 0.12 mm clearance and 0.25 mm drills, because the reference's 4.7 uF footprint sets
  0.125 mm on its own pads and its vias are 0.25 mm drills.
- The crystal (Y1, R11, C25, C26) is not copied. It sits beside XIN/XOUT on the chip's right side (KiCad's default view).

### Header

- J10 is a right-angle 2x16 1.27 mm header on the B side. Its tails come down past the card edge and solder straight
  into the main board's J10 holes. The main-board holes assume tail offsets of 1.2 mm (even pins) and 2.47 mm (odd
  pins) from the card face. **Check these against the drawing of the header you buy**, or move the main-board J10
  rows to match.

### J10 pinout

The pins and GPIOs are the same on both boards. On the pins marked *, the core card's schematic still uses the old signal names:
SD_D1, SD_D2, SD_DET, AUDIO_PWM, AUDIO_IN and VSENSE_5V, in pin order. The card connects them straight to the RP2350, so it did
not have to change.

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | +3V3 | 2 | +3V3 |
| 3 | GND | 4 | GND |
| 5 | ETH_SCK (GPIO18) | 6 | ETH_MOSI (GPIO19) |
| 7 | ETH_MISO (GPIO16) | 8 | ETH_CS (GPIO17) |
| 9 | GND | 10 | ETH_INT (GPIO21) |
| 11 | ETH_RST (GPIO20) | 12 | SD_CLK (GPIO10) |
| 13 | SD_CMD (GPIO11) | 14 | SD_D0 (GPIO12) |
| 15 | AUD_BCLK* (GPIO13) | 16 | GND |
| 17 | AUD_LRCK* (GPIO14) | 18 | SD_D3 (GPIO15) |
| 19 | AUD_ADC* (GPIO22) | 20 | SLIC_FR (GPIO1) |
| 21 | SLIC_RM (GPIO2) | 22 | SLIC_SHK (GPIO3) |
| 23 | SLIC_PD_N (GPIO6) | 24 | GND |
| 25 | AUD_DAC* (GPIO7) | 26 | AUD_SDA* (GPIO26) |
| 27 | AUD_SCL* (GPIO27) | 28 | LED_DATA (GPIO8) |
| 29 | BTN_USER (GPIO9) | 30 | SWCLK |
| 31 | SWDIO | 32 | RUN |

## Lights

- Message waiting: a plain red through-hole dome LED glued into the case, wired to J8 (JST PH, 2-pin, through-hole, top
  side, pin 1 = anode). R47 (150R) sets about 9 mA. LED_DATA (GPIO8) high turns it on. J8 is more than 6 mm from the
  mains copper; route the wires away from the fuse, MOV and blades.
- Power: the RJ45 LED on J3 pin L3 is on whenever 3V3 is up (R27 goes to GND). The other RJ45 LED still shows Ethernet
  activity from the W5500. There is no separate link light, and the W5500 LINKLED pin is not connected.

## Flash size

These numbers come from building the pico-sdk 2.2.0 examples for `pico2_w` with MinSizeRel:

| Build | Size |
|---|---|
| `picow_ntp_client_background` (WiFi + lwIP) | 297 KB |
| `picow_tls_client_background` (WiFi + lwIP + mbedTLS) | 438 KB |
| CYW43439 firmware blob inside those images | 225 KB |
| `picow_ota_update` app, with the WiFi firmware in its own partition | 73 KB app + 233 KB firmware |

The estimate for slic-wart is about 217 KB of SDK/lwIP/mbedTLS, about 30 KB for the W5500 driver, 60 to 150 KB for
SIP/RTP/G.711/DTMF, about 25 KB for FatFS, and 30 to 60 KB for OTA/HTTP. That comes to about 480 KB of app plus
225 KB of WiFi firmware, or roughly 700 KB per image.

For A/B with headroom: two 1 MB app slots + two 256 KB WiFi-firmware slots + config/logs is about 2.8 MB. So 4 MB
works but is tight, 8 MB is comfortable, and 16 MB costs only about 50 cents more. The card uses the W25Q128JVSIQ
(16 MB, LCSC C97521). The 8 MB W25Q64JVSSIQ (C179171) and the 4 MB W25Q32JVSSIQ (C82344) use the same 208-mil SOIC-8
footprint if you want to swap.

## GPIO map

| GPIO | Use | GPIO | Use |
|---|---|---|---|
| 0 | PSRAM CS (XIP_CS1) | 16 | ETH MISO (SPI0) |
| 1 | SLIC F/R | 17 | ETH CS |
| 2 | SLIC RM | 18 | ETH SCK |
| 3 | SLIC SHK | 19 | ETH MOSI |
| 4 | UART0 TX (TP2) | 20 | ETH RST |
| 5 | UART0 RX (TP1) | 21 | ETH INT |
| 6 | SLIC PD (through a diode, never drives it high) | 22 | Audio data from the codec (I2S, PIO) |
| 7 | Audio data to the codec (I2S, PIO) | 23 | RM2 WL_ON |
| 8 | Message-waiting LED (high = on) | 24 | RM2 data/IRQ |
| 9 | User button | 25 | RM2 CS |
| 10 | SD SCK (SPI1) | 26 | Codec SDA (I2C1) |
| 11 | SD MOSI (SPI1) | 27 | Codec SCL (I2C1) |
| 12 | SD MISO (SPI1) | 28 | Spare (not connected) |
| 13 | Codec bit clock (I2S, PIO) | 29 | RM2 CLK |
| 14 | Codec word clock (I2S, PIO) | | |
| 15 | SD chip select | | |

## Things to check before ordering

- The right-angle header's tail offsets (see "Core card").
- HLK-10M05 height against the case (25.9 mm on the top side; resellers list the module at 21.8 mm) and its creepage to the prong tabs.
- The RJ45 LEDs, per Pulse's drawing: L1/L2 is yellow (Ethernet activity), L3/L4 is green (on whenever 3V3 is up).
- The RJ11 protection is for phones inside the building only, not for wiring that runs outdoors.
- The microSD card positions above come from Hirose's catalog dimensions. Check them against the current drawing before
  cutting the case.

## Regenerating

`tools/` rebuilds both projects from `tools/design.py`. It needs KiCad 9 (`kicad-cli` and the `pcbnew` Python module)
and `shapely`. Choose the board with `BOARD=main` (the default) or `BOARD=core`:

```
cd hardware/tools
for b in main core; do
  d=../slic-wart; [ $b = core ] && d=../slic-wart-core
  BOARD=$b python3 customlib.py $d     # project symbol/footprint library
  BOARD=$b python3 schgen.py $d        # schematic sheets
  BOARD=$b /usr/bin/python3 pcbgen.py $d
  BOARD=$b python3 project.py $d       # .kicad_pro with net classes, .kicad_dru (after pcbgen, which overwrites it)
  /usr/bin/python3 fill.py $d/*.kicad_pcb
done
```

**`pcbgen.py` overwrites the whole board.** Both boards are now routed by hand, so don't run it, `project.py` or `fill.py` on them.
Edit them in KiCad. `pcbgen.py` also doesn't know where the audio codec's parts go.

`schgen.py` still works for the schematic and keeps the symbols already used in the sheets. Run `partnumbers.py sch` after it. It
moves RT1 on the Power sheet and resets a few datasheet links, so look at the diff before you keep a sheet.
