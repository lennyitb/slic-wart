# One-line phone module

The schematic for a general-purpose module that runs one phone line from a shared digital bus: audio, ringing, caller ID
and neon message lamps. How and why it works is on the [design page](https://claude.ai/artifact/ALH5fXVC8Du8qeYUicxkG1).
It is separate from the slic-wart boards, which use the Ag1171.

Open `phone-module.kicad_pro` in KiCad 10, or read `phone-module-schematic.pdf`. The first page is a block diagram.
Double-click a block to open its sheet:

1. Connections and power: module pins 1 to 12, 3.3 V supplies, programming
2. Controller: STM32G431
3. High-voltage supply: 28 to 118 V from 5 V, or the switches for a shared supply
4. Line amplifiers: one for TIP, one for RING
5. Audio: ES8311 and the receive amplifier
6. Phone line: lamp safety gate, surge clamp, voltage readings, pins 13 and 14

## Two builds, one drawing

The design variants "Own supply" and "Shared supply" say which parts to leave off for each build. Choose one in KiCad's
toolbar. The default view shows every part.

## Status

Schematic only. There is no board layout, no firmware, and nothing has been built.

- KiCad's electrical check: 0 errors, 0 warnings.
- The amplifier, audio and phone-line sheets were exported and simulated. Sound levels, ringing and lamp current match the
  design simulations. The transistor and op amp models are generic.
- R304, C305 and C306 (the converter's feedback loop) are calculated values. Check them on the bench.
- The controller must trim both line amplifiers from its own readings: 10 mV of input error moves the line by half a volt.
