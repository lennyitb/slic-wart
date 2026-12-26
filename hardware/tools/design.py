# slic-wart rev A design data: parts, nets and footprints, for two boards.
# BOARD=main (default): wall-wart main board.  BOARD=core: the stand-up core card (RP2350, flash, PSRAM, RM2).
# Each part: ref, lib_id, value, footprint, sheet, pins {pin_number: net}, extra props.
# Net None = no-connect flag. Pins not listed are hidden/stacked or NC by design (checked in gen).

import os
BOARD = os.environ.get('BOARD', 'main')
PROJECT = {'main': 'slic-wart', 'core': 'slic-wart-core'}[BOARD]

POWER_NETS = {'+5V': 'power:+5V', '+3V3': 'power:+3V3', 'GND': 'power:GND', '+1V1': 'power:+1V1', '+3.3VA': 'power:+3.3VA'}

R0402 = 'Resistor_SMD:R_0402_1005Metric'
C0402 = 'Capacitor_SMD:C_0402_1005Metric'
R0603 = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'

parts = []
def P(ref, lib, value, fp, sheet, pins, **kw):
    parts.append(dict(ref=ref, lib=lib, value=value, fp=fp, sheet=sheet, pins=pins, **kw))
def R(ref, value, a, b, sheet, fp=R0603, **kw):
    P(ref, 'Device:R', value, fp, sheet, {'1': a, '2': b}, **kw)
def C(ref, value, a, b, sheet, fp=C0603, **kw):
    P(ref, 'Device:C', value, fp, sheet, {'1': a, '2': b}, **kw)
def FLAG(sheet, net):
    P('#FLG', 'power:PWR_FLAG', 'PWR_FLAG', '', sheet, {'1': net})

# ---------------- Power ----------------
S = 'power'
P('J1', 'Connector_Generic:Conn_01x01', 'Prong A', 'slic-wart:PM2414_Blade_Tab', S, {'1': 'AC_A'}, desc='PM2414 blade solder tab (plated slot)')
P('J2', 'Connector_Generic:Conn_01x01', 'Prong B', 'slic-wart:PM2414_Blade_Tab', S, {'1': 'AC_B'}, desc='PM2414 blade solder tab (plated slot)')
P('F1', 'Device:Fuse', 'T2A 250VAC 5x20 slow-blow glass (Bel 0652C2000-11), Bel FC-203-22 clips', 'Fuse:Fuseholder_Clip-5x20mm_Bel_FC-203-22_Lateral_P17.80x5.00mm_D1.17mm_Horizontal', S, {'1': 'AC_A', '2': 'AC_A_F'})
P('RV1', 'Device:Varistor', '07D431K (275VAC)', 'Varistor:RV_Disc_D7mm_W3.4mm_P5mm', S, {'1': 'AC_A_F', '2': 'AC_B'})
P('PS1', 'Converter_ACDC:HLK-10M05', 'HLK-10M05', 'Converter_ACDC:Converter_ACDC_Hi-Link_HLK-10Mxx', S, {'1': 'AC_A_F', '2': 'AC_B_L', '4': '+5V', '3': 'GND'})
P('RT1', 'Device:Thermistor_NTC', '5D-9 inrush NTC (5R, 3A)', 'slic-wart:NTC_Disc_D11mm_W5.5mm_P7.5mm', S, {'1': 'AC_B', '2': 'AC_B_L'})
P('C1', 'Device:C_Polarized', '470uF 10V', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm', S, {'1': '+5V', '2': 'GND'})
C('C2', '100nF', '+5V', 'GND', S)
P('TP3', 'Connector:TestPoint', 'Bench +5V', 'TestPoint:TestPoint_Pad_2.0x2.0mm', S, {'1': '+5V'}, desc='Bring-up: feed 5 V here with PS1 unplugged from mains')
P('TP4', 'Connector:TestPoint', 'Bench GND', 'TestPoint:TestPoint_Pad_2.0x2.0mm', S, {'1': 'GND'})
P('U5', 'Regulator_Switching:AP63203WU', 'AP63203WU', 'Package_TO_SOT_SMD:TSOT-23-6', S,
  {'3': '+5V', '2': '+5V', '4': 'GND', '5': 'BUCK_SW', '6': 'BUCK_BST', '1': '+3V3'})
C('C3', '10uF', '+5V', 'GND', S, fp=C0805)
C('C4', '100nF', 'BUCK_BST', 'BUCK_SW', S)
P('L2', 'Device:L', '4.7uH', 'Inductor_SMD:L_Cenker_CKCS4020', S, {'1': 'BUCK_SW', '2': '+3V3'})
C('C5', '22uF', '+3V3', 'GND', S, fp=C0805)
C('C6', '22uF', '+3V3', 'GND', S, fp=C0805)
for n in ['+3V3', 'AC_A_F', 'AC_B_L']:
    FLAG(S, n)

# ---------------- MCU ----------------
S = 'mcu'
gp = {0: 'PSRAM_CS', 1: 'SLIC_FR', 2: 'SLIC_RM', 3: 'SLIC_SHK', 4: 'UART_TX', 5: 'UART_RX', 6: 'SLIC_PD_N', 7: 'AUDIO_PWM',
      8: 'LED_DATA', 9: 'BTN_USER', 10: 'SD_CLK', 11: 'SD_CMD', 12: 'SD_D0', 13: 'SD_D1', 14: 'SD_D2', 15: 'SD_D3',
      16: 'ETH_MISO', 17: 'ETH_CS', 18: 'ETH_SCK', 19: 'ETH_MOSI', 20: 'ETH_RST', 21: 'ETH_INT', 22: 'SD_DET',
      23: 'WL_ON', 24: 'WL_DATA', 25: 'WL_CS', 26: 'AUDIO_IN', 27: 'VSENSE_5V', 28: None, 29: 'WL_CLK'}
gpio_pin = {0: '2', 1: '3', 2: '4', 3: '5', 4: '7', 5: '8', 6: '9', 7: '10', 8: '12', 9: '13', 10: '14', 11: '15', 12: '16', 13: '17',
            14: '18', 15: '19', 16: '27', 17: '28', 18: '29', 19: '31', 20: '32', 21: '33', 22: '34', 23: '35', 24: '36', 25: '37',
            26: '40', 27: '41', 28: '42', 29: '43'}
u1 = {gpio_pin[g]: n for g, n in gp.items()}
u1.update({'1': '+3V3', '6': '+1V1', '44': '+3V3', '46': 'VREG_AVDD', '47': 'GND', '48': 'VREG_LX', '49': '+3V3', '50': '+1V1',
           '53': '+3V3', '54': '+3V3', '61': 'GND', '26': 'RUN', '51': None, '52': None, '60': 'QSPI_SS',
           '56': 'QSPI_SCLK', '57': 'QSPI_SD0', '59': 'QSPI_SD1', '58': 'QSPI_SD2', '55': 'QSPI_SD3', '21': 'XIN', '22': 'XOUT_R',
           '24': 'SWCLK', '25': 'SWDIO'})
# The U1 footprint, its regulator and its decoupling are copied part for part, track for track, from Raspberry Pi's
# RP2350A minimal design (R4, MIT license, see tools/rpi_minimal). Refs map: RPi C6->C21, C7->C22, C9->C23, R3->R10,
# L1->L1, C8/C10/C11->C18/C19/C20, C12..C18->C10..C16. Values and parts follow that design's BOM.
RPI = 'RPi_Minimal:'
P('U1', 'MCU_RaspberryPi:RP2350A', 'RP2350A', RPI + 'rpi_rp2350a_vias', S, u1)
for ref in ['C10', 'C11', 'C12', 'C13', 'C14', 'C15', 'C16']:   # IOVDD, QSPI_IOVDD, USB_OTP_VDD, ADC_AVDD (7, as in the reference)
    C(ref, '100nF', '+3V3', 'GND', S, fp=RPI + 'generic_capc1005x50')   # Murata GRM155R71E104KE14D
for ref in ['C18', 'C19', 'C20']:                 # DVDD pins 6,23,39
    C(ref, '100nF', '+1V1', 'GND', S, fp=RPI + 'generic_capc1005x50')
C('C21', '4.7uF', '+3V3', 'GND', S, fp=RPI + 'generic_capc1005x50_wide')   # VREG_VIN; Murata GRM155R60J475ME47D
C('C22', '4.7uF', '+1V1', 'GND', S, fp=RPI + 'generic_capc1005x50_wide')   # VREG output
C('C23', '4.7uF', 'VREG_AVDD', 'GND', S, fp=RPI + 'generic_capc1005x50')
R('R10', '33R', '+3V3', 'VREG_AVDD', S, fp=RPI + 'generic_resc1005x35')    # Yageo RC0402FR-0733RL
P('L1', 'Device:L', '3.3uH AOTA-B201610S3R3-101-T', RPI + 'abracon_aota-b201610s3r3-101-t', S, {'1': '+1V1', '2': 'VREG_LX'})
C('C24', '10uF', '+3V3', 'GND', S, fp=C0603)
P('Y1', 'Device:Crystal_GND24', '12MHz ABM8-272-T3', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', S, {'1': 'XIN', '3': 'XOUT', '2': 'GND'})
R('R11', '1k', 'XOUT_R', 'XOUT', S, fp=R0402)
C('C25', '15pF', 'XIN', 'GND', S, fp=C0402)
C('C26', '15pF', 'XOUT', 'GND', S, fp=C0402)
P('U2', 'Memory_Flash:W25Q128JVS', 'W25Q128JVSIQ', 'Package_SO:SOIC-8_5.3x5.3mm_P1.27mm', S,
  {'1': 'QSPI_SS', '6': 'QSPI_SCLK', '5': 'QSPI_SD0', '2': 'QSPI_SD1', '3': 'QSPI_SD2', '7': 'QSPI_SD3', '8': '+3V3', '4': 'GND'})
C('C27', '100nF', '+3V3', 'GND', S, fp=C0402)
R('R12', '10k DNP', 'QSPI_SS', '+3V3', S, fp=R0402, dnp=True)
R('R13', '1k', 'QSPI_SS', 'BOOTSEL', S, fp=R0402)
P('TP5', 'Connector:TestPoint', 'BOOTSEL', 'TestPoint:TestPoint_Pad_D1.0mm', S, {'1': 'BOOTSEL'}, desc='Short to GND at reset to enter BOOTSEL (not needed with SWD)')
P('U3', 'Memory_RAM:APS6404L-3SQRx-SN', 'APS6404L-3SQR-SN (optional PSRAM)', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', S,
  {'1': 'PSRAM_CS', '6': 'QSPI_SCLK', '5': 'QSPI_SD0', '2': 'QSPI_SD1', '3': 'QSPI_SD2', '7': 'QSPI_SD3', '8': '+3V3', '4': 'GND'})
C('C28', '100nF', '+3V3', 'GND', S, fp=C0402)
R('R14', '10k', 'PSRAM_CS', '+3V3', S, fp=R0402)
R('R15', '10k', 'RUN', '+3V3', S, fp=R0402)
P('TP1', 'Connector:TestPoint', 'UART_RX', 'TestPoint:TestPoint_Pad_D1.0mm', S, {'1': 'UART_RX'})
P('TP2', 'Connector:TestPoint', 'UART_TX', 'TestPoint:TestPoint_Pad_D1.0mm', S, {'1': 'UART_TX'})
FLAG(S, '+1V1')
FLAG(S, 'VREG_AVDD')

# ---------------- Network ----------------
S = 'network'
P('U4', 'Interface_Ethernet:W5500', 'W5500', 'Package_QFP:LQFP-48_7x7mm_P0.5mm', S,
  {'32': 'ETH_CS', '33': 'ETH_SCK', '34': 'ETH_MISO', '35': 'ETH_MOSI', '36': 'ETH_INT', '37': 'ETH_RST',
   '45': None, '44': None, '43': None, '30': 'ETH_XI', '31': 'ETH_XO',
   '38': 'GND', '39': 'GND', '40': 'GND', '41': 'GND', '42': 'GND', '23': 'GND',
   '28': '+3V3', '29': 'GND', '4': '+3.3VA', '3': 'GND', '1': 'ETH_TXN', '2': 'ETH_TXP', '5': 'ETH_RXN', '6': 'ETH_RXP',
   '24': None, '25': None, '26': None, '27': 'ETH_ACTLED', '10': 'ETH_EXRES', '18': None, '20': 'ETH_TOCAP', '22': 'ETH_1V2O'})
R('R20', '12.4k 1%', 'ETH_EXRES', 'GND', S)
C('C30', '4.7uF', 'ETH_TOCAP', 'GND', S)
C('C31', '10nF', 'ETH_1V2O', 'GND', S)
P('Y2', 'Device:Crystal_GND24', '25MHz', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', S, {'1': 'ETH_XI', '3': 'ETH_XO', '2': 'GND'})
C('C32', '18pF', 'ETH_XI', 'GND', S)
C('C33', '18pF', 'ETH_XO', 'GND', S)
P('FB1', 'Device:FerriteBead_Small', '600R@100MHz', 'Inductor_SMD:L_0603_1608Metric', S, {'1': '+3V3', '2': '+3.3VA'})
for ref in ['C34', 'C35', 'C36', 'C37']:
    C(ref, '100nF', '+3.3VA', 'GND', S)
C('C38', '10uF', '+3.3VA', 'GND', S, fp=C0805)
C('C39', '100nF', '+3V3', 'GND', S)
R('R21', '10k', 'ETH_RST', '+3V3', S)
R('R22', '49.9R 1%', 'ETH_TXP', '+3.3VA', S)
R('R23', '49.9R 1%', 'ETH_TXN', '+3.3VA', S)
C('C40', '22nF', '+3.3VA', 'GND', S)
C('C41', '6.8nF', 'ETH_RXP', 'ETH_RDP', S)
C('C42', '6.8nF', 'ETH_RXN', 'ETH_RDN', S)
R('R24', '49.9R 1%', 'ETH_RXP', 'ETH_RXCT', S)
R('R25', '49.9R 1%', 'ETH_RXN', 'ETH_RXCT', S)
C('C43', '10nF', 'ETH_RXCT', 'GND', S)
P('J3', 'Connector:RJ45_Amphenol_RJMG1BD3B8K1ANR', 'J0011D01BNL (Pulse MagJack)', 'slic-wart:RJ45_Pulse_J0011D01BNL_Horizontal', S,
  {'R1': 'ETH_TXP', 'R2': 'ETH_TXN', 'R4': '+3.3VA', 'R3': 'ETH_RDP', 'R6': 'ETH_RDN', 'R5': 'ETH_RXCT', 'R8': 'GND', 'SH': 'GND',
   'L1': '+3V3', 'L2': 'ETH_LED_Y', 'L4': '+3V3', 'L3': 'ETH_LED_G'})
R('R26', '330R', 'ETH_LED_Y', 'ETH_ACTLED', S)
R('R27', '330R', 'ETH_LED_G', 'GND', S)          # RJ45 LED used as the power light: on whenever 3V3 is up
S = 'wifi'
P('U6', 'slic-wart:RM2', 'Raspberry Pi RM2', 'slic-wart:RPi_RM2', S,
  {'1': 'GND', '2': None, '3': 'WL_CLK', '5': 'WL_DATA', '6': 'WL_DO', '8': None, '9': 'WL_CS', '10': 'WL_IRQ',
   '12': 'WL_ON', '13': 'WL_ON', '14': '+3V3', '16': '+3V3', '17': None, '18': None, '19': None, '20': None})
R('R28', '470R', 'WL_DO', 'WL_DATA', S, fp=R0402)
R('R29', '10k', 'WL_IRQ', 'WL_DATA', S, fp=R0402)
C('C45', '100nF', '+3V3', 'GND', S)
FLAG('network', '+3.3VA')

# ---------------- Phone ----------------
S = 'phone'
P('U7', 'slic-wart:Ag1171', 'Ag1171', 'slic-wart:Silvertel_Ag1171_SIL14', S,
  {'1': 'LINE_RING', '2': 'LINE_TIP', '3': 'SLIC_FR_5V', '4': 'SLIC_RM_5V', '5': 'SLIC_SHK_5V', '9': 'SLIC_VIN', '10': 'SLIC_VOUT',
   '12': 'GND', '13': '+5V', '14': 'SLIC_PD'})
P('U8', '74xGxx:74AHCT1G125', '74AHCT1G125', 'Package_TO_SOT_SMD:SOT-23-5', S, {'1': 'GND', '2': 'SLIC_FR', '4': 'SLIC_FR_5V', '5': '+5V', '3': 'GND'})
P('U9', '74xGxx:74AHCT1G125', '74AHCT1G125', 'Package_TO_SOT_SMD:SOT-23-5', S, {'1': 'GND', '2': 'SLIC_RM', '4': 'SLIC_RM_5V', '5': '+5V', '3': 'GND'})
C('C46', '100nF', '+5V', 'GND', S)
C('C47', '100nF', '+5V', 'GND', S)
R('R30', '10k', 'SLIC_SHK_5V', 'SLIC_SHK', S)
R('R31', '20k', 'SLIC_SHK', 'GND', S)
P('D4', 'Diode:BAT54W', 'BAT54W', 'Package_TO_SOT_SMD:SOT-323_SC-70', S, {'1': 'SLIC_PD', '3': 'SLIC_PD_N'})
# Audio: ES8311 24-bit codec. Its analog side runs from its own quiet 3.3 V (U12, fed from +5V), not from the buck.
# U13 is the op-amp between codec and SLIC. Half A turns the codec's differential output into SLIC_VIN (gain 1.2, 28 kHz low-pass).
# Half B inverts and scales SLIC_VOUT for the codec's microphone input (gain 0.83, 34 kHz low-pass). AUD_BIAS is half of +3V3_AUD.
P('U11', 'slic-wart:ES8311', 'ES8311', 'Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm', S,
  {'1': 'AUD_SCL', '2': 'GND', '3': '+3V3', '4': '+3V3', '5': 'GND', '6': 'AUD_BCLK', '7': 'AUD_ADC', '8': 'AUD_LRCK', '9': 'AUD_DAC',
   '10': 'GND', '11': '+3V3_AUD', '12': 'AUD_OUTP', '13': 'AUD_OUTN', '14': 'AUD_DVREF', '15': 'AUD_AVREF', '16': 'AUD_VMID',
   '17': 'AUD_MICN', '18': 'AUD_MICP', '19': 'AUD_SDA', '20': 'GND', '21': 'GND'},
  desc='I2C address 0x18 (CE low). MCLK is unused: set reg 0x00 bit 7 so the codec clocks itself from BCLK')
P('U12', 'Regulator_Linear:LP5907MFX-3.3', 'LP5907MFX-3.3', 'Package_TO_SOT_SMD:SOT-23-5', S,
  {'1': '+5V', '2': 'GND', '3': '+5V', '5': '+3V3_AUD'}, desc='Quiet 3.3 V for the codec analog side and U13')
P('U13', 'slic-wart:TLV9062_Dual', 'TLV9062', 'Package_SO:VSSOP-8_3x3mm_P0.65mm', S,
  {'1': 'AUD_OPA', '2': 'AUD_INA_N', '3': 'AUD_INA_P', '4': 'GND', '5': 'AUD_BIAS', '6': 'AUD_INB_N', '7': 'AUD_OPB', '8': '+3V3_AUD'})
# codec -> SLIC. OUTN drives the + side and OUTP the - side: it flips the audio's polarity, which nobody hears, and saves crossing the tracks.
R('R51', '10k', 'AUD_OUTN', 'AUD_INA_P', S, fp=R0402)
R('R52', '10k', 'AUD_OUTP', 'AUD_INA_N', S, fp=R0402)
R('R53', '12k', 'AUD_INA_N', 'AUD_OPA', S, fp=R0402)
R('R54', '12k', 'AUD_BIAS', 'AUD_INA_P', S, fp=R0402)
C('C63', '470pF', 'AUD_INA_N', 'AUD_OPA', S, fp=C0402)
C('C64', '470pF', 'AUD_BIAS', 'AUD_INA_P', S, fp=C0402)
C('C52', '100nF', 'SLIC_VIN', 'AUD_OPA', S)
# SLIC -> codec
C('C48', '1uF', 'AUD_TX', 'SLIC_VOUT', S)
R('R55', '12k', 'AUD_TX', 'AUD_INB_N', S, fp=R0402)
R('R56', '10k', 'AUD_OPB', 'AUD_INB_N', S, fp=R0402)
C('C65', '470pF', 'AUD_OPB', 'AUD_INB_N', S, fp=C0402)
C('C66', '1uF', 'AUD_OPB', 'AUD_MICP', S, fp=C0402)
C('C73', '1uF', 'GND', 'AUD_MICN', S, fp=C0402)
# bias, references and supplies
R('R57', '10k', '+3V3_AUD', 'AUD_BIAS', S, fp=R0402)
R('R58', '10k', 'GND', 'AUD_BIAS', S, fp=R0402)
C('C69', '1uF', 'GND', 'AUD_BIAS', S, fp=C0402)
C('C60', '1uF', 'AUD_AVREF', 'GND', S, fp=C0402)
C('C61', '1uF', 'AUD_DVREF', 'GND', S, fp=C0402)
C('C67', '1uF', 'AUD_VMID', 'GND', S, fp=C0402)
C('C62', '1uF', '+3V3_AUD', 'GND', S, fp=C0402)
C('C68', '100nF', 'GND', '+3V3_AUD', S, fp=C0402)
C('C71', '1uF', '+5V', 'GND', S, fp=C0402)
C('C72', '1uF', 'GND', '+3V3_AUD', S, fp=C0402)
C('C70', '100nF', 'GND', '+3V3', S, fp=C0402)
C('C74', '1uF', 'GND', '+3V3', S, fp=C0402)
R('R59', '4.7k', '+3V3', 'AUD_SDA', S, fp=R0402)
R('R60', '4.7k', 'AUD_SCL', '+3V3', S, fp=R0402)
C('C53', '10nF 250V', 'LINE_TIP', 'GND', S, fp=C0805)
C('C54', '10nF 250V', 'LINE_RING', 'GND', S, fp=C0805)
# Line protection from the Ag1171 datasheet (section 4.2, figure 4): a bridge steers either wire into one 82 V clamp.
P('D1', 'Diode_Bridge:MB4S', 'MB10S', 'Package_TO_SOT_SMD:TO-269AA', S, {'1': 'LINE_TIP', '2': 'LINE_RING', '3': 'LINE_CLAMP', '4': 'GND'})
P('D2', 'Device:D_Zener', 'P6SMB82A (82 V unidirectional TVS)', 'Diode_SMD:D_SMB', S, {'1': 'LINE_CLAMP', '2': 'GND'})
R('R37', '39k 1%', 'LINE_TIP', 'LINE_RING', S, fp='Resistor_SMD:R_1206_3216Metric')   # DC bias for on-hook transmission (caller ID); 1206 for the power while ringing
C('C55', '47uF', '+5V', 'GND', S, fp='Capacitor_SMD:C_1206_3216Metric')
C('C56', '100nF', '+5V', 'GND', S)
P('J4', 'Connector:RJ12', '5555165-1 (TE RJ11 jack, 6P6C)', 'slic-wart:RJ25_TE_5555165-1_Horizontal', S,
  {'3': 'LINE_RING', '4': 'LINE_TIP', '1': None, '2': None, '5': None, '6': None})

# ---------------- Storage ----------------
S = 'storage'
P('J7', 'Connector:Micro_SD_Card_Det_Hirose_DM3AT', 'microSD push-push (Hirose DM3AT-SF-PEJM5)', 'Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5', S,
  {'1': 'SD_D2', '2': 'SD_D3', '3': 'SD_CMD', '4': '+3V3', '5': 'SD_CLK', '6': 'GND', '7': 'SD_D0', '8': 'SD_D1',
   '10': 'SD_DET', '9': 'GND', '11': 'GND'})
for ref, n in [('R40', 'SD_CMD'), ('R41', 'SD_D0'), ('R42', 'SD_D1'), ('R43', 'SD_D2'), ('R44', 'SD_D3'), ('R45', 'SD_DET')]:
    R(ref, '10k', n, '+3V3', S, fp=R0402)
C('C57', '10uF', '+3V3', 'GND', S)
C('C58', '100nF', '+3V3', 'GND', S)

# ---------------- Core card connector (same pins on both boards) ----------------
# These are the core card's net names. The main board uses six of the pins for the audio codec, see J10_MAIN.
J10_PINS = {'1': '+3V3', '2': '+3V3', '3': 'GND', '4': 'GND', '5': 'ETH_SCK', '6': 'ETH_MOSI', '7': 'ETH_MISO', '8': 'ETH_CS',
            '9': 'GND', '10': 'ETH_INT', '11': 'ETH_RST', '12': 'SD_CLK', '13': 'SD_CMD', '14': 'SD_D0', '15': 'SD_D1', '16': 'GND',
            '17': 'SD_D2', '18': 'SD_D3', '19': 'SD_DET', '20': 'SLIC_FR', '21': 'SLIC_RM', '22': 'SLIC_SHK', '23': 'SLIC_PD_N',
            '24': 'GND', '25': 'AUDIO_PWM', '26': 'AUDIO_IN', '27': 'VSENSE_5V', '28': 'LED_DATA', '29': 'BTN_USER', '30': 'SWCLK',
            '31': 'SWDIO', '32': 'RUN'}
S = 'coreio'
P('J10', 'Connector_Generic:Conn_02x16_Odd_Even', 'To main board (right-angle 2x16 1.27 mm)', 'Connector_PinHeader_1.27mm:PinHeader_2x16_P1.27mm_Horizontal',
  S, J10_PINS, desc='Right-angle header; its tails solder straight into the main board')
C('C59', '22uF 6.3V', '+3V3', 'GND', S, fp=C0805)   # card bulk, next to the RM2 supply pins
FLAG(S, '+3V3')
FLAG(S, 'GND')

# The codec took over two microSD data lines, card detect, the old PWM and ADC audio lines and the 5 V monitor. The card is wired
# straight from J10 to the RP2350 on all six, so only the names differ: GPIO13, 14, 22, 7, 26 and 27.
J10_MAIN = {**J10_PINS, '15': 'AUD_BCLK', '17': 'AUD_LRCK', '19': 'AUD_ADC', '25': 'AUD_DAC', '26': 'AUD_SDA', '27': 'AUD_SCL'}
S = 'ui'
P('J10', 'Connector_Generic:Conn_02x16_Odd_Even', 'Core card', 'Connector_PinHeader_1.27mm:PinHeader_2x16_P1.27mm_Vertical',
  S, J10_MAIN, desc='Hole pattern for the core card header tails')
P('SW3', 'Switch:SW_Push', 'USER', 'Button_Switch_SMD:SW_SPST_B3U-1000P', S, {'1': 'BTN_USER', '2': 'GND'})
R('R46', '10k', 'BTN_USER', '+3V3', S, fp=R0402)
P('J6', 'Connector:Conn_ARM_SWD_TagConnect_TC2030-NL', 'SWD (TC2030-NL)', 'Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical', S,
  {'1': '+3V3', '2': 'SWDIO', '3': 'RUN', '4': 'SWCLK', '5': 'GND', '6': None}, desc='SWD to the core card through J10')

# Message-waiting light: a 5 mm red LED glued into the case, on wires. LED_DATA (GPIO8) high = lit.
R('R47', '150R', 'LED_DATA', 'MWI_A', S)
P('J8', 'Connector_Generic:Conn_01x02', 'MWI LED (JST PH, 1 = anode)', 'Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical', S, {'1': 'MWI_A', '2': 'GND'})

# ---------------- Root: mechanical ----------------
S = 'root'
for i in range(1, 5):
    P(f'H{i}', 'Mechanical:MountingHole', 'PM2414 boss, #4 screw', 'slic-wart:PM2414_Boss_Hole', S, {})

ALL_SHEETS = {
    'main': [('power', 'Power', 'AC input, isolated 5 V module, 3.3 V buck, bench 5 V pads'),
             ('network', 'Network', 'W5500 Ethernet with MagJack'),
             ('phone', 'Phone', 'Ag1171 SLIC, RJ11, ES8311 audio codec'),
             ('storage', 'Storage', 'microSD (SPI). SD_D1, SD_D2 and SD_DET only have pull-ups'),
             ('ui', 'Core card and UI', 'Core card connector, SWD, user button, message light')],
    'core': [('mcu', 'MCU', 'RP2350A, QSPI flash, optional PSRAM, clocks, debug'),
             ('wifi', 'WiFi', 'Raspberry Pi RM2'),
             ('coreio', 'Main board connector', 'Right-angle 2x16 1.27 mm header to the main board')],
}
SHEETS = ALL_SHEETS[BOARD]
_keep = {k for k, _, _ in SHEETS} | ({'root'} if BOARD == 'main' else set())
parts = [p for p in parts if p['sheet'] in _keep]
