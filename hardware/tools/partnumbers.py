#!/usr/bin/env python3
"""Write JLCPCB/LCSC part numbers into the schematics and boards of both projects.

  python3 partnumbers.py sch            # any Python
  <KiCad's python3> partnumbers.py pcb  # needs pcbnew
  python3 partnumbers.py bom            # after every Fabrication Toolkit run: merges BOM lines that share a number

It only adds or updates the hidden "LCSC" and "FT Rotation Offset" fields and the assembly attributes, so it is safe to run on routed boards. Close the
boards in KiCad first. The Fabrication Toolkit plugin reads the "LCSC" field for the "LCSC Part #" column of its BOM.
"""
import csv, os, re, sys

HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# (value, footprint name) -> LCSC number, for the parts JLCPCB assembles.
# JLCPCB silently unticks every line of a number that appears on two BOM lines, and the plugin makes one line per (value,
# footprint, number). So give each line its own number, or run the "bom" step, which C21/C22 and C23 on the core need.
SMD = {
    # core card
    ('RP2350A', 'rpi_rp2350a_vias'): 'C42411118',
    ('3.3uH AOTA-B201610S3R3-101-T', 'abracon_aota-b201610s3r3-101-t'): 'C42411119',
    ('12MHz ABM8-272-T3', 'Crystal_SMD_3225-4Pin_3.2x2.5mm'): 'C20625731',
    ('W25Q128JVSIQ', 'SOIC-8_5.3x5.3mm_P1.27mm'): 'C97521',
    ('APS6404L-3SQR-SN (optional PSRAM)', 'SOIC-8_3.9x4.9mm_P1.27mm'): 'C5333729',
    ('100nF', 'generic_capc1005x50'): 'C1525',         # Samsung CL05B104KO5NNNC
    ('4.7uF', 'generic_capc1005x50'): 'C23733',        # Samsung CL05A475MP5NRNC, 10 V X5R, a JLCPCB basic part
    ('4.7uF', 'generic_capc1005x50_wide'): 'C23733',
    ('33R', 'generic_resc1005x35'): 'C25105',
    ('100nF', 'C_0402_1005Metric'): 'C307331',          # Samsung CL05B104KB54PNC, 50 V
    ('15pF', 'C_0402_1005Metric'): 'C1548',
    ('1k', 'R_0402_1005Metric'): 'C11702',
    ('470R', 'R_0402_1005Metric'): 'C25117',
    ('22uF 6.3V', 'C_0805_2012Metric'): 'C45783',      # Samsung CL21A226MAQNNNE, 25 V
    # both
    ('10k', 'R_0402_1005Metric'): 'C25744',
    ('10uF', 'C_0603_1608Metric'): 'C19702',
    ('100nF', 'C_0603_1608Metric'): 'C14663',
    # main board
    ('W5500', 'LQFP-48_7x7mm_P0.5mm'): 'C32843',
    ('AP63203WU', 'TSOT-23-6'): 'C780769',
    ('4.7uH', 'L_Cenker_CKCS4020'): 'C48427',          # Sunlord SWPA4020S4R7MT; the Cenker part is nearly out of stock
    ('74AHCT1G125', 'SOT-23-5'): 'C7484',              # TI SN74AHCT1G125DBVR
    ('BAT54W', 'SOT-323_SC-70'): 'C7507576',           # Nexperia BAT54W-QF
    ('MB10S', 'TO-269AA'): 'C2488',                    # MB10S-50MIL, a JLCPCB basic part
    ('P6SMB82A (82 V unidirectional TVS)', 'D_SMB'): 'C1973215',   # Littelfuse
    ('25MHz', 'Crystal_SMD_3225-4Pin_3.2x2.5mm'): 'C70593',        # YXC X322525MRB4SI, 18 pF, 10 ppm
    ('microSD push-push (Hirose DM3AT-SF-PEJM5)', 'microSD_HC_Hirose_DM3AT-SF-PEJM5'): 'C114218',
    ('USER', 'SW_SPST_B3U-1000P'): 'C231329',          # Omron B3U-1000P
    ('600R@100MHz', 'L_0603_1608Metric'): 'C1002',
    ('18pF', 'C_0603_1608Metric'): 'C1647',
    ('4.7nF', 'C_0603_1608Metric'): 'C53987',
    ('6.8nF', 'C_0603_1608Metric'): 'C1631',
    ('10nF', 'C_0603_1608Metric'): 'C57112',
    ('22nF', 'C_0603_1608Metric'): 'C21122',
    ('4.7uF', 'C_0603_1608Metric'): 'C19666',
    ('10uF', 'C_0805_2012Metric'): 'C15850',
    ('22uF', 'C_0805_2012Metric'): 'C45783',
    ('10nF 250V', 'C_0805_2012Metric'): 'C106841',     # Yageo CC0805KKX7RYBB103
    ('47uF', 'C_1206_3216Metric'): 'C96123',
    ('49.9R 1%', 'R_0603_1608Metric'): 'C23185',
    ('150R', 'R_0603_1608Metric'): 'C22808',
    ('330R', 'R_0603_1608Metric'): 'C23138',
    ('1k', 'R_0603_1608Metric'): 'C21190',
    ('2.2k', 'R_0603_1608Metric'): 'C4190',
    ('10k', 'R_0603_1608Metric'): 'C25804',
    ('12.4k 1%', 'R_0603_1608Metric'): 'C22865',
    ('20k', 'R_0603_1608Metric'): 'C4184',
    ('100k', 'R_0603_1608Metric'): 'C25803',
    ('39k 1%', 'R_1206_3216Metric'): 'C18008',
    # main board audio
    ('ES8311', 'QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm'): 'C962342',
    ('LP5907MFX-3.3', 'SOT-23-5'): 'C80670',           # TI
    ('TLV9062', 'VSSOP-8_3x3mm_P0.65mm'): 'C398356',   # TI TLV9062IDGKR
    ('470pF', 'C_0402_1005Metric'): 'C106259',         # Yageo CC0402JRNPO9BN471: C0G, because it sits in the audio path
    ('1uF', 'C_0402_1005Metric'): 'C52923',
    ('1uF', 'C_0603_1608Metric'): 'C15849',
    ('4.7k', 'R_0402_1005Metric'): 'C25900',
    ('12k', 'R_0402_1005Metric'): 'C25752',
}
# Extra degrees for the Fabrication Toolkit's placement file ("FT Rotation Offset" field), checked in JLCPCB's placement preview:
# its marker dot, or the leads, must match the silkscreen and pads. L1's direction matters to the RP2350 regulator.
ROTATE = {('slic-wart-core', 'L1'): '180', ('slic-wart', 'D1'): '180', ('slic-wart', 'D4'): '180', ('slic-wart', 'SW3'): '90'}

# Fitted by hand, so left out of the assembly BOM and placement file
BY_HAND = {'slic-wart': ['C1', 'F1', 'J1', 'J2', 'J3', 'J4', 'J8', 'J10', 'PS1', 'RT1', 'RV1', 'U7'],
           'slic-wart-core': ['J10', 'U6']}


def number(ref, value, fp, project, dnp):
    if ref in BY_HAND[project] or dnp:
        return None
    return SMD.get((value, fp.split(':')[-1]))


def set_prop(s, name, value):
    """Set a hidden property on one schematic symbol's text."""
    if '(property "%s" ' % name in s:
        return re.sub(r'(\(property "%s" )"[^"]*"' % name, r'\1"%s"' % value, s)
    at = re.search(r'\n\t\t(\(at [^)]*\))', s)[1]
    new = ('\t\t(property "%s" "%s"\n\t\t\t%s\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n'
           '\t\t\t\t(hide yes)\n\t\t\t)\n\t\t)\n' % (name, value, at))
    i = s.index('\n\t\t(pin "') + 1
    return s[:i] + new + s[i:]


def do_sch(project, path):
    text = open(path, encoding='utf-8').read()
    def fix(m):
        s = m.group(0)
        prop = lambda k: (re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % k, s) or [None, ''])[1]
        ref, fp = prop('Reference'), prop('Footprint')
        if ref.startswith('#') or not fp:
            return s
        if ref in BY_HAND[project]:
            return s.replace('\t\t(in_bom yes)', '\t\t(in_bom no)', 1)
        lcsc = number(ref, prop('Value'), fp, project, '\t\t(dnp yes)' in s)
        if not lcsc:
            print('  no number:', project, ref, prop('Value'))
            return s
        s = set_prop(s, 'LCSC', lcsc)
        if (project, ref) in ROTATE:
            s = set_prop(s, 'FT Rotation Offset', ROTATE[project, ref])
        return s
    out = re.sub(r'(?ms)^\t\(symbol\n\t\t\(lib_id .*?^\t\)\n', fix, text)
    if out != text:
        open(path, 'w', encoding='utf-8').write(out)


def do_pcb(project, path):
    import pcbnew
    b = pcbnew.LoadBoard(path)
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref in BY_HAND[project]:
            f.SetAttributes(f.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
            continue
        if f.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_BOM:
            continue
        lcsc = number(ref, f.GetValue(), f.GetFPID().GetUniStringLibId(), project, f.IsDNP())
        if not lcsc:
            print('  no number:', project, ref, f.GetValue())
            continue
        fields = {'LCSC': lcsc}
        if (project, ref) in ROTATE:
            fields['FT Rotation Offset'] = ROTATE[project, ref]
        for name, value in fields.items():
            f.SetField(name, value)
            fld = next(x for x in f.GetFields() if x.GetName() == name)
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
            fld.SetPosition(f.GetPosition())
    pcbnew.SaveBoard(path, b)


def do_bom(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        head, *rows = csv.reader(f)
    out = {}
    for r in rows:
        key = r[4] or r[0]
        if key in out:
            if out[key][3] != r[3]:
                sys.exit('%s: %s is used for both %s and %s' % (path, key, out[key][3], r[3]))
            out[key][0] += ', ' + r[0]
            out[key][2] = str(int(out[key][2]) + int(r[2]))
            print('  merged', r[0], 'into', out[key][0])
        else:
            out[key] = r
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([head, *out.values()])


for project in BY_HAND:
    d = os.path.join(HW, project)
    if sys.argv[1] == 'bom':
        do_bom(os.path.join(d, 'production', 'bom.csv'))
    elif sys.argv[1] == 'sch':
        for n in sorted(os.listdir(d)):
            if n.endswith('.kicad_sch'):
                do_sch(project, os.path.join(d, n))
    else:
        do_pcb(project, os.path.join(d, project + '.kicad_pcb'))
