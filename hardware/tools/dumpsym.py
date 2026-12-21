import sys
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from libload import *
for spec in sys.argv[1:]:
    lib,name=spec.split(':')
    s=get_symbol(f'{LIBDIR}/{lib}.kicad_sym',name)
    print('==',spec,'FP=',prop(s,'Footprint'))
    print('  ', ' | '.join(f"{p['num']}:{p['name']}:{p['type'][:3]}{'H' if p['hidden'] else ''}" for p in pins(s)))
