# Debug renderer: pads/tracks/vias around a point, coloured by net.  /usr/bin/python3 view.py board.kicad_pcb x y half out.png
import sys, pcbnew, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
b = pcbnew.LoadBoard(sys.argv[1]); X, Y, H = map(float, sys.argv[2:5])
T = pcbnew.ToMM
cols = {}
palette = ['#d62728', '#1f77b4', '#2ca02c', '#9467bd', '#ff7f0e', '#8c564b', '#e377c2', '#17becf', '#bcbd22', '#7f7f7f']
def col(n):
    if n == 'GND': return '#555555'
    if n not in cols: cols[n] = palette[len(cols) % len(palette)]
    return cols[n]
fig, ax = plt.subplots(figsize=(11, 11))
for fp in b.GetFootprints():
    for p in fp.Pads():
        v = p.GetPosition()
        if abs(T(v.x) - X) > H + 2 or abs(T(v.y) - Y) > H + 2: continue
        poly = p.GetEffectivePolygon(pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu)
        for i in range(poly.OutlineCount()):
            o = poly.Outline(i)
            pts = [(T(o.CPoint(k).x), T(o.CPoint(k).y)) for k in range(o.PointCount())]
            ax.add_patch(Polygon(pts, closed=True, fc=col(p.GetNetname()), ec='k', lw=0.3, alpha=0.8))
        if p.GetNumber() and len(fp.Pads()) < 70:
            ax.text(T(v.x), T(v.y), p.GetNumber() + ('\n' + p.GetNetname()[:8] if fp.GetReference()[0] in 'CRL' else ''), fontsize=4.5, ha='center', va='center', color='k')
    c = fp.GetPosition()
    if abs(T(c.x) - X) < H and abs(T(c.y) - Y) < H:
        ax.text(T(c.x), T(c.y) - 0.6, fp.GetReference(), fontsize=7, color='k', ha='center')
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        v = t.GetPosition()
        ax.add_patch(Circle((T(v.x), T(v.y)), T(t.GetWidth(pcbnew.F_Cu)) / 2, fc=col(t.GetNetname()), ec='k', lw=0.6))
        ax.add_patch(Circle((T(v.x), T(v.y)), T(t.GetDrillValue()) / 2, fc='w', ec='none'))
    else:
        s, e = t.GetStart(), t.GetEnd()
        ls = '-' if t.GetLayer() == pcbnew.B_Cu else '--'
        ax.plot([T(s.x), T(e.x)], [T(s.y), T(e.y)], ls, color=col(t.GetNetname()), lw=T(t.GetWidth()) * 28, alpha=0.6 if t.GetLayer() == pcbnew.B_Cu else 0.9, solid_capstyle='round')
ax.set_xlim(X - H, X + H); ax.set_ylim(Y + H, Y - H); ax.set_aspect('equal'); ax.grid(True, lw=0.2)
handles = [plt.Line2D([0], [0], color=c, lw=4, label=n) for n, c in cols.items()]
pass
plt.title('solid = B.Cu, dashed = F.Cu')
plt.savefig(sys.argv[5], dpi=100)
