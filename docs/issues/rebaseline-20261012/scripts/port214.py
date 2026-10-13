# Apply the committed SE 2.14 source-port rules (art/sentinel/game_ready_r77/prepare_integration.py:112-131, e21b23a9)
import re, sys, json
from pathlib import Path
src = Path(sys.argv[1])
report = {}
for name in ('FireSiphonerCombat.cs','IconBearerAura.cs','UnitPlacement.cs','VanguardPitchScoop.cs'):
    p = src/name; t = p.read_bytes().decode('utf-8')
    t, n = re.subn(r'(\w+)(->|\.)r_ControllableForPlayerId \| \(\1\2N00000569 << 8\)', r'\1\2r_ControllableForPlayerId', t)
    low = t.count('N0000019A'); t = t.replace('N0000019A', 'r_IsKilledByProjectile')
    assert 'N00000569' not in t, name
    report[name] = {'owner_reads': n, 'N0000019A_refs': low}
    p.write_bytes(t.encode('utf-8'))
for name, reads in {
                    'UnitPlacement.cs': ('unit->r_ControllableForPlayerId != ownerPlayerId', '(int)unit->r_ControllableForPlayerId')}.items():
    p = src/name; t = p.read_bytes().decode('utf-8')
    for old in reads:
        c = t.count(old)
        new = old.replace('(int)', '(byte)') if old.startswith('(int)') else '(byte)' + old
        t = t.replace(old, new)
        report.setdefault(name, {})['byte_preserve:' + old] = c
    p.write_bytes(t.encode('utf-8'))
print(json.dumps(report, indent=1))
