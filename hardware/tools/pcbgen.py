# Builds slic-wart.kicad_pcb: locked outline/holes/prong tabs, every footprint placed, RP2350 power pre-routed.
# Run with the system python that has pcbnew:  /usr/bin/python3 pcbgen.py <project dir>
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import design
from libload import get_symbol, pins as sym_pins, LIBDIR

PRJ = sys.argv[1]
PCB = f'{PRJ}/slic-wart.kicad_pcb'
paths = json.load(open(f'{PRJ}/../gen_paths.json'))

MM = pcbnew.FromMM
OX, OY = 150.0, 100.0           # board center in KiCad coordinates
def P(x, z):                    # case coordinates (x along length, z across, +z up on screen) -> KiCad point
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY - z))
def K(x, z):
    return (OX + x, OY - z)

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.SetBoardThickness(MM(1.6))

# ---------- nets ----------
def symbol_for(lib_id):
    lib, name = lib_id.split(':')
    path = f'{PRJ}/slic-wart.kicad_sym' if lib == 'slic-wart' else f'{LIBDIR}/{lib}.kicad_sym'
    return get_symbol(path, name)

def full_pin_nets(part):
    """Map every symbol pin number to a net, giving hidden stacked pins the net of the visible pin at the same spot."""
    sym = symbol_for(part['lib'])
    pl = sym_pins(sym)
    at = {}
    for p in pl:
        if not p['hidden'] and p['num'] in part['pins']:
            at[(p['x'], p['y'])] = part['pins'][p['num']]
    out = {}
    for p in pl:
        if p['num'] in part['pins']:
            out[p['num']] = part['pins'][p['num']]
        elif p['hidden'] and p['type'] != 'no_connect' and (p['x'], p['y']) in at:
            out[p['num']] = at[(p['x'], p['y'])]
    return out

netnames = set()
pinnets = {}
for part in design.parts:
    if part['lib'].startswith('power:'):
        continue
    m = full_pin_nets(part)
    pinnets[part['ref']] = m
    netnames |= {n for n in m.values() if n}
nets = {}
for n in sorted(netnames):
    ni = pcbnew.NETINFO_ITEM(board, n)
    board.Add(ni)
    nets[n] = ni

# ---------- footprints ----------
def load_fp(fpid):
    lib, name = fpid.split(':')
    path = f'{PRJ}/slic-wart.pretty' if lib == 'slic-wart' else f'/usr/share/kicad/footprints/{lib}.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit(f'footprint {fpid} not found')
    fp.SetFPIDAsString(fpid)
    return fp

fps = {}
for part in design.parts:
    if part['lib'].startswith('power:') or not part['fp']:
        continue
    fp = load_fp(part['fp'])
    ref = part['ref']
    fp.SetReference(ref)
    fp.SetValue(part['value'])
    info = paths['parts'][ref]
    fp.SetPath(pcbnew.KIID_PATH(info['path']))
    fp.SetSheetfile(info['sheetfile'])
    fp.SetSheetname(info['sheetname'])
    if part.get('dnp'):
        fp.SetDNP(True)
    m = pinnets[ref]
    pinname = {pp['num']: pp['name'] for pp in sym_pins(symbol_for(part['lib']))}
    for pad in fp.Pads():
        num = pad.GetNumber()
        n = m.get(num)
        if n:
            pad.SetNet(nets[n])
        elif num in pinname:
            nm = pinname[num]
            un = f'unconnected-({ref}-{nm}-Pad{num})' if nm and nm != '~' else f'unconnected-({ref}-Pad{num})'
            if un not in nets:
                ni = pcbnew.NETINFO_ITEM(board, un); board.Add(ni); nets[un] = ni
            pad.SetNet(nets[un])
    board.Add(fp)
    fps[ref] = fp

def place(ref, x, z, rot=0, side='F', lock=False):
    fp = fps[ref]
    fp.SetPosition(P(x, z))
    if side == 'B' and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    if lock:
        fp.SetLocked(True)

# ---------- board outline (from PM2414T02XWT STEP; inner walls at +-48.65 x +-24.85 at the board plane) ----------
BX, BZ = 48.0, 24.3
SCREW = [(sx * 44.2, sz * 20.26) for sx in (1, -1) for sz in (1, -1)]   # case-closing screw bosses, r 3.76 at board plane
NOTCH_R = 4.3
def edge_line(a, b):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLocked(True)
    board.Add(s)
def edge_arc(c, a, b):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    # concave notch: arc around the screw boss, from a to b passing through the point nearest the board center
    ang_a = math.atan2(a[1] - c[1], a[0] - c[0]); ang_b = math.atan2(b[1] - c[1], b[0] - c[0])
    mid_dir = math.atan2(-c[1], -c[0])
    m = (c[0] + NOTCH_R * math.cos(mid_dir), c[1] + NOTCH_R * math.sin(mid_dir))
    s.SetArcGeometry(P(*a), P(*m), P(*b)); s.SetLocked(True)
    board.Add(s)
dz = math.sqrt(NOTCH_R ** 2 - (BX - 44.2) ** 2)
dx = math.sqrt(NOTCH_R ** 2 - (BZ - 20.26) ** 2)
corners = []
# walk the outline counter-clockwise in case coords starting at the right edge
pts = [((BX, -(20.26 - dz)), (BX, 20.26 - dz)),       # right edge
       ((44.2 - dx, BZ), (-(44.2 - dx), BZ)),         # top edge
       ((-BX, 20.26 - dz), (-BX, -(20.26 - dz))),     # left edge
       ((-(44.2 - dx), -BZ), (44.2 - dx, -BZ))]       # bottom edge
for a, b in pts:
    edge_line(a, b)
edge_arc((44.2, 20.26), (BX, 20.26 - dz), (44.2 - dx, BZ))
edge_arc((-44.2, 20.26), (-(44.2 - dx), BZ), (-BX, 20.26 - dz))
edge_arc((-44.2, -20.26), (-BX, -(20.26 - dz)), (-(44.2 - dx), -BZ))
edge_arc((44.2, -20.26), (44.2 - dx, -BZ), (BX, -(20.26 - dz)))

# ---------- locked mechanical: PCB-boss holes and prong tabs ----------
for ref, (x, z) in zip(['H1', 'H2', 'H3', 'H4'], [(36.58, 20.26), (-36.58, 20.26), (-36.58, -20.26), (36.58, -20.26)]):
    place(ref, x, z, lock=True)
place('J1', 40.64, 5.895, lock=True)    # tab centers measured from the STEP
place('J2', 40.64, -5.895, lock=True)

# ---------- top side (component side, faces the case floor, ~25 mm of height) ----------
HLK_X0 = 25.5    # AC pins x
place('PS1', HLK_X0, -3.9, 180)               # origin = pin 1; body spans x -20.8..29.3, z +-15.5
place('F1', 32.6, 0.0, 90)                    # Schurter UMT250 SMD fuse between the module and the blades
place('RV1', 39.1, -0.65, 0)                  # MOV between the blades, leads along x
place('U7', -23.59, 20.75, 0)                 # Ag1171, pin 1 toward the jacks; body x -32.5..28.5
place('J3', -30.83, -2.75, 270)               # RJ45 MagJack, mouth at the left edge, between the PCB bosses
place('J4', -31.28, 12.89, 270)               # RJ11 (6P4C), mouth at the left edge
place('SW3', -23.3, 9.0, 90)                  # USER button, top side in the gap between the jacks and the HLK
place('C1', 16.5, -19.9, 0)                   # 470 uF bulk on +5V (outside the RM2 keep-out)

# ---------- back side (faces the plug face, ~5.5 mm of height; low voltage only, x < 19.5) ----------
B = 'B'
place('U1', 6.5, 2.0, 90, B)                   # RP2350A
place('U6', -6.0, -15.95, 0, B)             # RM2, antenna to the bottom edge
place('U4', -21.5, -3.0, 0, B)                # W5500
place('U2', 16.2, -4.2, 90, B)                 # QSPI flash
place('U3', 16.2, -13.0, 90, B)                # PSRAM (optional)
place('Y1', 6.5, -6.8, 0, B)                  # 12 MHz
place('Y2', -21.5, -10.5, 0, B)               # 25 MHz
place('J7', -8.5, 0.3, 90, B)                 # microSD (inside the case; open the lid to swap cards)
place('U5', -11.5, 13.0, 0, B)                # 3.3 V buck
place('L2', -5.5, 13.0, 0, B)
place('J6', 6.0, -12.0, 0, B)                 # Tag-Connect SWD
place('U8', 2.5, 15.5, 0, B)
place('U9', 7.5, 15.5, 0, B)
place('D4', 12.0, 15.5, 0, B)

# ---------- automatic placement of the small parts on the back ----------
GRID = 0.25
NX, NZ = int(98 / GRID), int(51 / GRID)
occ = bytearray(NX * NZ)
def mark_rect(x0, z0, x1, z1):
    i0, i1 = max(0, int((x0 + 49) / GRID)), min(NX - 1, int((x1 + 49) / GRID) + 1)
    j0, j1 = max(0, int((z0 + 25.5) / GRID)), min(NZ - 1, int((z1 + 25.5) / GRID) + 1)
    for j in range(j0, j1 + 1):
        row = j * NX
        for i in range(i0, i1 + 1):
            occ[row + i] = 1
def free_rect(x0, z0, x1, z1):
    i0, i1 = int((x0 + 49) / GRID), int((x1 + 49) / GRID) + 1
    j0, j1 = int((z0 + 25.5) / GRID), int((z1 + 25.5) / GRID) + 1
    if i0 < 0 or j0 < 0 or i1 >= NX or j1 >= NZ: return False
    for j in range(j0, j1 + 1):
        row = j * NX
        if any(occ[row + i0:row + i1 + 1]): return False
    return True
def kbox_to_case(bb, infl=0.0):
    x0 = pcbnew.ToMM(bb.GetLeft()) - OX; x1 = pcbnew.ToMM(bb.GetRight()) - OX
    z0 = OY - pcbnew.ToMM(bb.GetBottom()); z1 = OY - pcbnew.ToMM(bb.GetTop())
    return x0 - infl, z0 - infl, x1 + infl, z1 + infl
def fp_box(fp):
    lay = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    cy = fp.GetCourtyard(lay)
    if cy.OutlineCount():
        return kbox_to_case(cy.BBox())
    return kbox_to_case(fp.GetBoundingBox(False))
def mark_fixed():
    # board margin, notches, mains half
    mark_rect(-49, -25.5, -BX + 0.4, 25.5); mark_rect(BX - 0.4, -25.5, 49, 25.5)
    mark_rect(-49, -25.5, 49, -BZ + 0.4); mark_rect(-49, BZ - 0.4, 49, 25.5)
    for (sx_, sz_) in SCREW:
        mark_rect(sx_ - 4.8, sz_ - 4.8, sx_ + 4.8, sz_ + 4.8)
    mark_rect(19.5, -25.5, 49, 25.5)
    # RM2 RF keep-out strip (no copper)
    mark_rect(-23.75, -25.5, 11.75, -19.3)
    for ref, fp in fps.items():
        if fp.IsFlipped():
            mark_rect(*fp_box(fp))
        elif ref.startswith('H'):          # boss holes keep the back side clear too
            mark_rect(*kbox_to_case(fp.GetCourtyard(pcbnew.B_CrtYd).BBox()))
        for pad in fp.Pads():
            if pad.HasHole():
                mark_rect(*kbox_to_case(pad.GetBoundingBox(), 0.35))
mark_fixed()

def autoplace(ref, tx, tz, rot=0):
    fp = fps[ref]
    place(ref, tx, tz, rot, B)
    x0, z0, x1, z1 = fp_box(fp)
    w, h = x1 - x0, z1 - z0
    ox, oz = tx - x0, tz - z0        # offset from box corner to origin
    best = None
    for r in range(0, 200):
        rr = r * GRID
        cand = []
        steps = max(1, int(8 * rr / GRID)) if rr else 1
        for k in range(steps):
            a = 2 * math.pi * k / steps
            cand.append((tx + rr * math.cos(a), tz + rr * math.sin(a)))
        for (cxx, czz) in cand:
            bx0, bz0 = cxx - ox, czz - oz
            if free_rect(bx0 - 0.1, bz0 - 0.1, bx0 + w + 0.1, bz0 + h + 0.1):
                best = (cxx, czz); break
        if best: break
    if not best:
        print('NO ROOM for', ref); return
    place(ref, best[0], best[1], rot, B)
    mark_rect(*fp_box(fp))

# ---------- RP2350 power: decoupling, regulator, and their routing ----------
U1 = fps['U1']
def padpos(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            v = p.GetPosition(); return (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
    raise KeyError(num)
cx, cy = (pcbnew.ToMM(U1.GetPosition().x), pcbnew.ToMM(U1.GetPosition().y))
def outward(num):
    x, y = padpos(U1, num)
    dx, dy = x - cx, y - cy
    if abs(dx) > abs(dy):
        return (1 if dx > 0 else -1, 0)
    return (0, 1 if dy > 0 else -1)
def kpos(fp, x, y, rot):
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    if not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)

tracks = []
def track(a, b, net, w=0.25, layer=pcbnew.B_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); t.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
    t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(nets[net])
    board.Add(t); tracks.append(t)
def via(p, net, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(MM(p[0]), MM(p[1]))); v.SetWidth(MM(d)); v.SetDrill(MM(drill))
    v.SetNet(nets[net]); board.Add(v)

def orient_pad1_toward(fp, base_rot, target):
    """Rotate a 2-pad part by base_rot or base_rot+180 so pad 1 is the one nearer `target`."""
    fp.SetOrientationDegrees(base_rot)
    p1, p2 = padpos(fp, '1'), padpos(fp, '2')
    if (p1[0] - target[0]) ** 2 + (p1[1] - target[1]) ** 2 > (p2[0] - target[0]) ** 2 + (p2[1] - target[1]) ** 2:
        fp.SetOrientationDegrees(base_rot + 180)
    return padpos(fp, '1'), padpos(fp, '2')

def gnd_via_from(pad, o, dist=0.8):
    g = (pad[0] + o[0] * dist, pad[1] + o[1] * dist)
    track(pad, g, 'GND', 0.3); via(g, 'GND')

def decap(cref, pin_num, along=0.0, dist=1.7):
    o = outward(pin_num)
    px, py = padpos(U1, pin_num)
    tx, ty = -o[1], o[0]                       # tangent
    ccx, ccy = px + o[0] * dist + tx * along, py + o[1] * dist + ty * along
    kpos(fps[cref], ccx, ccy, 0)
    p1, p2 = orient_pad1_toward(fps[cref], 0 if o[0] else 90, (px, py))
    gnd_via_from(p2, o)
    return p1, p2

DECAPS = [('C10', '1', 0), ('C11', '11', 0), ('C12', '20', 0), ('C13', '30', 0), ('C14', '38', -0.6), ('C15', '45', 0.5),
          ('C18', '6', 0), ('C19', '23', 0), ('C20', '39', 0.5), ('C17', '44', -0.45), ('C16', '54', 0)]
cap_pad1 = {}
for cref, pn, al in DECAPS:
    p1, p2 = decap(cref, pn, al)
    cap_pad1[cref] = (pn, p1)
    o = outward(pn); pp = padpos(U1, pn)
    if al:      # straight out of the pin first, then over to the cap, so the track clears the neighbouring pads
        path_pts = [pp, (pp[0] + o[0] * 0.5, pp[1] + o[1] * 0.5), p1]
    else:
        path_pts = [pp, p1]
    for a_, b_ in zip(path_pts, path_pts[1:]):
        track(a_, b_, fps[cref].FindPadByNumber('1').GetNetname(), 0.2)
# pin 53 (USB_OTP_VDD) shares C16 with pin 54 (QSPI_IOVDD)
p53 = padpos(U1, '53'); o53 = outward('53')
k53 = (p53[0] + o53[0] * 0.65, p53[1] + o53[1] * 0.65)
track(p53, k53, '+3V3', 0.2); track(k53, cap_pad1['C16'][1], '+3V3', 0.2)

# exposed pad: 3x3 GND vias
ep = padpos(U1, '61')
for i in (-1, 0, 1):
    for j in (-1, 0, 1):
        via((ep[0] + i * 1.1, ep[1] + j * 1.1), 'GND')

# internal switching regulator, pins 46 (VREG_AVDD) 47 (PGND) 48 (LX) 49 (VIN) 50 (FB) along one edge.
# at(t, r): t along the edge from pin 46 toward pin 50, r out from the pin centers.
o = outward('48')
p46, p50 = padpos(U1, '46'), padpos(U1, '50')
L = math.hypot(p50[0] - p46[0], p50[1] - p46[1])
t = ((p50[0] - p46[0]) / L, (p50[1] - p46[1]) / L)
def at(tt, rr):
    return (p46[0] + t[0] * tt + o[0] * rr, p46[1] + t[1] * tt + o[1] * rr)
axis_o = 90 if o[0] == 0 else 0
axis_t = 0 if o[0] == 0 else 90
kpos(fps['L1'], *at(-0.15, 2.3), axis_o)
l1a, l1b = orient_pad1_toward(fps['L1'], axis_o, at(-0.15, 0))      # pad 1 = LX side
kpos(fps['C21'], *at(1.75, 2.53), axis_o)
c21a, c21b = orient_pad1_toward(fps['C21'], axis_o, at(1.75, 0))
kpos(fps['C22'], *at(0.33, 4.65), axis_t)
c22a, c22b = orient_pad1_toward(fps['C22'], axis_t, at(-2, 4.65))
kpos(fps['C23'], *at(-2.05, 1.78), axis_o)
c23a, c23b = orient_pad1_toward(fps['C23'], axis_o, at(-2.05, 0))
kpos(fps['R10'], *at(-3.1, 1.81), axis_o)
r10a, r10b = orient_pad1_toward(fps['R10'], axis_o, at(-3.1, 5))     # pad 1 (+3V3) away from the chip
P46, P47, P48, P49, P50 = (padpos(U1, n) for n in ('46', '47', '48', '49', '50'))
def path(pts, net, w=0.25, layer=pcbnew.B_Cu):
    for a_, b_ in zip(pts, pts[1:]):
        track(a_, b_, net, w, layer)
path([P48, at(0.8, 1.55)], 'VREG_LX', 0.2)                      # LX straight into the inductor
path([P49, at(1.2, 2.05), c21a], '+3V3', 0.2)                    # VIN under the inductor to its cap
fbv = at(2.05, 1.0)
path([P50, at(1.6, 0.55), fbv], '+1V1', 0.2); via(fbv, '+1V1')  # FB drops to F.Cu, sensed at the output cap
track(l1b, c22a, '+1V1', 0.4)                                    # inductor -> output cap
v22 = (c22a[0] + o[0] * 0.85, c22a[1] + o[1] * 0.85)
track(c22a, v22, '+1V1', 0.3); via(v22, '+1V1')
g1 = at(1.65, 4.65)
track(c22b, g1, 'GND', 0.3); track(c21b, g1, 'GND', 0.3); via(g1, 'GND')
path([P46, at(0, 0.7), at(-2.05, 0.7), c23a], 'VREG_AVDD', 0.2)  # VREG_AVDD: pin 46 -> C23 -> R10 -> +3V3
track(c23a, r10b, 'VREG_AVDD', 0.2)
vr = (r10a[0] + o[0] * 0.83, r10a[1] + o[1] * 0.83); track(r10a, vr, '+3V3', 0.25); via(vr, '+3V3')
gc_ = (c23b[0] + o[0] * 0.84, c23b[1] + o[1] * 0.84); track(c23b, gc_, 'GND', 0.25); via(gc_, 'GND')
path([P47, at(0.4, -0.75), at(1.4, -2.05)], 'GND', 0.2)         # PGND straight into the exposed pad

# ---- drop each 3V3 / 1V1 cap to F.Cu with the nearest via spot that clears everything ----
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
CLR = 0.2
def copper_items():
    items = []        # (net, geometry, on_back, on_front)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            v = p.GetPosition(); x, y = pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)
            if abs(x - cx) > 14 or abs(y - cy) > 14: continue
            bb = p.GetBoundingBox()
            g = sbox(pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
            items.append((p.GetNetname(), g, p.IsOnLayer(pcbnew.B_Cu), p.IsOnLayer(pcbnew.F_Cu)))
    for tr in board.GetTracks():
        if tr.GetClass() == 'PCB_VIA':
            v = tr.GetPosition()
            items.append((tr.GetNetname(), Point(pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)).buffer(pcbnew.ToMM(tr.GetWidth(pcbnew.F_Cu)) / 2), True, True))
        else:
            s, e = tr.GetStart(), tr.GetEnd()
            g = LineString([(pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)), (pcbnew.ToMM(e.x), pcbnew.ToMM(e.y))]).buffer(pcbnew.ToMM(tr.GetWidth()) / 2)
            items.append((tr.GetNetname(), g, tr.GetLayer() == pcbnew.B_Cu, tr.GetLayer() == pcbnew.F_Cu))
    return items
u1_keep = sbox(cx - 4.3, cy - 4.3, cx + 4.3, cy + 4.3)
def clear(geom, net, back, front, items):
    for n, g, b_, f_ in items:
        if n == net: continue
        if (back and b_) or (front and f_):
            if geom.distance(g) < CLR + 0.01: return False
    return True
def drop_via(pad, net, items):
    for tr in board.GetTracks():      # a same-net via close by already? just join it
        if tr.GetClass() == 'PCB_VIA' and tr.GetNetname() == net:
            q = (pcbnew.ToMM(tr.GetPosition().x), pcbnew.ToMM(tr.GetPosition().y))
            if math.hypot(q[0] - pad[0], q[1] - pad[1]) < 1.8 and clear(LineString([pad, q]).buffer(0.125), net, True, False, items):
                track(pad, q, net, 0.25); return q
    best = None
    for i in range(-16, 17):
        for j in range(-16, 17):
            p = (pad[0] + i * 0.1, pad[1] + j * 0.1)
            d = math.hypot(p[0] - pad[0], p[1] - pad[1])
            if d < 0.6 or d > 1.6 or (best and d >= best[0]): continue
            vg = Point(p).buffer(0.3)
            if vg.intersects(u1_keep): continue
            if any(tr.GetClass() == 'PCB_VIA' and math.hypot(pcbnew.ToMM(tr.GetPosition().x) - p[0], pcbnew.ToMM(tr.GetPosition().y) - p[1]) < 0.85
                   for tr in board.GetTracks()): continue
            tg = LineString([pad, p]).buffer(0.125)
            if clear(vg, net, True, True, items) and clear(tg, net, True, False, items):
                best = (d, p)
    if not best:
        print('NO VIA SPOT', net, pad); return None
    track(pad, best[1], net, 0.25); via(best[1], net)
    return best[1]
pvias = {}
for cref, (pn, p1) in cap_pad1.items():
    net = fps[cref].FindPadByNumber('1').GetNetname()
    pvias[cref] = drop_via(p1, net, copper_items())
pvias['C21'] = drop_via(c21a, '+3V3', copper_items())

# ---- F.Cu: 1V1 runs around the chip as a C-shaped trace; 3V3 is a copper pour under the chip ----
RR = 7.4
top, bot, lef = cy - RR, cy + RR, cx - RR
v18, v19, v20 = pvias['C18'], pvias['C19'], pvias['C20']
ring = [v22, (v22[0], top), (lef, top), (lef, bot)]
path(ring, '+1V1', 0.4, pcbnew.F_Cu)
def stub(v, cref, end_fn):
    # from a 1V1 via out to the ring; jog sideways (away from the cap) if the cap's own GND via is in the way
    p1 = cap_pad1[cref][1]
    items = copper_items()
    for jog in (0, 0.1, 0.15, 0.2, 0.3, 0.4, 0.6, 0.8, 1.0):
        dx, dy = v[0] - p1[0], v[1] - p1[1]
        n = math.hypot(dx, dy) or 1
        w = (v[0] + dx / n * jog, v[1] + dy / n * jog)
        pts = [v, w, end_fn(w)] if jog else [v, end_fn(v)]
        ok = all(clear(LineString([a_, b_]).buffer(0.2), '+1V1', False, True, items) for a_, b_ in zip(pts, pts[1:]) if a_ != b_)
        if ok:
            path([q for k, q in enumerate(pts) if k == 0 or q != pts[k - 1]], '+1V1', 0.4, pcbnew.F_Cu); return pts[-1]
    print('NO STUB for', cref)
e18 = stub(v18, 'C18', lambda w: (w[0], bot))
track((lef, bot), e18, '+1V1', 0.4, pcbnew.F_Cu)
stub(v19, 'C19', lambda w: (lef, w[1]))
stub(v20, 'C20', lambda w: (w[0], top))
path([fbv, v22], '+1V1', 0.25, pcbnew.F_Cu)
items = copper_items()
for tr in tracks:
    if tr.GetLayer() == pcbnew.F_Cu:
        s, e = tr.GetStart(), tr.GetEnd()
        g = LineString([(pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)), (pcbnew.ToMM(e.x), pcbnew.ToMM(e.y))]).buffer(pcbnew.ToMM(tr.GetWidth()) / 2)
        if not clear(g, tr.GetNetname(), False, True, items):
            print('F.Cu CONFLICT', tr.GetNetname(), pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y))
v3_zone_box = (cx - RR - 1.6, cy - RR - 1.6, min(cx + RR + 4.6, OX + 19.0), cy + RR + 1.6)

# ---------- auto-place the remaining small parts near what they serve ----------
for t in tracks:
    mark_rect(*kbox_to_case(t.GetBoundingBox(), 0.15))
for v in board.Tracks():
    mark_rect(*kbox_to_case(v.GetBoundingBox(), 0.15))
for ref in ['C10','C11','C12','C13','C14','C15','C16','C17','C18','C19','C20','C21','C22','C23','R10','L1','U1']:
    mark_rect(*fp_box(fps[ref]))
def near(other, dx=0, dz=0):
    p = fps[other].GetPosition()
    return (pcbnew.ToMM(p.x) - OX + dx, OY - pcbnew.ToMM(p.y) + dz)
targets = [
    ('C3', near('U5', 0, 3)), ('C4', near('U5', 0, 3)), ('C5', near('L2', 0, 3.5)), ('C6', near('L2', 0, 3.5)),
    ('C2', near('U5', -3, -3)), ('R3', near('U5', -3, -3)), ('R4', near('U5', -3, -3)),
    ('R11', near('Y1')), ('C25', near('Y1')), ('C26', near('Y1')),
    ('C27', near('U2')), ('R12', near('U2')), ('R13', near('U2')), ('C28', near('U3')), ('R14', near('U3')),
    ('R15', near('J6')), ('C24', (0, 6)),
    ('TP1', near('J6', 4)), ('TP2', near('J6', 4)),
    ('R20', near('U4')), ('C30', near('U4')), ('C31', near('U4')), ('C39', near('U4')), ('R21', near('U4')),
    ('C32', near('Y2')), ('C33', near('Y2')),
    ('FB1', near('U4', 4)), ('C34', near('U4')), ('C35', near('U4')), ('C36', near('U4')), ('C37', near('U4')), ('C38', near('U4', 4)),
    ('R22', (-27, -12)), ('R23', (-27, -12)), ('C40', (-27, -12)), ('C41', (-27, -12)), ('C42', (-27, -12)),
    ('R24', (-27, -12)), ('R25', (-27, -12)), ('C43', (-27, -12)), ('R26', (-27, 6)), ('R27', (-27, 6)),
    ('R28', (2, -8)), ('R29', (2, -8)), ('C44', (2, -8)), ('C45', (2, -8)),
    ('C46', near('U8')), ('C47', near('U9')), ('R30', (10, 12)), ('R31', (10, 12)),
    ('C48', (14, 15)), ('R32', (14, 15)), ('R33', (14, 15)), ('R34', (14, 15)), ('C49', (14, 15)),
    ('R35', (14, 15)), ('C50', (14, 15)), ('R36', (14, 15)), ('C51', (14, 15)), ('C52', (14, 15)),
    ('C53', (-18, 17)), ('C54', (-18, 17)), ('C55', (0, 18)), ('C56', (0, 18)),
    ('R40', near('J7')), ('R41', near('J7')), ('R42', near('J7')), ('R43', near('J7')), ('R44', near('J7')), ('R45', near('J7')),
    ('C57', near('J7')), ('C58', near('J7')),
    ('TP3', (-12, 8)), ('TP4', (-12, 8)),
    ('SW1', (-40, 13)), ('SW2', (-40, 13)),
    ('D2', (-46, 0)), ('D3', (-46, 0)), ('R18', (-44, 0)), ('R19', (-44, 0)),
]
rots = {}
for ref, (tx, tz) in targets:
    autoplace(ref, tx, tz, rots.get(ref, 0))
left = [r for r in fps if fps[r].GetPosition().x == 0 and fps[r].GetPosition().y == 0]
if left:
    print('UNPLACED', left)

# ---------- GND pours on both layers over the low-voltage area, mains boundary on silk ----------
def zone(layer, pts_case, net='GND', prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets[net]); z.SetAssignedPriority(prio)
    ol = z.Outline(); ol.NewOutline()
    for (x, zz) in pts_case:
        ol.Append(MM(OX + x), MM(OY - zz))
    z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    board.Add(z)
    return z
LVX = 19.5
lv = [(-BX, -BZ), (LVX, -BZ), (LVX, BZ), (-BX, BZ)]
zone(pcbnew.F_Cu, lv); zone(pcbnew.B_Cu, lv)
x0, y0, x1, y1 = v3_zone_box      # 3V3 pour on F.Cu under the RP2350 (KiCad coords -> case coords)
zone(pcbnew.F_Cu, [(x0 - OX, OY - y0), (x1 - OX, OY - y0), (x1 - OX, OY - y1), (x0 - OX, OY - y1)], '+3V3', 1)
def silk_line(a, b, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(MM(0.2))
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLocked(True); board.Add(s)
for lay in (pcbnew.F_SilkS, pcbnew.B_SilkS):
    for k in range(0, 24):
        z0 = -BZ + 1 + k * 2.0
        if z0 + 1.0 > BZ - 1: break
        silk_line((LVX + 6.0, z0), (LVX + 6.0, z0 + 1.0), lay)
t = pcbnew.PCB_TEXT(board)
t.SetText('MAINS: 6 mm creepage to LV copper'); t.SetLayer(pcbnew.F_Fab)
t.SetPosition(P(LVX + 3, -BZ + 2.5)); t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); board.Add(t)
t = pcbnew.PCB_TEXT(board)
t.SetText('slic-wart rev A'); t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
t.SetPosition(P(-20, 21.5)); t.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2))); board.Add(t)

# zones are filled by kicad-cli (pcb drc --refill-zones --save-board)

board.Save(PCB) if hasattr(board, 'Save') else pcbnew.SaveBoard(PCB, board)
print('saved', PCB)
