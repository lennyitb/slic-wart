"""Convert Raspberry Pi's RP2350A minimal design (R4, KiCad 10 format, MIT license) into KiCad 9 form.

Input: the unzipped https://datasheets.raspberrypi.com/rp2350/Minimal-KiCAD.zip.
Output: RPi_Minimal.pretty (the footprints, with board-only fields stripped) and
rp2350a_minimal_r4.kicad_pcb (the board rebuilt through the KiCad 9 API: footprints, nets, tracks, vias, zones, outline).
pcbgen.py copies the RP2350 power section from that board onto the core card.

usage: /usr/bin/python3 convert.py <RPI-RP2350A-MINIMAL_R4-S1.kicad_pcb> <out dir>
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sexp, pcbnew
from sexp import find, find1, Sym

src, out = sys.argv[1], sys.argv[2]
t = sexp.parse(open(src).read())[0]
lib = os.path.join(out, 'RPi_Minimal.pretty')
os.makedirs(lib, exist_ok=True)
DROP = ('net', 'uuid', 'path', 'sheetname', 'sheetfile', 'pinfunction', 'pintype', 'units',
        'duplicate_pad_numbers_are_jumpers', 'component_classes')   # board-only or KiCad 10-only fields

def strip(x):
    if isinstance(x, list):
        return [strip(e) for e in x if not (isinstance(e, list) and e and e[0] in DROP)]
    return x

done = set()
for fp in find(t, 'footprint'):
    name = fp[1].split(':')[1]
    if name in done:
        continue
    done.add(name)
    f = strip(fp)
    f = [f[0], name] + [e for e in f[2:] if not (isinstance(e, list) and e[0] in ('at', 'layer'))
                        and not (isinstance(e, list) and e[0] == 'property' and e[1] not in ('Reference', 'Value'))]
    for a in find(f, 'attr'):          # the first placed copy may be a no-fit part; the library footprint is not
        a[:] = [x for x in a if x != 'dnp']
    for p in find(f, 'property'):
        if p[1] == 'Reference': p[2] = 'REF**'
        if p[1] == 'Value': p[2] = name
    f[2:2] = [[Sym('version'), Sym('20241229')], [Sym('generator'), 'pcbnew'], [Sym('generator_version'), '9.0'], [Sym('layer'), 'F.Cu']]
    # a board stores pad and text angles as absolute; a library footprint stores them relative to the footprint
    at = find1(fp, 'at'); rot = float(at[3]) if len(at) > 3 else 0.0
    if rot:
        for it in find(f, 'pad') + find(f, 'property') + find(f, 'fp_text'):
            pa = find1(it, 'at')
            if pa is None: continue
            r = round(((float(pa[3]) if len(pa) > 3 else 0.0) - rot) % 360, 6)
            del pa[3:]
            if r: pa.append(r)
    open(os.path.join(lib, f'{name}.kicad_mod'), 'w').write(sexp.dump(f) + '\n')

# ---- rebuild the board ----
b = pcbnew.CreateEmptyBoard()
b.SetCopperLayerCount(2)
MM = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(MM(float(x)), MM(float(y)))
nets = {}
def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
    return nets[n]
L = lambda s: b.GetLayerID(s)
for fp in find(t, 'footprint'):
    name = fp[1].split(':')[1]
    f = pcbnew.FootprintLoad(lib, name)
    f.SetFPIDAsString('RPi_Minimal:' + name)
    f.SetReference([p[2] for p in find(fp, 'property') if p[1] == 'Reference'][0])
    f.SetValue([p[2] for p in find(fp, 'property') if p[1] == 'Value'][0])
    at = find1(fp, 'at'); b.Add(f)
    f.SetPosition(P(at[1], at[2]))
    if find1(fp, 'layer')[1] == 'B.Cu':
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(float(at[3]) if len(at) > 3 else 0)
    pads, spads = list(f.Pads()), find(fp, 'pad')
    assert len(pads) == len(spads)
    for pd, sp in zip(pads, spads):
        assert pd.GetNumber() == sp[1]
        n = find1(sp, 'net')
        if n: pd.SetNet(net(n[1]))
for s in find(t, 'segment') + find(t, 'arc'):
    tr = pcbnew.PCB_TRACK(b) if s[0] == 'segment' else pcbnew.PCB_ARC(b)
    tr.SetStart(P(*find1(s, 'start')[1:3])); tr.SetEnd(P(*find1(s, 'end')[1:3]))
    if s[0] == 'arc': tr.SetMid(P(*find1(s, 'mid')[1:3]))
    tr.SetWidth(MM(float(find1(s, 'width')[1]))); tr.SetLayer(L(find1(s, 'layer')[1])); tr.SetNet(net(find1(s, 'net')[1])); b.Add(tr)
for s in find(t, 'via'):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(*find1(s, 'at')[1:3]))
    v.SetWidth(MM(float(find1(s, 'size')[1]))); v.SetDrill(MM(float(find1(s, 'drill')[1])))
    n = find1(s, 'net')
    if n: v.SetNet(net(n[1]))
    b.Add(v)
for z in find(t, 'zone'):
    poly = find1(z, 'polygon')
    if not poly: continue
    n = find1(z, 'net'); lay = find1(z, 'layer') or find1(z, 'layers')
    zz = pcbnew.ZONE(b); zz.SetLayer(L(lay[1]))
    if n: zz.SetNet(net(n[1]))
    ol = zz.Outline(); ol.NewOutline()
    for xy in find(find1(poly, 'pts'), 'xy'): ol.Append(MM(float(xy[1])), MM(float(xy[2])))
    if find1(z, 'keepout'): zz.SetIsRuleArea(True)
    cp = find1(z, 'connect_pads')
    cl = find1(cp, 'clearance') if cp else None
    if cl: zz.SetLocalClearance(MM(float(cl[1])))
    mt = find1(z, 'min_thickness')
    if mt: zz.SetMinThickness(MM(float(mt[1])))
    pr = find1(z, 'priority'); zz.SetAssignedPriority(int(pr[1]) if pr else 0)
    zz.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if (cp and 'yes' in cp[1:]) else pcbnew.ZONE_CONNECTION_THERMAL)
    fl = find1(z, 'fill')
    if fl:
        tg, tb, ir = find1(fl, 'thermal_gap'), find1(fl, 'thermal_bridge_width'), find1(fl, 'island_removal_mode')
        if tg: zz.SetThermalReliefGap(MM(float(tg[1])))
        if tb: zz.SetThermalReliefSpokeWidth(MM(float(tb[1])))
        if ir: zz.SetIslandRemovalMode(int(ir[1]))
    b.Add(zz)
for g in find(t, 'gr_line') + find(t, 'gr_arc'):
    if find1(g, 'layer')[1] != 'Edge.Cuts': continue
    if g[0] == 'gr_line':
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*find1(g, 'start')[1:3])); s.SetEnd(P(*find1(g, 'end')[1:3]))
    else:
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(*find1(g, 'start')[1:3]), P(*find1(g, 'mid')[1:3]), P(*find1(g, 'end')[1:3]))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
b.BuildConnectivity()
pcbnew.SaveBoard(os.path.join(out, 'rp2350a_minimal_r4.kicad_pcb'), b)
print('footprints', len(done), 'saved')
