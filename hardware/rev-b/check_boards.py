"""Check the three rev B boards as one circuit. Reads the .kicad_pcb files and changes nothing on them.

  python3 check_boards.py        # needs KiCad's Python (pcbnew)
  python3 check_boards.py --update-super-slic path/to/super-slic-double-sided.kicad_pcb

1. Every connector pin lands on the same pin number of the other board, and carries the same net.
2. The boards joined at their connectors have the same connections as the designs they came from: the double-sided
   super-slic, and rev A's main board plus core card. Only the differences listed in EXPECTED are allowed.

The super-slic board is in its own repository (github.com/lennyitb/super-slic), so its connections are saved here in
super-slic-nets.json. Use --update-super-slic to save them again if rev B should follow a newer super-slic.

Run it after any change to a schematic or board. It does not replace KiCad's own ERC and DRC on each board.
"""
import collections
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN, NET, LINE = (os.path.join(HERE, n, n + '.kicad_pcb') for n in ('main-board', 'network-card', 'line-card'))
OLD = os.path.join(HERE, '..')
SUPER_SLIC = os.path.join(HERE, 'super-slic-nets.json')   # net name -> pads such as "R304.1"
PLUGS = ('J10', 'J12', 'J13')

# Card position (mm) -> main board position (mm). The J10 rows are compared by their distance from pin 1.
PLACE = {'J10': (NET, lambda x, y: (x - 5.5, y + 9.25)),
         'J12': (LINE, lambda x, y: (283 - x, 82.22)),
         'J13': (LINE, lambda x, y: (283 - x, 82.22))}
SAME = {('ETH_CT', '+3.3VA')}   # main board name, card name

# Differences made on purpose, as sets of pads that used to share one net.
EXPECTED = {
    frozenset({'R24.2', 'R25.2'}): 'Ethernet receive center tap has a capacitor on each board (C43, C44)',
    frozenset({'C43.1', 'J3.R5'}): 'Ethernet receive center tap has a capacitor on each board (C43, C44)',
    frozenset({'U1.17'}): 'rev B keeps 4-bit microSD (DAT1); rev A gave that pin to its audio codec',
    frozenset({'U1.18'}): 'rev B keeps 4-bit microSD (DAT2); rev A gave that pin to its audio codec',
    frozenset({'U1.34'}): 'rev B keeps microSD card detect; rev A gave that pin to its audio codec',
    frozenset({'C513.2'}): 'C513 goes to +2V5 instead of GND, so ground differences between boards cancel',
}


def pads(board, ref):
    f = board.FindFootprintByReference(ref)
    return {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNetname()) for p in f.Pads()}


def nets(board):
    return {(f.GetReference(), p.GetNumber()): p.GetNetname() for f in board.GetFootprints() for p in f.Pads()
            if p.GetNumber() and p.GetNetname() and not p.GetNetname().startswith('unconnected')}


def save_super_slic(path):
    by_net = collections.defaultdict(list)
    for (ref, pin), net in nets(pcbnew.LoadBoard(path)).items():
        by_net[net].append(f'{ref}.{pin}')
    with open(SUPER_SLIC, 'w') as f:
        json.dump({n: sorted(p) for n, p in sorted(by_net.items())}, f, indent=1)
        f.write('\n')


def load_super_slic():
    with open(SUPER_SLIC) as f:
        return {tuple(pad.split('.')): net for net, pads in json.load(f).items() for pad in pads}


def join(boards, plugs):
    """One net name per pad after plugging the boards together."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            a = parent[a]
        return a

    tables = [nets(b) for b in boards]
    for i, t in enumerate(tables):
        for (ref, pin), n in t.items():
            if ref in plugs:
                parent[find((i, n))] = find((ref, pin))
    return {k: find((i, n)) for i, t in enumerate(tables) for k, n in t.items() if k[0] not in plugs}


def differences(new, old):
    both = set(new) & set(old)
    for a, b, word in ((old, new, 'split'), (new, old, 'joined')):
        groups = collections.defaultdict(lambda: collections.defaultdict(set))
        for k in both:
            groups[a[k]][b[k]].add('.'.join(k))
        for g in groups.values():
            for part in sorted(g.values(), key=len)[:-1]:
                yield word, frozenset(part), max(g.values(), key=len)


def main():
    load = {p: pcbnew.LoadBoard(p) for p in (MAIN, NET, LINE)}
    bad = 0
    for ref in PLUGS:
        path, place = PLACE[ref]
        m, c = pads(load[MAIN], ref), pads(load[path], ref)
        for n in sorted(set(m) | set(c), key=int):
            if n not in m or n not in c:
                print(f'{ref}.{n} is missing on one board')
                bad += 1
                continue
            x, y = place(*c[n][:2])
            if abs(x - m[n][0]) > .05 or abs(y - m[n][1]) > .05:
                print(f'{ref}.{n} does not line up: main board ({m[n][0]:.2f}, {m[n][1]:.2f}), card ({x:.2f}, {y:.2f})')
                bad += 1
            if m[n][2] != c[n][2] and (m[n][2], c[n][2]) not in SAME:
                print(f'{ref}.{n} is {m[n][2]} on the main board and {c[n][2]} on the card')
                bad += 1
        print(f'{ref}: {len(m)} pins compared')
    new = join([load[p] for p in (MAIN, NET, LINE)], PLUGS)
    lb = lambda *a: pcbnew.LoadBoard(os.path.join(OLD, *a))
    olds = {'super-slic': load_super_slic(),
            'rev A': join([lb('slic-wart', 'slic-wart.kicad_pcb'), lb('slic-wart-core', 'slic-wart-core.kicad_pcb')], ('J10',))}
    for name, old in olds.items():
        for word, part, rest in differences(new, old):
            if part in EXPECTED:
                print(f'{name}: expected: {EXPECTED[part]}')
            else:
                print(f'{name}: {word}: {sorted(part)[:8]} against {sorted(rest)[:8]}')
                bad += 1
        print(f'{name}: {len(set(new) & set(old))} pads compared')
    print('PROBLEMS:' if bad else 'OK', bad or '')
    return bool(bad)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--update-super-slic':
        save_super_slic(sys.argv[2])
    elif len(sys.argv) > 1:
        sys.exit(__doc__)
    sys.exit(main())
