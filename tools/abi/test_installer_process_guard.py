"""Exercise the production process guard; only the read-only OS query is stubbed."""
import argparse
import importlib.util
import json
import os
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--baseline-red', action='store_true')
a = ap.parse_args()
spec = importlib.util.spec_from_file_location('installer', Path(__file__).with_name('install_abi_migration.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

offline = '''"C:\\runtime\\pwsh.exe" -NoProfile -Command "@'
plan['installer']='art/sentinel/game_ready_r82/install.py'
'@ | & python.exe -; & python.exe art/sentinel/game_ready_r82/export.py --out render-output"'''
cases = [
    ('offline here-string filename', offline, 'pwsh.exe', False),
    ('expandable here-string remains conservative', offline.replace("@'", '@"').replace("'@", '"@'), 'pwsh.exe', True),
    ('direct Python install', 'python.exe "C:/tools/install_abi_migration.py" --game game', 'python.exe', True),
    ('direct PowerShell install', 'pwsh.exe -File "C:/tools/install.ps1" -GamePath game', 'pwsh.exe', True),
    ('direct rollback', 'python.exe C:/tools/rollback_abi_migration.py --receipt receipt', 'python.exe', True),
    ('installer after literal data', offline[:-1] + '; & python.exe C:/tools/install.py --game game"', 'pwsh.exe', True),
    ('dynamic evaluation remains conservative', offline.replace('| & python.exe -', '| Invoke-Expression'), 'pwsh.exe', True),
    ('installer before literal data', offline.replace('-Command "', '-Command "& python.exe C:/tools/install.py; '), 'pwsh.exe', True),
    ('non-PowerShell command stays conservative', offline, 'python.exe', True),
    ('unterminated here-string stays conservative', 'pwsh.exe -Command "@\'\ninstall.py', 'pwsh.exe', True),
    ('unrelated renderer', 'blender.exe --background scene.blend --python export.py', 'blender.exe', False),
]
passed = []
original_query = m.pwsh
try:
    for name, cmd, image, must_refuse in cases[:1] if a.baseline_red else cases:
        rows = [{'Id': os.getpid(), 'Parent': 0, 'Name': 'python.exe', 'Cmd': 'test'},
                {'Id': os.getpid() + 100000, 'Parent': 0, 'Name': image, 'Cmd': cmd}]
        m.pwsh = lambda script, rows=rows: json.dumps(rows)
        refused = False
        try:
            m.no_other_installer()
        except SystemExit as e:
            assert str(e).startswith('REFUSED: another installer'), str(e)
            refused = True
        if a.baseline_red:
            assert refused, 'Original false-positive was not reproduced'
            passed.append({'case': name, 'baselineFalsePositiveReproduced': True})
        else:
            assert refused == must_refuse, (name, refused, must_refuse)
            passed.append({'case': name, 'refused': refused})
    if not a.baseline_red:
        rows = [{'Id': os.getpid(), 'Parent': 42, 'Name': 'python.exe', 'Cmd': 'install.py'},
                {'Id': 42, 'Parent': 0, 'Name': 'pwsh.exe', 'Cmd': 'pwsh.exe -File install.ps1'}]
        m.pwsh = lambda script: json.dumps(rows)
        m.no_other_installer()
        passed.append({'case': 'own installer ancestors remain excluded', 'refused': False})
finally:
    m.pwsh = original_query
a.out.write_text(json.dumps({'passed': True, 'baselineRed': a.baseline_red, 'cases': passed,
    'boundary': 'Actual production no_other_installer; only OS inventory query stubbed. No process launched/stopped, no game or lock writes. Shared lock/closed-game/target hashes/protected inventory remain separate gates.'}, indent=2) + '\n')
print('PASS', len(passed), 'production process-guard cases; baselineRed=', a.baseline_red)
