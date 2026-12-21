import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design
prj = sys.argv[1]
NAME = design.PROJECT
d = json.load(open('/usr/share/kicad/template/kicad.kicad_pro'))
d['meta']['filename'] = f'{NAME}.kicad_pro'
def cls(name, clearance, track, via_d=0.6, via_dr=0.3, prio=0):
    return {"name": name, "clearance": clearance, "track_width": track, "via_diameter": via_d, "via_drill": via_dr,
            "uvia_diameter": 0.3, "uvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
            "wire_width": 6, "bus_width": 12, "line_style": 0, "schematic_color": "rgba(0, 0, 0, 0.000)",
            "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": prio}
d['net_settings'] = {
    "classes": [cls("Default", 0.15, 0.2, prio=2147483647), cls("Mains", 2.5, 1.0, 1.2, 0.6, 0), cls("Power", 0.15, 0.4, 0.6, 0.3, 1),
                cls("MDI", 0.15, 0.25, 0.6, 0.3, 2)],
    "meta": {"version": 4}, "net_colors": None, "netclass_assignments": None,
    "netclass_patterns": [{"netclass": "Mains", "pattern": "AC_*"},
                          {"netclass": "Power", "pattern": "+5V"}, {"netclass": "Power", "pattern": "+3V3"},
                          {"netclass": "Power", "pattern": "+1V1"}, {"netclass": "Power", "pattern": "+3.3VA"},
                          {"netclass": "Power", "pattern": "GND"}, {"netclass": "Power", "pattern": "VREG_LX"},
                          {"netclass": "Power", "pattern": "BUCK_SW"},
                          {"netclass": "MDI", "pattern": "ETH_T*"}, {"netclass": "MDI", "pattern": "ETH_R*"}]}
r = d['board']['design_settings']['rules']
r.update({"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.25,
          "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25})
if design.BOARD == 'core':
    r['min_clearance'] = 0.12   # Raspberry Pi's 4.7 uF footprint (copied power section) sets 0.125 mm on its own pads
d['board']['design_settings']['track_widths'] = [0.0, 0.2, 0.25, 0.4, 0.6, 1.0]
d['board']['design_settings']['via_dimensions'] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}]
json.dump(d, open(f'{prj}/{NAME}.kicad_pro', 'w'), indent=2)
open(f'{prj}/{NAME}.kicad_dru', 'w').write('''(version 1)
# Mains (AC_* nets) need creepage to everything low-voltage. 6 mm is the plan-doc figure for reinforced isolation at 120/240 VAC.
# These match net names, not the Mains net class, so they keep working if the project's net classes are ever lost.
(rule "Mains to low voltage"
  (condition "A.NetName == 'AC_*' && B.NetName != 'AC_*' && B.Type != 'Hole'")
  (constraint clearance (min 6mm)))
(rule "Mains to mains"
  (condition "A.NetName == 'AC_*' && B.NetName == 'AC_*'")
  (constraint clearance (min 2.5mm)))
''')
