"""Build the JLCPCB panel (three upright boards in one frame) and its order files.

Run this with KiCad 10's own Python after any change to the board, once ../jlcpcb/bom.csv and
../jlcpcb/positions.csv are up to date:

    python3 make_panel.py

It copies the finished copper of ../phone-module-upright.kicad_pcb as it is. Nothing is rerouted and no zone is
refilled, so fill the zones and save the board first. Do not edit the panel board by hand.
"""
import csv
import json
import math
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
BOARD = HERE.parent / "phone-module-upright.kicad_pcb"
PANEL = HERE / "phone-module-upright-panel.kicad_pcb"
ORDER = HERE / "jlcpcb"

COPIES = 3
X0, Y0, BOARD_W, BOARD_H = 100.0, 80.0, 66.0, 25.0   # the single board in its own file
CORNER = 0.6                                         # its corner radius
SLOT = 2.0                                           # routed gap around every board
RAIL = 5.0                                           # frame width JLCPCB asks for
PITCH = BOARD_H + SLOT

# Break-off tabs, only on the short edges: height of each tab's center above the board's top edge.
# These are the places with the fewest parts nearby.
LEFT_TABS, RIGHT_TABS = (3.4, 21.6), (13.4, 20.85)
TAB = 4.0
HOLES, HOLE, HOLE_PITCH = 5, 0.6, 0.95               # JLCPCB: 5 to 8 holes, 0.6 mm, 0.35 to 0.4 mm apart
HOLE_OUT = 0.1                                       # hole centers this far outside the board edge
MILL = 0.8                                           # radius left by the router in inside corners

# The pins of these headers reach past the board's edge, over the next board. Solder them after breaking the panel.
HAND_SOLDERED = ("J101", "J601")

LEFT, TOP = X0 - SLOT - RAIL, Y0 - SLOT - RAIL
RIGHT = X0 + BOARD_W + SLOT + RAIL
BOTTOM = Y0 + (COPIES - 1) * PITCH + BOARD_H + SLOT + RAIL


def nm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))


def tabs():
    """(x of the board edge, y of the tab center, direction away from the board) for every tab"""
    for k in range(COPIES):
        for y in LEFT_TABS:
            yield X0, Y0 + k * PITCH + y, -1
        for y in RIGHT_TABS:
            yield X0 + BOARD_W, Y0 + k * PITCH + y, 1


def contents(board):
    return [*board.GetFootprints(), *board.GetTracks(), *board.Zones(), *board.GetDrawings()]


def copy_boards(panel):
    """Copy everything except the outline. Each copy gets its own nets: P1.GND, P2.GND, ..."""
    for k in range(COPIES):
        source = pcbnew.LoadBoard(str(BOARD))
        move = pcbnew.VECTOR2I(0, pcbnew.FromMM(k * PITCH))
        nets = {}
        for name in map(str, source.GetNetsByName().keys()):
            if name:
                nets[name] = pcbnew.NETINFO_ITEM(panel, f"P{k + 1}.{name}")
                panel.Add(nets[name])
        for item in contents(source):
            if item.GetLayer() == pcbnew.Edge_Cuts:
                continue
            new = pcbnew.BOARD_ITEM.Duplicate(item)
            panel.Add(new)
            new.Move(move)
            if isinstance(new, pcbnew.FOOTPRINT) and new.GetReference() in HAND_SOLDERED:
                for g in [g for g in new.GraphicalItems() if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd)]:
                    new.Delete(g)
                new.SetAllowMissingCourtyard(True)
            pairs = zip(item.Pads(), new.Pads()) if isinstance(item, pcbnew.FOOTPRINT) else [(item, new)]
            for old, copied in pairs:
                if isinstance(old, pcbnew.BOARD_CONNECTED_ITEM) and old.GetNetname():
                    copied.SetNet(nets[old.GetNetname()])


def cutouts():
    """The routed slots: the inside of the frame less the boards and the tabs."""
    boards = [box(X0, Y0 + k * PITCH, X0 + BOARD_W, Y0 + k * PITCH + BOARD_H).buffer(-CORNER).buffer(CORNER, 32)
              for k in range(COPIES)]
    bridges = [box(min(x - s * .3, x + s * (SLOT + .3)), y - TAB / 2, max(x - s * .3, x + s * (SLOT + .3)), y + TAB / 2)
               for x, y, s in tabs()]
    inside = box(LEFT + RAIL, TOP + RAIL, RIGHT - RAIL, BOTTOM - RAIL)
    slots = inside.difference(unary_union(boards + bridges)).buffer(-MILL, 32).buffer(MILL, 32).difference(unary_union(boards))
    return [slots] if slots.geom_type == "Polygon" else list(slots.geoms)


def add_outline(panel):
    def line(a, b):
        s = pcbnew.PCB_SHAPE(panel, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(nm(*a)); s.SetEnd(nm(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(.1)); panel.Add(s)
    frame = box(LEFT, TOP, RIGHT, BOTTOM).buffer(-1).buffer(1, 16)
    rings = [frame.exterior]
    for slot in cutouts():
        rings += [slot.exterior, *slot.interiors]
    for ring in rings:
        points = [ring.coords[0]]
        for p in ring.simplify(.0005).coords[1:]:
            if math.dist(p, points[-1]) > .01:
                points.append(p)
        points[-1] = points[0]
        for a, b in zip(points, points[1:]):
            line(a, b)


def pad(footprint, x, y, size, drill=None, layer=None):
    p = pcbnew.PAD(footprint)
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(nm(size, size))
    if drill:
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetDrillSize(nm(drill, drill)); p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); layers = pcbnew.LSET(); layers.AddLayer(layer)
        layers.AddLayer(pcbnew.F_Mask if layer == pcbnew.F_Cu else pcbnew.B_Mask); p.SetLayerSet(layers)
        p.SetLocalSolderMaskMargin(pcbnew.FromMM(.5)); p.SetLocalClearance(pcbnew.FromMM(.5))
    footprint.Add(p); p.SetPosition(nm(x, y))


def frame_part(panel, name, x, y):
    f = pcbnew.FOOTPRINT(panel)
    f.SetReference(name); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetPosition(nm(x, y))
    f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    f.SetAllowMissingCourtyard(True)
    panel.Add(f)
    return f


def add_frame_parts(panel):
    for i, (x, y, s) in enumerate(tabs(), 1):
        f = frame_part(panel, f"TAB{i}", x, y)
        for j in range(HOLES):
            pad(f, x + s * HOLE_OUT, y + (j - (HOLES - 1) / 2) * HOLE_PITCH, HOLE, HOLE)
    # tooling holes in the corners, three fiducials on each face, 3.85 mm from the panel's edge
    for i, (x, y) in enumerate([(x, y) for x in (LEFT + 2.5, RIGHT - 2.5) for y in (TOP + 2.5, BOTTOM - 2.5)], 1):
        pad(frame_part(panel, f"TOOL{i}", x, y), x, y, 2, 2)
    for face, layer in (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu)):
        for i, (x, y) in enumerate([(LEFT + 3.85, TOP + 10), (RIGHT - 3.85, TOP + 10), (LEFT + 3.85, BOTTOM - 10)], 1):
            pad(frame_part(panel, f"FID{face}{i}", x, y), x, y, 1, layer=layer)
    for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        t = pcbnew.PCB_TEXT(panel)
        t.SetText(f"Phone line module, upright, rev A: panel of {COPIES}"); t.SetLayer(layer); t.SetMirrored(layer == pcbnew.B_SilkS)
        t.SetTextSize(nm(1.5, 1.5)); t.SetTextThickness(pcbnew.FromMM(.2)); t.SetPosition(nm((LEFT + RIGHT) / 2, TOP + RAIL / 2))
        panel.Add(t)


def write_rules():
    """Same design rules as the board, with the net classes given to every copy's nets."""
    project = json.loads(BOARD.with_suffix(".kicad_pro").read_text())
    nets = project["net_settings"]
    nets["netclass_patterns"] = [{"netclass": p["netclass"], "pattern": f"P{k + 1}.{p['pattern']}"}
                                 for k in range(COPIES) for p in nets["netclass_patterns"]]
    severities = project["board"]["design_settings"]["rule_severities"]
    severities["lib_footprint_issues"] = severities["lib_footprint_mismatch"] = "ignore"   # the panel has no library
    project["meta"]["filename"] = PANEL.with_suffix(".kicad_pro").name
    PANEL.with_suffix(".kicad_pro").write_text(json.dumps(project, indent=2) + "\n")
    shutil.copy(BOARD.with_suffix(".kicad_dru"), PANEL.with_suffix(".kicad_dru"))


def write_tables():
    """Parts list and position file for the whole panel. Part C101 becomes C101_1, C101_2, C101_3."""
    names = lambda s: [f"{r}_{k + 1}" for r in re.split(r",\s*", s) for k in range(COPIES)]
    single = HERE.parent / "jlcpcb"
    for file in ("bom.csv", "positions.csv"):
        with open(single / file, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        out = []
        for row in rows:
            if file == "bom.csv":
                out.append({**row, "Designator": ", ".join(names(row["Designator"])), "Quantity": int(row["Quantity"]) * COPIES})
            else:
                out += [{**row, "Designator": name, "Mid Y": f"{float(row['Mid Y']) - k * PITCH:.6g}"}
                        for k, name in enumerate(names(row["Designator"]))]
        with open(ORDER / file, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, rows[0].keys()); writer.writeheader(); writer.writerows(out)


def write_fabrication():
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask", "--no-x2",
                        "-o", tmp, str(PANEL)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
                        "-o", tmp + "/", str(PANEL)], check=True, stdout=subprocess.DEVNULL)
        with zipfile.ZipFile(ORDER / "Phone_line_module_upright_panel_A.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(Path(tmp).iterdir()):
                if f.suffix != ".gbrjob":
                    z.write(f, f.name)


if __name__ == "__main__":
    ORDER.mkdir(exist_ok=True)
    panel = pcbnew.LoadBoard(str(BOARD))     # keeps the layers and board settings
    for item in contents(panel):
        panel.Delete(item)
    title = panel.GetTitleBlock()
    title.SetTitle(f"{title.GetTitle()}, panel of {COPIES}")
    panel.SetTitleBlock(title)
    copy_boards(panel)
    add_outline(panel)
    add_frame_parts(panel)
    pcbnew.SaveBoard(str(PANEL), panel)
    write_rules()
    write_tables()
    write_fabrication()
    print(f"{COPIES} boards, panel {RIGHT - LEFT:g} x {BOTTOM - TOP:g} mm")
