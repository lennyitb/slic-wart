# slic-wart hardware, rev A

KiCad 9 project in `slic-wart/`. Open `slic-wart/slic-wart.kicad_pro`.

- `docs/slic-wart-schematic.pdf`: the schematic (root plus power, MCU, network, phone, storage sheets). ERC is clean.
- `docs/board-top.png`, `docs/board-back.png`: the board as committed.
- `tools/`: the Python that generated the project (see "Regenerating" below).

## What is done and what is left

Locked (do not move): the board outline and its four corner notches, the four PM2414 PCB-boss holes (H1 to H4),
and the two prong tab slots (J1, J2).

Pre-routed: the RP2350 power. That covers the core regulator (L1, C21 to C23, R10, and the LX, VIN, FB, AVDD and PGND
traces), every IOVDD and DVDD decoupling cap with its pin trace and GND via, a 3V3 copper pour on F.Cu under the chip,
and a 1V1 trace on F.Cu that runs around the chip to the three DVDD caps. Only the pour itself still needs a feed
from the 3V3 buck (U5, L2).

Placed but not routed: everything else. DRC has no errors except unrouted connections and silkscreen overlaps
(reference designators), which are expected at this stage.

## Board

- 96.0 x 48.6 mm, 1.6 mm, 2 layers, for the Polycase PM2414T02XWT (2-prong) wall-plug case. All dimensions come from
  Polycase's STEP model.
- The top (F) side faces the case floor and has about 25 mm of headroom. The tall parts go there: HLK-10M05, Ag1171,
  RJ45, RJ11, fuse, MOV, and bulk cap. The back (B) side faces the plug face. It has about 5.6 mm of room (about 1 mm
  over the prong weld disc), so the logic is there: RP2350, flash, PSRAM, W5500, RM2, microSD, and the buck.
- The prong tabs (6.3 x 0.71 mm brass, Ø3.18 hole) pass through 6.8 x 1.2 mm plated slots and stick out about 4 mm.
  Solder them from the top side.
- Mains: the net class `Mains` (AC_*) and `slic-wart.kicad_dru` require 6 mm from mains copper to low-voltage copper
  and 2.5 mm between the two mains nets. The GND pours stop at x = +19.5 mm from the board center.
- The RM2 antenna faces the bottom edge. Its keep-out is cut out of both pours and the board edge.
- USB-C did not fit (no hole-free strip at the case edge), so bring-up is over SWD (J6, TC2030-NL) with bench 5 V on
  TP3 and TP4. UART0 is on TP1 and TP2 and on J6 pin 6.
- The microSD slot (J7, Hirose DM3D-SF) is inside the case, so changing the card means opening the lid.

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
works but is tight, 8 MB is comfortable, and 16 MB costs only about 50 cents more. The board uses the W25Q128JVSIQ
(16 MB, LCSC C97521). The 8 MB W25Q64JVSSIQ (C179171) and the 4 MB W25Q32JVSSIQ (C82344) use the same 208-mil SOIC-8
footprint if you want to swap.

## GPIO map

| GPIO | Use | GPIO | Use |
|---|---|---|---|
| 0 | PSRAM CS (XIP_CS1) | 16 | ETH MISO (SPI0) |
| 1 | SLIC F/R | 17 | ETH CS |
| 2 | SLIC RM | 18 | ETH SCK |
| 3 | SLIC SHK | 19 | ETH MOSI |
| 4 | UART0 TX | 20 | ETH RST |
| 5 | UART0 RX | 21 | ETH INT |
| 6 | SLIC PD (through a diode, never drives it high) | 22 | SD card detect |
| 7 | Audio out (PWM, two-pole RC filter) | 23 | RM2 WL_ON |
| 8 | Status LED (green) | 24 | RM2 data/IRQ |
| 9 | User button | 25 | RM2 CS |
| 10 | SD CLK (SPI1 / PIO SDIO) | 26 | Audio in (ADC0) |
| 11 | SD CMD | 27 | 5 V sense (ADC1, 10k/10k) |
| 12-15 | SD D0-D3 | 28 | Aux LED (amber) |
| | | 29 | RM2 CLK |

## Things to check before ordering

- HLK-10M05 height against the case (about 25 mm on the top side) and its creepage to the prong tabs.
- The Ag1171 input thresholds at 5 V. F/R and RM are level-shifted with 74AHCT1G125 buffers to be safe, and SHK comes
  back through a 10k/20k divider.
- The RJ45 LED pins. On the RJMG1BD3B8K1ANR symbol, L1 and L4 are anodes tied to 3V3 and the LEDs sink into the
  W5500.
- There is no surge protection on the RJ11 side beyond the 100 V tip/ring caps.

## Regenerating

`tools/` rebuilds the project from `tools/design.py`. It needs KiCad 9 (`kicad-cli` and the `pcbnew` Python module)
and `shapely`.

```
cd hardware/tools
python3 customlib.py ../slic-wart      # project symbol/footprint library
python3 project.py ../slic-wart        # .kicad_pro with net classes, .kicad_dru
python3 schgen.py ../slic-wart         # schematic sheets
/usr/bin/python3 pcbgen.py ../slic-wart  # board: outline, holes, placement, RP2350 power routing
/usr/bin/python3 fill.py ../slic-wart/slic-wart.kicad_pcb
```

**`pcbgen.py` overwrites the whole board.** Once you start routing by hand, edit the board in KiCad and stop using
the generator.
