# Writes the project's own symbol and footprint libraries.
import os

def pin(typ, x, y, ang, name, num, hide=False, length=2.54):
    h = ' (hide yes)' if hide else ''
    return (f'\t\t\t(pin {typ} line (at {x} {y} {ang}) (length {length}){h}\n'
            f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
            f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27))))\n\t\t\t)\n')

def symbol(name, ref, value, fp, ds, desc, w, h, pins):
    s = f'\t(symbol "{name}"\n\t\t(pin_names (offset 1.016))\n\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
    s += f'\t\t(property "Reference" "{ref}" (at {-w} {h + 1.27} 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
    s += f'\t\t(property "Value" "{value}" (at {-w} {-h - 1.27} 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
    s += f'\t\t(property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
    s += f'\t\t(property "Datasheet" "{ds}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
    s += f'\t\t(property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
    s += f'\t\t(symbol "{name}_0_1"\n\t\t\t(rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))\n\t\t)\n'
    s += f'\t\t(symbol "{name}_1_1"\n' + ''.join(pins) + '\t\t)\n\t\t(embedded_fonts no)\n\t)\n'
    return s

def write_symbols(path):
    ag = [
        pin('bidirectional', -12.7, 7.62, 0, 'RING', '1'),
        pin('bidirectional', -12.7, 5.08, 0, 'TIP', '2'),
        pin('input', 12.7, 7.62, 180, 'F/R', '3'),
        pin('input', 12.7, 5.08, 180, 'RM', '4'),
        pin('output', 12.7, 2.54, 180, 'SHK', '5'),
        pin('input', 12.7, -2.54, 180, 'PD', '14'),
        pin('input', 12.7, -5.08, 180, 'VIN', '9'),
        pin('output', 12.7, -7.62, 180, 'VOUT', '10'),
        pin('power_in', 0, 12.7, 270, 'VPWR', '13'),
        pin('power_in', 0, -12.7, 90, 'GNDPWR', '12'),
        pin('no_connect', -10.16, -2.54, 0, 'NC', '6', hide=True, length=0),
        pin('no_connect', -10.16, -5.08, 0, 'NC', '7', hide=True, length=0),
        pin('no_connect', -10.16, -7.62, 0, 'NC', '8', hide=True, length=0),
        pin('no_connect', -10.16, 0, 0, 'NC', '11', hide=True, length=0),
    ]
    rm = [
        pin('input', -12.7, 7.62, 0, 'SCLK', '3'),
        pin('input', -12.7, 5.08, 0, 'DATA_IN', '5'),
        pin('output', -12.7, 2.54, 0, 'DATA_OUT', '6'),
        pin('input', -12.7, 0, 0, 'CS', '9'),
        pin('output', -12.7, -2.54, 0, 'nIRQ', '10'),
        pin('input', -12.7, -5.08, 0, 'WL_ON', '12'),
        pin('input', -12.7, -7.62, 0, 'BT_ON', '13'),
        pin('bidirectional', 12.7, 5.08, 180, 'GPIO0', '8'),
        pin('bidirectional', 12.7, 2.54, 180, 'GPIO1', '18'),
        pin('bidirectional', 12.7, 0, 180, 'GPIO2', '17'),
        pin('no_connect', 12.7, -2.54, 180, 'NC', '2'),
        pin('no_connect', 12.7, -5.08, 180, 'NC', '19'),
        pin('no_connect', 12.7, -7.62, 180, 'NC', '20'),
        pin('power_in', -2.54, 12.7, 270, 'VIN', '16'),
        pin('power_in', 2.54, 12.7, 270, 'VDDIO', '14'),
        pin('power_in', 0, -12.7, 90, 'GND', '1'),
    ] + [pin('passive', 0, -12.7, 90, 'GND', n, hide=True) for n in ['4', '7', '11', '15', '21']]
    es = [
        pin('input', -12.7, 10.16, 0, 'SCLK', '6'),
        pin('bidirectional', -12.7, 7.62, 0, 'LRCK', '8'),
        pin('input', -12.7, 5.08, 0, 'DSDIN', '9'),
        pin('output', -12.7, 2.54, 0, 'ASDOUT', '7'),
        pin('input', -12.7, 0, 0, 'MCLK', '2'),
        pin('input', -12.7, -5.08, 0, 'CCLK', '1'),
        pin('bidirectional', -12.7, -7.62, 0, 'CDATA', '19'),
        pin('input', -12.7, -10.16, 0, 'CE', '20'),
        pin('output', 12.7, 10.16, 180, 'OUTP', '12'),
        pin('output', 12.7, 7.62, 180, 'OUTN', '13'),
        pin('input', 12.7, 2.54, 180, 'MIC1P', '18'),
        pin('input', 12.7, 0, 180, 'MIC1N', '17'),
        pin('passive', 12.7, -5.08, 180, 'DACVREF', '14'),
        pin('passive', 12.7, -7.62, 180, 'ADCVREF', '15'),
        pin('passive', 12.7, -10.16, 180, 'VMID', '16'),
        pin('power_in', -5.08, 15.24, 270, 'PVDD', '3'),
        pin('power_in', 0, 15.24, 270, 'DVDD', '4'),
        pin('power_in', 5.08, 15.24, 270, 'AVDD', '11'),
        pin('power_in', -5.08, -15.24, 90, 'DGND', '5'),
        pin('power_in', 0, -15.24, 90, 'AGND', '10'),
        pin('passive', 5.08, -15.24, 90, 'EP', '21'),
    ]
    op = [
        pin('input', -12.7, 5.08, 0, 'A+', '3'),
        pin('input', -12.7, 2.54, 0, 'A-', '2'),
        pin('output', 12.7, 5.08, 180, 'A OUT', '1'),
        pin('input', -12.7, -2.54, 0, 'B+', '5'),
        pin('input', -12.7, -5.08, 0, 'B-', '6'),
        pin('output', 12.7, -5.08, 180, 'B OUT', '7'),
        pin('power_in', 0, 10.16, 270, 'V+', '8'),
        pin('power_in', 0, -10.16, 90, 'V-', '4'),
    ]
    out = '(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "slic-wart-gen")\n\t(generator_version "9.0")\n'
    out += symbol('Ag1171', 'U', 'Ag1171', 'slic-wart:Silvertel_Ag1171_SIL14',
                  'https://silvertel.com/images/datasheets/Ag1171-datasheet-Low-cost-ringing-SLIC-with-single-supply.pdf',
                  'Silvertel Ag1171 SLIC module, 3.3-5 V single supply, ringing generator, 14-pin SIL', 10.16, 10.16, ag)
    out += symbol('RM2', 'U', 'RM2', 'slic-wart:RPi_RM2', 'https://datasheets.raspberrypi.com/rm2/rm2-datasheet.pdf',
                  'Raspberry Pi Radio Module 2 (CYW43439 WiFi + BT), 21-pad castellated', 10.16, 10.16, rm)
    out += symbol('ES8311', 'U', 'ES8311', 'Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm',
                  'https://www.lcsc.com/datasheet/C962342.pdf',
                  'Everest ES8311 mono 24-bit audio codec, I2S and I2C, QFN-20', 10.16, 12.7, es)
    out += symbol('TLV9062_Dual', 'U', 'TLV9062', 'Package_SO:VSSOP-8_3x3mm_P0.65mm', 'https://www.ti.com/lit/ds/symlink/tlv9062.pdf',
                  'TI TLV9062 dual 10 MHz rail-to-rail op-amp, both halves in one box, VSSOP-8', 10.16, 7.62, op)
    out += ')\n'
    open(path, 'w').write(out)

def fp_header(name, desc, smd=False):
    attr = '(attr smd)' if smd else '(attr through_hole)'
    return (f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "slic-wart-gen")\n\t(generator_version "9.0")\n\t(layer "F.Cu")\n'
            f'\t(descr "{desc}")\n\t(property "Reference" "REF**" (at 0 -1 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            f'\t(property "Value" "{name}" (at 0 1 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n\t{attr}\n')

def rect(layer, x1, y1, x2, y2, w=0.1):
    return f'\t(fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n'

def write_footprints(d):
    os.makedirs(d, exist_ok=True)
    # PM2414 blade tab: 6.3 x 0.71 mm brass tab, slot 6.8 x 1.2 mm, plated, long axis along X.
    s = fp_header('PM2414_Blade_Tab', 'Polycase PM2414 2-prong blade solder tab: 6.3 x 0.71 mm brass tab through a plated 6.8 x 1.2 mm slot. Tab sticks out ~4 mm on the component side; solder both sides.')
    s += '\t(pad "1" thru_hole oval (at 0 0) (size 9.4 3.4) (drill oval 6.8 1.2) (layers "*.Cu" "*.Mask") (remove_unused_layers no))\n'
    s += rect('F.Fab', -3.15, -0.355, 3.15, 0.355)
    s += rect('F.CrtYd', -5.0, -2.0, 5.0, 2.0, 0.05)
    s += rect('F.SilkS', -5.0, -2.0, 5.0, 2.0, 0.12)
    s += '\t(fp_text user "MAINS" (at 0 -2.8 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
    s += ')\n'
    open(f'{d}/PM2414_Blade_Tab.kicad_mod', 'w').write(s)

    # Ag1171: 14-pin SIL, pins 1-7 and 8-14 at 2.54 mm, 12.7 mm gap between pin 7 and pin 8, body 61 x 6.5 mm.
    s = fp_header('Silvertel_Ag1171_SIL14', 'Silvertel Ag1171 SLIC, 14-pin SIL, 2.54 mm pitch with a 12.7 mm gap between pins 7 and 8, body 61 x 6.5 x 12 mm, hole 1.1 mm')
    xs = [i * 2.54 for i in range(7)] + [6 * 2.54 + 12.7 + i * 2.54 for i in range(7)]
    for i, x in enumerate(xs):
        shape = 'rect' if i == 0 else 'circle'
        s += f'\t(pad "{i + 1}" thru_hole {shape} (at {x:.3f} 0) (size 1.8 1.8) (drill 1.1) (layers "*.Cu" "*.Mask") (remove_unused_layers no))\n'
    span = xs[-1]; c = span / 2
    s += rect('F.Fab', c - 30.5, -3.25, c + 30.5, 3.25)
    s += rect('F.SilkS', c - 30.62, -3.37, c + 30.62, 3.37, 0.12)
    s += rect('F.CrtYd', c - 30.75, -3.5, c + 30.75, 3.5, 0.05)
    s += f'\t(fp_text user "Ag1171 (12 mm tall)" (at {c:.3f} 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
    s += ')\n'
    open(f'{d}/Silvertel_Ag1171_SIL14.kicad_mod', 'w').write(s)

    # RM2: 14.5 x 16.5 mm, origin at module center, antenna at -Y. Pads 2.0 x 1.0 mm, 1.5 mm pitch, 0.5 mm outside the edge.
    s = fp_header('RPi_RM2', 'Raspberry Pi Radio Module 2, 21 castellated pads, 1.5 mm pitch, 14.5 x 16.5 mm, antenna end at -Y with 35.5 x 18.5 mm RF keep-out (datasheet fig. 6)', smd=True)
    W, H = 14.5, 16.5
    left, right, top, bot = -W / 2, W / 2, -H / 2, H / 2
    side_y = [bot - 1.8 - 1.5 * k for k in range(7)]  # pin 7 lowest
    for k in range(7):     # pins 1..7 left, top to bottom
        y = side_y[6 - k]
        s += f'\t(pad "{k + 1}" smd rect (at {left + 0.5:.3f} {y:.3f}) (size 2.0 1.0) (layers "F.Cu" "F.Paste" "F.Mask"))\n'
    for k in range(7):     # pins 8..14 bottom, left to right
        x = left + 2.75 + 1.5 * k
        s += f'\t(pad "{k + 8}" smd rect (at {x:.3f} {bot - 0.5:.3f}) (size 1.0 2.0) (layers "F.Cu" "F.Paste" "F.Mask"))\n'
    for k in range(7):     # pins 15..21 right, bottom to top
        y = side_y[k]
        s += f'\t(pad "{k + 15}" smd rect (at {right - 0.5:.3f} {y:.3f}) (size 2.0 1.0) (layers "F.Cu" "F.Paste" "F.Mask"))\n'
    s += rect('F.Fab', left, top, right, bot)
    s += rect('F.SilkS', left - 0.12, top - 0.12, right + 0.12, bot + 0.12, 0.12)
    s += rect('F.CrtYd', left - 0.75, top - 0.25, right + 0.75, bot + 0.75, 0.05)
    s += f'\t(fp_text user "ANTENNA" (at 0 {top + 2.5:.3f} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
    kb = bot - 11.5; kt = bot - 30.0
    s += ('\t(zone (net 0) (net_name "") (layers "*.Cu") (name "RM2 RF keep-out") (hatch edge 0.5)\n'
          '\t\t(connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no)\n'
          '\t\t(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))\n'
          '\t\t(placement (enabled no) (sheetname ""))\n'
          '\t\t(fill (thermal_gap 0.5) (thermal_bridge_width 0.5))\n'
          f'\t\t(polygon (pts (xy -17.75 {kb:.3f}) (xy 17.75 {kb:.3f}) (xy 17.75 {kt:.3f}) (xy -17.75 {kt:.3f})))\n\t)\n')
    s += ')\n'
    open(f'{d}/RPi_RM2.kicad_mod', 'w').write(s)

def write_boss_hole(d):
    s = fp_header('PM2414_Boss_Hole', 'Polycase PM2414 PCB boss: 3.2 mm NPTH for a #4 thread-forming screw into the 2.28 mm boss pilot. Boss is 4.8 mm across at the board; screw head keep-out 6 mm.')
    s = s.replace('(attr through_hole)', '(attr exclude_from_pos_files exclude_from_bom)')
    s += '\t(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask"))\n'
    s += '\t(fp_circle (center 0 0) (end 3.0 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    s += '\t(fp_circle (center 0 0) (end 3.0 0) (stroke (width 0.05) (type solid)) (fill no) (layer "B.CrtYd"))\n'
    s += '\t(fp_circle (center 0 0) (end 2.75 0) (stroke (width 0.12) (type solid)) (fill no) (layer "F.SilkS"))\n'
    s += '\t(fp_circle (center 0 0) (end 2.4 0) (stroke (width 0.1) (type solid)) (fill no) (layer "B.Fab"))\n'
    s += ')\n'
    open(f'{d}/PM2414_Boss_Hole.kicad_mod', 'w').write(s)

if __name__ == '__main__':
    import sys
    write_symbols(sys.argv[1] + '/slic-wart.kicad_sym')
    write_footprints(sys.argv[1] + '/slic-wart.pretty')
    write_boss_hole(sys.argv[1] + '/slic-wart.pretty')
