# Builds the board for design.BOARD (env BOARD=main or core).
# main: locked outline/holes/prong tabs and every footprint placed.  core: the stand-up card, with the RP2350 power pre-routed.
# Run with the system python that has pcbnew:  /usr/bin/python3 pcbgen.py <project dir>
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import design
TOOLS = os.path.dirname(os.path.abspath(__file__))
from libload import get_symbol, pins as sym_pins, LIBDIR

PRJ = sys.argv[1]
PCB = f'{PRJ}/{design.PROJECT}.kicad_pcb'
paths = json.load(open(f'{PRJ}/gen_paths.json'))
MAIN = design.BOARD == 'main'
LVX = 15.5    # low-voltage copper ends here; the HLK AC pins (x 22) are 6 mm + pad radius away

MM = pcbnew.FromMM
OX, OY = 150.0, 100.0           # board center in KiCad coordinates
def P(x, z):                    # case coordinates (x along length, z across, +z up on screen) -> KiCad point
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY - z))
def K(x, z):
    return (OX + x, OY - z)

board = pcbnew.BOARD()
board.SetCopperLayerCount(2 if MAIN else 4)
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
    path = f'{PRJ}/{lib}.pretty' if lib in ('slic-wart', 'RPi_Minimal') else f'/usr/share/kicad/footprints/{lib}.pretty'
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
            un = f'unconnected-({ref}-{nm.replace("/", "{slash}")}-Pad{num})' if nm and nm != '~' else f'unconnected-({ref}-Pad{num})'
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

if MAIN:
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
    HLK_X0 = 22.0    # AC pins x (slid 3.5 mm toward the jacks to make room for the 5x20 fuse clips)
    place('PS1', HLK_X0, -3.9, 180)               # origin = pin 1; body spans x -24.3..25.8, z +-15.5
    # 5x20 glass fuse in two Bel FC-203-22 clips, lying along z between the module and the blades, centered at (30.5, 0)
    # rot 270 puts the unfused clip (AC_A) next to its own blade (J1), so live copper never passes the other blade
    for rot in (270, 90, 180, 0):
        place('F1', 0, 0, rot)
        pads = [(pcbnew.ToMM(pd.GetPosition().x) - OX, OY - pcbnew.ToMM(pd.GetPosition().y)) for pd in fps['F1'].Pads()]
        xs, zs = [q[0] for q in pads], [q[1] for q in pads]
        if max(zs) - min(zs) > 10:
            place('F1', 30.5 - (max(xs) + min(xs)) / 2, -(max(zs) + min(zs)) / 2, rot)
            break
    place('RV1', 39.1, -0.65, 0)                  # MOV between the blades, leads along x
    place('U7', -23.59, 20.75, 0)                 # Ag1171, pin 1 toward the jacks; body x -32.5..28.5
    place('J3', -30.83, -2.75, 270)               # RJ45 MagJack, mouth at the left edge, between the PCB bosses
    place('J4', -31.28, 12.89, 270)               # RJ11 (6P4C), mouth at the left edge
    # J10: holes for the core card's right-angle header tails. The card stands at z = -20.6 (1.6 mm thick, B face at -19.8);
    # its tails come down 1.2 mm (even pins) and 2.47 mm (odd pins) off the card face. Check against the header's drawing.
    CARD_Z, CARD_DX = -20.6, -5.5     # card center plane; device x = card x + CARD_DX
    found = None
    for side in ('F', 'B'):
        for rot in (0, 90, 180, 270):
            place('J10', 0, 0, rot, side)
            q = {n: (pcbnew.ToMM(fps['J10'].FindPadByNumber(n).GetPosition().x) - OX, OY - pcbnew.ToMM(fps['J10'].FindPadByNumber(n).GetPosition().y)) for n in ('1', '2', '3')}
            if abs(q['1'][1] - q['3'][1]) < 0.01 and q['3'][0] > q['1'][0] and q['2'][1] < q['1'][1]:
                found = (side, rot, q['1']); break
            if fps['J10'].IsFlipped():
                fps['J10'].Flip(fps['J10'].GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if found: break
    side, rot, q1 = found
    place('J10', 3.0 + CARD_DX - q1[0], (CARD_Z + 0.8 + 2.47) - q1[1], rot, side, lock=True)
    place('J8', 30.2, -21.2, 90)                  # MWI LED connector (JST PH, through-hole), > 6 mm from the fuse clips
    place('C1', 22.5, -18.15, 270)                 # 470 uF bulk on +5V, just past the right end of the core card

    # ---------- back side (faces the plug face, ~5.5 mm of height; low voltage only, x < LVX) ----------
    B = 'B'
    place('U4', -21.5, -1.5, 0, B)                # W5500
    place('Y2', -14.5, -1.5, 90, B)               # 25 MHz
    # push-push microSD between the HLK's GND pin and J10; pads as close to the edge as the 0.3 mm copper rule allows.
    # Card end from the socket origin (Hirose): 9.725 locked, 8.925 fully pushed, 13.725 ejected.
    place('J7', -11.55, -15.65, 180, B)
    place('U5', -11.5, 13.0, 0, B)                # 3.3 V buck
    place('L2', -5.5, 13.0, 0, B)
    place('U8', 2.5, 15.5, 0, B)
    place('U9', 7.5, 15.5, 0, B)
    # RJ11 line protection, between the RJ11 pins and Ag1171 pins 1/2 (RING/TIP)
    place('D1', -29.24, 18.24, 0, B)              # bridge
    place('D2', -25.7, 12.0, 0, B)                # 82 V clamp
    place('R37', -22.3, 18.5, 180, B)             # tip-ring bias
    place('C53', -22.8, 16.2, 0, B)
    place('C54', -19.0, 16.2, 0, B)
    place('D4', 19.2, 18.2, 180, B)               # PD clamp diode right at Ag1171 pin 14 (sensitive node)
    place('C56', 15.8, 18.9, 180, B)               # Ag1171 supply decoupling across pins 12 (GND) and 13 (+5V)
    place('C55', 14.9, 16.7, 180, B)

else:
    # ---------- core card: 46.5 x 24.5 mm, stands on edge on the main board top side ----------
    # Card coordinates: x along the card (device x = card x - 5.5), z up the card (z = -10.5 is the edge at the main board).
    # F side = face toward the case wall (RM2, memories); B side = face toward the HLK module (RP2350, header body).
    # The top edge is 3.5 mm higher than the RP2350 section needs, to lift the RM2 antenna past the top of the HLK module.
    CX, CZ, CT = 23.25, 10.5, 14.0      # half width, bottom edge (-CZ), top edge
    BX, BZ = CX, CZ
    def edge_line(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
        s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLocked(True)
        board.Add(s)
    cpts = [(-CX, -CZ), (CX, -CZ), (CX, CT), (-CX, CT)]
    for a, b in zip(cpts, cpts[1:] + cpts[:1]):
        edge_line(a, b)
    B = 'B'
    def bbox_case(fp, layer=None):
        lay = layer if layer is not None else (pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
        bb = fp.GetCourtyard(lay).BBox()
        return (pcbnew.ToMM(bb.GetLeft()) - OX, OY - pcbnew.ToMM(bb.GetBottom()), pcbnew.ToMM(bb.GetRight()) - OX, OY - pcbnew.ToMM(bb.GetTop()))
    def pad_case(fp, num):
        v = fp.FindPadByNumber(num).GetPosition()
        return (pcbnew.ToMM(v.x) - OX, OY - pcbnew.ToMM(v.y))

    # J10: right-angle header on B, pins in two rows along the bottom edge, tails pointing down past the edge.
    J10X0 = 3.0                       # card x of pins 1/2
    for rot in (0, 90, 180, 270):
        place('J10', 0, 0, rot, B)
        p1, p2, p3 = (pad_case(fps['J10'], n) for n in ('1', '2', '3'))
        x0, z0, x1, z1 = bbox_case(fps['J10'])
        if abs(p1[1] - p3[1]) < 0.01 and p3[0] > p1[0] and p2[1] < p1[1] and (p1[1] - z0) > (z1 - p1[1]):
            break
    else:
        raise SystemExit('J10 orientation not found')
    x0, z0, x1, z1 = bbox_case(fps['J10'])
    p1 = pad_case(fps['J10'], '1')
    body_edge = p1[1] - 2.77 + 0.35   # header body ends 2.77 mm from the pin-1 row; it overhangs the card edge by 0.35 mm
    place('J10', J10X0 - p1[0], -CZ - body_edge, rot, B)

    # RM2 at the right end, antenna at the top edge
    place('U6', 0, 0, 180, B)
    x0, z0, x1, z1 = bbox_case(fps['U6'])
    mod_bot = min(pad_case(fps['U6'], str(n))[1] for n in range(1, 22)) - 0.5   # bottom pads sit on the module edge
    place('U6', (CX - 0.4) - x1, (CT - 16.5) - mod_bot, 180, B)                      # antenna end flush with the card top
    pz = [pad_case(fps['U6'], str(n))[1] for n in range(1, 22)]
    RM2_BOT = min(pz) - 0.5
    RM2_X = pcbnew.ToMM(fps['U6'].GetPosition().x) - OX
    RF_Z = RM2_BOT + 11.5             # from here up, no copper across the 35.5 mm keep-out width
    RF_X0 = RM2_X - 17.75
    # everything on the B side (single-sided SMD assembly); the wall-side face is bare
    place('U2', 1.5, 2.4, 0, B)       # QSPI flash, between the RP2350 and the RM2
    place('U3', 0.6, -3.8, 0, B)      # PSRAM (optional)
    for ref in ('J10', 'U6'):
        fps[ref].SetLocked(True)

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
    if MAIN:
        # board margin, notches, mains half
        mark_rect(-49, -25.5, -BX + 0.4, 25.5); mark_rect(BX - 0.4, -25.5, 49, 25.5)
        mark_rect(-49, -25.5, 49, -BZ + 0.4); mark_rect(-49, BZ - 0.4, 49, 25.5)
        for (sx_, sz_) in SCREW:
            mark_rect(sx_ - 4.8, sz_ - 4.8, sx_ + 4.8, sz_ + 4.8)
        mark_rect(LVX, -11.9, 49, 11.9)
        mark_rect(19.4, -25.5, 49, 25.5)
    else:
        mark_rect(-49, -25.5, -CX + 0.4, 25.5); mark_rect(CX - 0.4, -25.5, 49, 25.5)
        mark_rect(-49, -25.5, 49, -CZ + 0.4); mark_rect(-49, CT - 0.4, 49, 25.5)
        mark_rect(RF_X0, RF_Z, 49, 25.5)                 # RM2 RF keep-out (no copper on any layer)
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

tracks = []
PL = pcbnew.In2_Cu      # core card: solid 3V3 plane
if not MAIN:
    # ---------- RP2350 power: copied exactly from Raspberry Pi's RP2350A minimal design (R4) ----------
    # The reference is a 2-layer board with every part on F. Here every part is on B, so the whole power section is
    # mirrored onto B (its F copper -> our B, its B copper -> our F) and rotated in 90-degree steps; nothing inside it
    # moves relative to anything else. Footprints, track widths, vias and the local pours are the reference's own.
    REF = pcbnew.LoadBoard(os.path.join(TOOLS, 'rpi_minimal', 'rp2350a_minimal_r4.kicad_pcb'))
    rfp = {f.GetReference(): f for f in REF.GetFootprints()}
    RMAP = {'U1': 'U1', 'L1': 'L1', 'C6': 'C21', 'C7': 'C22', 'C9': 'C23', 'R3': 'R10',
            'C8': 'C18', 'C10': 'C19', 'C11': 'C20',
            'C12': 'C10', 'C13': 'C11', 'C14': 'C12', 'C15': 'C13', 'C16': 'C14', 'C17': 'C15', 'C18': 'C16'}
    RNETS = {'+1V1': '+1V1', '/VREG_LX': 'VREG_LX', '/VREG_AVDD': 'VREG_AVDD', '+3V3': '+3V3', 'GND': 'GND'}
    RBOX = (91.5, 90.5, 109.0, 108.0)          # reference coordinates (mm): the power section, crystal and USB excluded
    rc = rfp['U1'].GetPosition()
    U1_AT = P(-13.0, 0.0)
    def inbox(v):
        x, y = pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)
        return RBOX[0] <= x <= RBOX[2] and RBOX[1] <= y <= RBOX[3]
    def xform(item, theta):
        item.Flip(rc, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        item.Rotate(rc, pcbnew.EDA_ANGLE(theta, pcbnew.DEGREES_T))
        item.Move(U1_AT - rc)
    def place_like(ref_ref, theta):
        f, r = fps[RMAP[ref_ref]], rfp[ref_ref]
        if f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(r.GetPosition()); f.SetOrientation(r.GetOrientation())
        xform(f, theta)
        for pr, po in zip(r.Pads(), f.Pads()):       # same footprint, same pad order: check the nets agree
            if pr.GetNetname() in RNETS and RNETS[pr.GetNetname()] != po.GetNetname():
                raise SystemExit(f'net mismatch {ref_ref}->{f.GetReference()} pad {pr.GetNumber()}: {pr.GetNetname()} vs {po.GetNetname()}')
    # rotation: QSPI pins (55-60) face +x, toward the flash
    for theta in (0, 90, 180, 270):
        place_like('U1', theta)
        u = fps['U1']; c = u.GetPosition()
        q = [u.FindPadByNumber(str(n)).GetPosition() for n in range(55, 61)]
        if sum(p.x for p in q) / 6 - c.x > MM(2.5):
            break
    else:
        raise SystemExit('no U1 rotation found')
    RTHETA = theta
    for rr in RMAP:
        place_like(rr, RTHETA)
        fps[RMAP[rr]].SetLocked(True)
    copied = []
    for t in REF.GetTracks():
        n = t.GetNetname()
        if n not in RNETS: continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if not inbox(t.GetPosition()): continue
            v = pcbnew.PCB_VIA(board); v.SetPosition(t.GetPosition()); v.SetWidth(t.GetWidth(pcbnew.F_Cu)); v.SetDrill(t.GetDrillValue())
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); nt = v
        else:
            if not (inbox(t.GetStart()) and inbox(t.GetEnd())): continue
            if t.Type() == pcbnew.PCB_ARC_T:
                nt = pcbnew.PCB_ARC(board); nt.SetMid(t.GetMid())
            else:
                nt = pcbnew.PCB_TRACK(board)
            nt.SetStart(t.GetStart()); nt.SetEnd(t.GetEnd()); nt.SetWidth(t.GetWidth()); nt.SetLayer(t.GetLayer())
        nt.SetNet(nets[RNETS[n]]); board.Add(nt); xform(nt, RTHETA); nt.SetLocked(True); copied.append(nt)
    rzones = []
    for z in REF.Zones():
        if z.GetNetname() not in RNETS: continue
        bb = z.GetBoundingBox()
        if not (inbox(bb.GetOrigin()) and inbox(bb.GetEnd())): continue      # only the local pours, not the board-wide ones
        nz = pcbnew.ZONE(board); nz.SetLayer(z.GetLayer()); nz.SetNet(nets[RNETS[z.GetNetname()]])
        nz.Outline().Append(z.Outline())
        nz.SetAssignedPriority(z.GetAssignedPriority() + 2)
        nz.SetLocalClearance(z.GetLocalClearance()); nz.SetMinThickness(z.GetMinThickness())
        nz.SetPadConnection(z.GetPadConnection()); nz.SetThermalReliefGap(z.GetThermalReliefGap())
        nz.SetThermalReliefSpokeWidth(z.GetThermalReliefSpokeWidth()); nz.SetIslandRemovalMode(z.GetIslandRemovalMode())
        board.Add(nz); xform(nz, RTHETA); nz.SetLocked(True); rzones.append(nz)
    # The reference floods its whole top side with 3V3 (its +3V3 pour, clearance 0.15, 0.3 mm thermals); our copy of it is
    # a 3V3 pour on B over the same section (priority 1, above the card's GND pour), tied to the In2 plane by stitching vias.
    rz3 = pcbnew.ZONE(board); rz3.SetLayer(pcbnew.F_Cu); rz3.SetNet(nets['+3V3'])
    ol = rz3.Outline(); ol.NewOutline()
    for (x, y) in [(RBOX[0], RBOX[1]), (RBOX[2], RBOX[1]), (RBOX[2], RBOX[3]), (RBOX[0], RBOX[3])]:
        ol.Append(MM(x), MM(y))
    rz3.SetAssignedPriority(1); rz3.SetLocalClearance(MM(0.15)); rz3.SetMinThickness(MM(0.15))
    rz3.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); rz3.SetThermalReliefGap(MM(0.508)); rz3.SetThermalReliefSpokeWidth(MM(0.508))
    rz3.SetIslandRemovalMode(0)
    board.Add(rz3); xform(rz3, RTHETA); rz3.SetLocked(True)
    RZ3 = rz3
    print('RP2350 power copied: rotation', RTHETA, 'tracks/vias', len(copied), 'zones', len(rzones))

# ---------- auto-place the remaining small parts near what they serve ----------
for t in tracks:
    mark_rect(*kbox_to_case(t.GetBoundingBox(), 0.15))
for v in board.Tracks():
    mark_rect(*kbox_to_case(v.GetBoundingBox(), 0.15))
if not MAIN:
    for ref in RMAP.values():
        mark_rect(*fp_box(fps[ref]))
def near(other, dx=0, dz=0):
    p = fps[other].GetPosition()
    return (pcbnew.ToMM(p.x) - OX + dx, OY - pcbnew.ToMM(p.y) + dz)
if MAIN:
    targets = [
        ('C3', near('U5', 0, 3)), ('C4', near('U5', 0, 3)), ('C5', near('L2', 0, 3.5)), ('C6', near('L2', 0, 3.5)),
        ('C2', near('U5', -3, -3)), ('R3', near('U5', -3, -3)), ('R4', near('U5', -3, -3)),
        ('R20', near('U4')), ('C30', near('U4')), ('C31', near('U4')), ('C39', near('U4')), ('R21', near('U4')),
        ('C32', near('Y2')), ('C33', near('Y2')),
        ('FB1', near('U4', 4)), ('C34', near('U4')), ('C35', near('U4')), ('C36', near('U4')), ('C37', near('U4')), ('C38', near('U4', 4)),
        ('R22', (-27, -12)), ('R23', (-27, -12)), ('C40', (-27, -12)), ('C41', (-27, -12)), ('C42', (-27, -12)),
        ('R24', (-27, -12)), ('R25', (-27, -12)), ('C43', (-27, -12)), ('R26', (-27, 6)), ('R27', (-27, 6)),
        ('C46', near('U8')), ('C47', near('U9')), ('R30', (10, 12)), ('R31', (10, 12)),
        ('C48', (14, 15)), ('R32', (14, 15)), ('R33', (14, 15)), ('R34', (14, 15)), ('C49', (14, 15)),
        ('R35', (14, 15)), ('C50', (14, 15)), ('R36', (14, 15)), ('C51', (14, 15)), ('C52', (14, 15)),
        ('R40', near('J7', 0, 8)), ('R41', near('J7', 0, 8)), ('R42', near('J7', 0, 8)), ('R43', near('J7', 0, 8)),
        ('R44', near('J7', 0, 8)), ('R45', near('J7', 0, 8)), ('C57', near('J7', 0, 8)), ('C58', near('J7', 0, 8)),
        ('TP3', (-12, 8)), ('TP4', (-12, 8)), ('SW3', (-6, 4)), ('R46', (-6, 4)), ('R47', near('J10', 13, 2)), ('J6', (4, -6)),
    ]
else:
    autoplace('Y1', -20.5, 4.0)    # 12 MHz crystal, beside the XIN/XOUT pins (21, 22) on the chip's -x side
    targets = [
        ('C45', (11.0, -4.6)), ('C59', (15.0, -5.1)),   # RM2 supply caps, in the strip between the RM2 and J10
        ('C24', near('U1', 9, 0)), ('R11', near('Y1', 0, 3)), ('C25', near('Y1', 0, 3)), ('C26', near('Y1', 0, 3)),
        ('C27', near('U2')), ('R12', near('U2')), ('R13', near('U2')), ('C28', near('U3')), ('R14', near('U3')),
        ('R15', near('U1', 0, -9)), ('TP1', (-4, -9)), ('TP2', (-4, -9)), ('TP5', near('U2', -2, 4)),
        ('R28', near('U6', -6, 0)), ('R29', near('U6', -6, 0)),
    ]
for ref, (tx, tz) in targets:
    autoplace(ref, tx, tz, 0)
left = [r for r in fps if fps[r].GetPosition().x == 0 and fps[r].GetPosition().y == 0]
if left:
    print('UNPLACED', left)

# ---------- core card: tie the copied 3V3 pour (B side) to the In2 plane ----------
if not MAIN:
    # The reference feeds its 3V3 pour from its LDO on the same layer; here the supply comes in on J10 and the In2 plane,
    # so a few 3V3 vias (the reference's own 0.6/0.25 size) drop from the pour to In2. These are the only additions.
    from shapely.geometry import Point, Polygon, LineString
    from shapely.ops import unary_union
    def kpoly(bb, infl):
        return Polygon([(pcbnew.ToMM(bb.GetLeft()) - infl, pcbnew.ToMM(bb.GetTop()) - infl), (pcbnew.ToMM(bb.GetRight()) + infl, pcbnew.ToMM(bb.GetTop()) - infl),
                        (pcbnew.ToMM(bb.GetRight()) + infl, pcbnew.ToMM(bb.GetBottom()) + infl), (pcbnew.ToMM(bb.GetLeft()) - infl, pcbnew.ToMM(bb.GetBottom()) + infl)])
    obst = []
    for f in board.GetFootprints():
        for pd in f.Pads():
            obst.append(kpoly(pd.GetBoundingBox(), 0.0))
        cy = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition(); obst.append(Point(pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)).buffer(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2))
        else:
            s_, e_ = t.GetStart(), t.GetEnd()
            obst.append(LineString([(pcbnew.ToMM(s_.x), pcbnew.ToMM(s_.y)), (pcbnew.ToMM(e_.x), pcbnew.ToMM(e_.y))]).buffer(pcbnew.ToMM(t.GetWidth()) / 2))
    for z in board.Zones():
        if z.GetNetname() != '+3V3' and z.GetLayer() == pcbnew.B_Cu and z.GetAssignedPriority() >= 2:
            ob = z.Outline().BBox(); obst.append(kpoly(ob, 0.0))
    obst = unary_union(obst)
    rb = RZ3.Outline().BBox()
    region = kpoly(rb, -0.6).intersection(Polygon([K(-CX + 0.9, -CZ + 0.9), K(CX - 0.9, -CZ + 0.9), K(CX - 0.9, CT - 0.9), K(-CX + 0.9, CT - 0.9)]))
    uc = fps['U1'].GetPosition(); uc = (pcbnew.ToMM(uc.x), pcbnew.ToMM(uc.y))
    x0_, y0_, x1_, y1_ = region.bounds
    k = 0.1
    ok_pts = []
    for i in range(int((x1_ - x0_) / k) + 1):
        for j in range(int((y1_ - y0_) / k) + 1):
            x, y = x0_ + i * k, y0_ + j * k
            r = math.hypot(x - uc[0], y - uc[1])
            if r >= 5.5 and region.contains(Point(x, y)) and Point(x, y).distance(obst) >= 0.3 + 0.35:
                ok_pts.append((x, y, r))
    # one via off each corner of the chip, where no pins fan out: nearest point to the chip on each diagonal
    stitch = []
    for ang in (45, 135, 225, 315):
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        side = [q for q in ok_pts if (q[0] - uc[0]) * dx + (q[1] - uc[1]) * dy > 0]
        best = min(side, key=lambda q: abs((q[0] - uc[0]) * dy - (q[1] - uc[1]) * dx) * 3 + q[2], default=None)
        if best: stitch.append(best[:2])
    for x, y in stitch:
        v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.25))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets['+3V3']); v.SetLocked(True); board.Add(v)
    print('3V3 stitching vias', [(round(x - OX, 2), round(OY - y, 2)) for x, y in stitch])

# ---------- pours ----------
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
def silk_line(a, b, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(MM(0.2))
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLocked(True); board.Add(s)
def text(msg, layer, at, size=1.0, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(msg); t.SetLayer(layer); t.SetMirrored(mirror)
    t.SetPosition(P(*at)); t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); board.Add(t)
if MAIN:
    # LV pour: x < LVX near the HLK's AC pins, out to 19.5 past |z| 11.5 (still > 6 mm from every mains pad)
    lv = [(-BX, -BZ), (19.5, -BZ), (19.5, -11.5), (LVX, -11.5), (LVX, 11.5), (19.5, 11.5), (19.5, BZ), (-BX, BZ)]
    # and out to 33 around the bulk cap and the MWI connector, below z = -17
    lv[1:2] = [(33.0, -BZ), (33.0, -17.0), (19.5, -17.0)]
    zone(pcbnew.F_Cu, lv); zone(pcbnew.B_Cu, lv)
    for lay in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for k in range(0, 24):
            z0 = -BZ + 1 + k * 2.0
            if z0 + 1.0 > BZ - 1: break
            silk_line((20.3, z0), (20.3, z0 + 1.0), lay)
    text('MAINS: 6 mm creepage to LV copper', pcbnew.F_Fab, (21.0, -BZ + 2.5))
    # where the core card stands (top side)
    cz0, cz1 = CARD_Z - 0.8, CARD_Z + 0.8
    cx0, cx1 = CARD_DX - 23.25, CARD_DX + 23.25
    for a_, b_ in [((cx0, cz0), (cx1, cz0)), ((cx1, cz0), (cx1, cz1)), ((cx1, cz1), (cx0, cz1)), ((cx0, cz1), (cx0, cz0))]:
        silk_line(a_, b_, pcbnew.F_SilkS)
    text('CORE CARD', pcbnew.F_SilkS, (-24.0, CARD_Z - 2.0), 1.0)
    text('slic-wart rev A', pcbnew.B_SilkS, (-20, 21.5), 1.2, True)
else:
    card = [(-CX, -CZ), (CX, -CZ), (CX, CT), (-CX, CT)]
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu):
        zone(lay, card)
    zone(PL, card, '+3V3')
    text('slic-wart core rev A', pcbnew.F_SilkS, (-12.0, -9.4), 1.0)
    text('THIS EDGE DOWN', pcbnew.B_SilkS, (-2.0, -9.6), 0.8, True)

board.Save(PCB) if hasattr(board, 'Save') else pcbnew.SaveBoard(PCB, board)
print('saved', PCB)
