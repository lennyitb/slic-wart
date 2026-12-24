# Generates the KiCad 9 schematic (root + one sheet per block) from design.py.
import sys, os, uuid, math, copy, json
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump, find, find1, Sym
from libload import get_symbol, pins as sym_pins, LIBDIR
import design

OUT = sys.argv[1]
PROJECT = design.PROJECT
NS = uuid.UUID('6a1c0f2e-5b7d-4c7e-9a43-51c3a1a0b001')
def U(*k):
    return str(uuid.uuid5(NS, '/'.join(str(x) for x in k)))

ROOT_UUID = U('root') if design.BOARD == 'main' else U('root', design.BOARD)
SHEET_UUID = {s: U('sheet', s) for s, _, _ in design.SHEETS}  # sheet keys are unique across both boards

# Symbols already embedded in the project's sheets. They win over the installed KiCad library, so a newer KiCad
# doesn't redraw parts that this design already uses.
EMBEDDED = {}
for f in sorted(os.listdir(OUT)):
    if f.endswith('.kicad_sch'):
        for s in find(find1(parse(open(f'{OUT}/{f}').read())[0], 'lib_symbols'), 'symbol'):
            EMBEDDED.setdefault(s[1], s)

def lib_symbol(lib_id):
    lib, name = lib_id.split(':')
    if lib_id in EMBEDDED:
        sym = copy.deepcopy(EMBEDDED[lib_id]); sym[1] = name
        return sym
    path = f'{OUT}/slic-wart.kicad_sym' if lib == 'slic-wart' else f'{LIBDIR}/{lib}.kicad_sym'
    return get_symbol(path, name)

G = 1.27
def snap(v):
    return round(round(v / G) * G, 4)

def fmt(v):
    return round(v, 4)

def sym_bbox(sym):
    xs, ys = [], []
    for sub in find(sym, 'symbol'):
        for g in sub[2:]:
            if not isinstance(g, list): continue
            if g[0] == 'rectangle':
                for k in ('start', 'end'):
                    e = find1(g, k); xs.append(float(e[1])); ys.append(float(e[2]))
            if g[0] in ('polyline', 'bezier'):
                for p in find(find1(g, 'pts'), 'xy'):
                    xs.append(float(p[1])); ys.append(float(p[2]))
            if g[0] == 'circle':
                c = find1(g, 'center'); r = float(find1(g, 'radius')[1])
                xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]
    for p in sym_pins(sym):
        xs.append(p['x']); ys.append(p['y'])
    if not xs: return (-1, -1, 1, 1)
    return (min(xs), min(ys), max(xs), max(ys))

OUTDIR = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}   # outward direction in schematic coords (y down)

def label_len(name):
    return len(name) * 1.0 + 3.5

class Sheet:
    def __init__(self, key, title, paper='A3'):
        self.key, self.title, self.paper = key, title, paper
        self.items = []
        self.libs = {}
    def add(self, x):
        self.items.append(x)

pwr_count = [0]
flg_count = [0]

def place_part(sh, part, X, Y, inst_path):
    lib_id = part['lib']
    sym = lib_symbol(lib_id)
    sh.libs[lib_id] = sym
    is_power = lib_id.startswith('power:')
    ref = part['ref']
    if ref == '#FLG':
        flg_count[0] += 1; ref = f'#FLG{flg_count[0]:02d}'
    su = U('sym', part['sheet'], ref)
    props = []
    for p in find(sym, 'property'):
        if p[1] == 'private' or str(p[1]).startswith('ki_'):
            continue
        name = p[1]
        val = p[2]
        if name == 'Reference': val = ref
        elif name == 'Value': val = part['value']
        elif name == 'Footprint': val = part['fp']
        at = find1(p, 'at')
        eff = copy.deepcopy(find1(p, 'effects'))
        if find1(p, 'hide') and eff and not find1(eff, 'hide'):   # KiCad 10 libraries hide the property, not its effects
            eff.append([Sym('hide'), Sym('yes')])
        np = [Sym('property'), name, val, [Sym('at'), fmt(X + float(at[1])), fmt(Y - float(at[2])), float(at[3]) if len(at) > 3 else 0]]
        if eff: np.append(eff)
        props.append(np)
    if part.get('desc'):
        props.append([Sym('property'), 'Notes', part['desc'], [Sym('at'), X, Y, 0], [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('hide'), Sym('yes')]]])
    node = [Sym('symbol'), [Sym('lib_id'), lib_id], [Sym('at'), fmt(X), fmt(Y), 0], [Sym('unit'), 1],
            [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('no') if is_power or ref.startswith('H') or ref.startswith('TP') or ref == 'J6' else Sym('yes')],
            [Sym('on_board'), Sym('no') if is_power else Sym('yes')], [Sym('dnp'), Sym('yes') if part.get('dnp') else Sym('no')],
            [Sym('uuid'), su]] + props
    for p in sym_pins(sym):
        node.append([Sym('pin'), p['num'], [Sym('uuid'), U('pin', su, p['num'])]])
    node.append([Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), inst_path, [Sym('reference'), ref], [Sym('unit'), 1]]]])
    sh.add(node)
    return su, ref

def power_symbol(sh, net, X, Y, outward, inst_path):
    lib_id = design.POWER_NETS[net]
    sym = lib_symbol(lib_id); sh.libs[lib_id] = sym
    pwr_count[0] += 1
    ref = f'#PWR{pwr_count[0]:03d}'
    default = 270 if net == 'GND' else 90           # body direction at rotation 0 (screen angle, CCW, y up)
    want = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[outward]
    rot = (want - default) % 360
    su = U('pwr', sh.key, ref)
    props = []
    for p in find(sym, 'property'):
        name = p[1]; val = ref if name == 'Reference' else p[2]
        eff = copy.deepcopy(find1(p, 'effects'))
        dx, dy = outward
        if name == 'Value':
            at = [Sym('at'), fmt(X + dx * 3.81), fmt(Y + dy * 3.81), 0]
        else:
            at = [Sym('at'), fmt(X), fmt(Y), 0]
        props.append([Sym('property'), name, val, at, eff])
    node = [Sym('symbol'), [Sym('lib_id'), lib_id], [Sym('at'), fmt(X), fmt(Y), rot], [Sym('unit'), 1],
            [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('no')],
            [Sym('uuid'), su]] + props
    node.append([Sym('pin'), '1', [Sym('uuid'), U('pin', su, '1')]])
    node.append([Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), inst_path, [Sym('reference'), ref], [Sym('unit'), 1]]]])
    sh.add(node)

def wire(sh, x1, y1, x2, y2):
    sh.add([Sym('wire'), [Sym('pts'), [Sym('xy'), fmt(x1), fmt(y1)], [Sym('xy'), fmt(x2), fmt(y2)]],
            [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('uuid'), U('w', sh.key, x1, y1, x2, y2)]])

def glabel(sh, net, X, Y, outward):
    ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[outward]
    just = 'left' if ang in (0, 90) else 'right'
    sh.add([Sym('global_label'), net, [Sym('shape'), Sym('bidirectional')], [Sym('at'), fmt(X), fmt(Y), ang],
            [Sym('fields_autoplaced'), Sym('yes')],
            [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), Sym(just)]],
            [Sym('uuid'), U('gl', sh.key, net, X, Y)],
            [Sym('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [Sym('at'), fmt(X), fmt(Y), 0],
             [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('hide'), Sym('yes')]]]])

def noconnect(sh, X, Y):
    sh.add([Sym('no_connect'), [Sym('at'), fmt(X), fmt(Y)], [Sym('uuid'), U('nc', sh.key, X, Y)]])

def part_extent(part):
    """bbox (in schematic coords relative to symbol origin) including stubs and labels."""
    sym = lib_symbol(part['lib'])
    x0, y0, x1, y1 = sym_bbox(sym)
    L, T, Rr, B = x0, -y1, x1, -y0
    for p in sym_pins(sym):
        if p['hidden']: continue
        net = part['pins'].get(p['num'], 'MISSING')
        px, py = p['x'], -p['y']
        dx, dy = OUTDIR[int(p['a']) % 360]
        if net is None or p['type'] == 'no_connect':
            ext = 1
        elif net in design.POWER_NETS:
            ext = 2.54 + 6
        else:
            ext = 2.54 + label_len(net)
        ex, ey = px + dx * ext, py + dy * ext
        L, Rr, T, B = min(L, ex - (1.5 if dx == 0 else 0)), max(Rr, ex + (1.5 if dx == 0 else 0)), min(T, ey), max(B, ey)
    return L - 2.54, T - 5.08, Rr + 2.54, B + 5.08

def draw_part(sh, part, X, Y, inst_path):
    su, ref = place_part(sh, part, X, Y, inst_path)
    sym = lib_symbol(part['lib'])
    seen = set()
    for p in sym_pins(sym):
        num = p['num']
        if p['hidden']:
            continue
        px, py = X + p['x'], Y - p['y']
        if num not in part['pins']:
            if p['type'] == 'no_connect':
                continue
            raise SystemExit(f'{part["ref"]} pin {num} ({p["name"]}) not assigned')
        seen.add(num)
        net = part['pins'][num]
        dx, dy = OUTDIR[int(p['a']) % 360]
        if net is None:
            noconnect(sh, px, py); continue
        if net in design.POWER_NETS:
            ex, ey = px + dx * 2.54, py + dy * 2.54
            wire(sh, px, py, ex, ey)
            power_symbol(sh, net, ex, ey, (dx, dy), inst_path)
        else:
            ex, ey = px + dx * 2.54, py + dy * 2.54
            wire(sh, px, py, ex, ey)
            glabel(sh, net, ex, ey, (dx, dy))
    missing = set(part['pins']) - seen
    hidden = {p['num'] for p in sym_pins(sym) if p['hidden']}
    bad = missing - hidden
    if bad:
        raise SystemExit(f'{part["ref"]}: pins {bad} assigned but not on symbol')

PAPER = {'A3': (420, 297), 'A2': (594, 420), 'A4': (297, 210)}

def layout_sheet(sh, plist, inst_path):
    # shelf packing, large parts first
    ext = [(p, part_extent(p)) for p in plist]
    ext.sort(key=lambda t: -(t[1][3] - t[1][1]) * (t[1][2] - t[1][0]))
    for paper in ('A3', 'A2', 'A1'):
        if paper == 'A1': W, H = 841, 594
        else: W, H = PAPER[paper]
        x, y, rowh = 20, 25, 0
        placed = []
        ok = True
        for p, (L, T, R, B) in ext:
            w, h = R - L, B - T
            if x + w > W - 15:
                x, y, rowh = 20, y + rowh + 2, 0
            if y + h > H - 40:
                ok = False; break
            placed.append((p, snap(x - L), snap(y - T)))
            x += w + 2; rowh = max(rowh, h)
        if ok: break
    sh.paper = paper
    for p, X, Y in placed:
        draw_part(sh, p, X, Y, inst_path)

def write_sheet(sh, path, page, title, comment):
    lib_syms = []
    for lib_id, sym in sorted(sh.libs.items()):
        s = copy.deepcopy(sym); s[1] = lib_id
        lib_syms.append(s)
    doc = [Sym('kicad_sch'), [Sym('version'), 20250114], [Sym('generator'), 'eeschema'], [Sym('generator_version'), '9.0'],
           [Sym('uuid'), ROOT_UUID if sh.key == 'root' else SHEET_UUID[sh.key]], [Sym('paper'), sh.paper],
           [Sym('title_block'), [Sym('title'), title], [Sym('date'), '2026-12-20'], [Sym('rev'), 'A'],
            [Sym('company'), 'slic-wart'], [Sym('comment'), 1, comment]],
           [Sym('lib_symbols')] + lib_syms] + sh.items
    if sh.key == 'root':
        doc.append([Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]])
    doc.append([Sym('embedded_fonts'), Sym('no')])
    open(path, 'w').write(dump(doc) + '\n')

def main():
    by_sheet = {}
    for p in design.parts:
        by_sheet.setdefault(p['sheet'], []).append(p)
    # sub-sheets
    for i, (key, title, comment) in enumerate(design.SHEETS):
        sh = Sheet(key, title)
        layout_sheet(sh, by_sheet[key], f'/{ROOT_UUID}/{SHEET_UUID[key]}')
        write_sheet(sh, f'{OUT}/{key}.kicad_sch', i + 2, f'slic-wart rev A: {title}', comment)
    # root
    root = Sheet('root', PROJECT)
    x = 30
    for i, (key, title, comment) in enumerate(design.SHEETS):
        su = SHEET_UUID[key]
        w, h = 60, 25
        X, Y = 25.4 + (i % 3) * 76.2, 50.8 + (i // 3) * 50.8
        root.add([Sym('sheet'), [Sym('at'), X, Y], [Sym('size'), w, h], [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')],
                  [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('no')], [Sym('fields_autoplaced'), Sym('yes')],
                  [Sym('stroke'), [Sym('width'), 0.1524], [Sym('type'), Sym('solid')]], [Sym('fill'), [Sym('color'), 0, 0, 0, 0.0]],
                  [Sym('uuid'), su],
                  [Sym('property'), 'Sheetname', title, [Sym('at'), X, fmt(Y - 0.7116), 0],
                   [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), Sym('left'), Sym('bottom')]]],
                  [Sym('property'), 'Sheetfile', f'{key}.kicad_sch', [Sym('at'), X, fmt(Y + h + 0.5884), 0],
                   [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), Sym('left'), Sym('top')]]],
                  [Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), f'/{ROOT_UUID}', [Sym('page'), str(i + 2)]]]]])
        root.add([Sym('text'), comment, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), X, fmt(Y + h + 5.08), 0],
                  [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), Sym('left')]],
                  [Sym('uuid'), U('txt', key)]])
    for j, p in enumerate(by_sheet.get('root', [])):
        place_part(root, p, 30 + j * 15.24, 177.8, f'/{ROOT_UUID}')
    if design.BOARD == 'main':
        notes = ('Rev A notes:\n'
                 '- Board outline, the four PCB-boss mounting holes and the two prong-tab slots are measured from the Polycase PM2414T02XWT STEP and locked in the layout.\n'
                 '- Mains side (J1, J2, F1, RV1, PS1 input) keeps 6 mm from all low-voltage copper (custom DRC rule).\n'
                 '- The RP2350, flash, PSRAM and RM2 live on the core card (project slic-wart-core), which stands up on the top side and plugs in at J10.\n'
                 '- W5500 uses SPI0 on GPIO16-21, as on the WIZnet W5500-EVB-Pico2. microSD uses SPI1 on GPIO10-12 with chip select on GPIO15.\n'
                 '- The ES8311 audio codec uses GPIO7, 13, 14 and 22 (I2S via PIO) and GPIO26/27 (I2C1). J10 names on the core card still say SD_D1, SD_D2, SD_DET, AUDIO_PWM, AUDIO_IN, VSENSE_5V.')
    else:
        notes = ('Core card notes:\n'
                 '- 4-layer card that stands on edge on the main board top side; J10 is a right-angle 2x16 1.27 mm header whose tails solder into the main board.\n'
                 '- RM2 uses the Pico 2 W pins (GPIO23/24/25/29) so the SDK cyw43 driver works unchanged. Its antenna is at the card top edge.\n'
                 '- J10 pinout matches the main board J10 exactly (design.py J10_PINS).')
    root.add([Sym('text'), notes, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), 25.4, 215.9, 0],
              [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), Sym('left')]],
              [Sym('uuid'), U('txt', 'notes')]])
    write_sheet(root, f'{OUT}/{PROJECT}.kicad_sch', 1, 'slic-wart rev A' if design.BOARD == 'main' else 'slic-wart core card rev A',
                'Wall wart with a phone company inside')
    # record symbol uuids for pcbgen
    mapping = {}
    for p in design.parts:
        if p['lib'].startswith('power:'): continue
        sheet = p['sheet']
        su = U('sym', sheet, p['ref'])
        path = f'/{su}' if sheet == 'root' else f'/{SHEET_UUID[sheet]}/{su}'
        mapping[p['ref']] = dict(path=path, sheet=sheet, sheetfile=(f'{sheet}.kicad_sch' if sheet != 'root' else f'{PROJECT}.kicad_sch'),
                                 sheetname=(dict((k, t) for k, t, _ in design.SHEETS).get(sheet, '')))
    json.dump(dict(root=ROOT_UUID, sheets=SHEET_UUID, parts=mapping), open(f'{OUT}/gen_paths.json', 'w'), indent=1)

main()
