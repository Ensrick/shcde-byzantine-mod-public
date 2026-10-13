# FWP-U-36 / FWP-D2-01 / FWP-D1-02 offline log + installed-byte check (read-only).
# Usage: py -3 -I fwp_u36_d201_d102_logcheck.py <repo> <game>
# Reads the two preserved author-session logs, counts every acceptance / failure / use-time
# pattern, prints the cited lines, and re-hashes the five installed plugin folders against the
# receipt hashes recorded in ISSUES.md. Writes nothing.
import hashlib, sys
from pathlib import Path

repo = Path(sys.argv[1]); game = Path(sys.argv[2])
logs = {
    '19:06 (21519866)': repo / '_work/critical-20261012/evidence-1906/LogOutput.log',
    '20:43 (0ADBC14B)': repo / '_work/critical-20261012/evidence-2043/LogOutput.log',
}
patterns = {
    'must be 0 (U-36)': ['declares no GUID'],
    'must be 0 (D2-01)': ['conflict at RVA', '[HYBRID] startup inactive', '[HYBRID] failed closed'],
    'must be 0 (D1-02)': ['Path is empty', 'Armorer UI startup failed', 'Medium goods startup failed',
                          'Fish Market extension disabled', 'Fish market disabled',
                          'Medium native market integration disabled', 'Armorer native controls unavailable'],
    'expected (positive)': ['[HYBRID] loaded version=0.1.4', '[HYBRID] controller coexistence',
                            '[HYBRID] controller-installed version=0.1.4', '[HYBRID] Border Rider exact identity owner ready',
                            'Loading [Border Rider approved action bank 0.1.1]', '[BR_R138] startup refused',
                            'Armorer native GUI ready', 'Medium market attached to native mode 57',
                            'medium_goods stage=hooks', 'medium_goods stage=scenario_ui',
                            'Fishing Wharf runtime enabled', 'Fish entry attached to native Market',
                            'Mod has no info.json', 'Mod has no sprite logo', 'ABI guard: all 29'],
    'use-time (play evidence)': ['[HYBRID] melee-decision', '[HYBRID] native-melee-observed', '[HYBRID] melee-path',
                                 'Armorer panel shown', 'Medium native trade panel requested',
                                 'Medium native trade panel bound', 'THEME_MAP_BEGIN', 'placed in the editor'],
}
for name, p in logs.items():
    b = p.read_bytes(); lines = b.decode('utf-8', 'replace').splitlines()
    print(f'== {name} {p.name} sha256={hashlib.sha256(b).hexdigest()} lines={len(lines)}')
    for group, pats in patterns.items():
        for pat in pats:
            hits = [i + 1 for i, l in enumerate(lines) if pat in l]
            print(f'  [{group}] {pat!r}: {len(hits)}' + (f' at {hits[:6]}' if hits and len(hits) <= 6 else ''))
    last_br = max([i + 1 for i, l in enumerate(lines) if 'Border Rider' in l or '[HYBRID]' in l] or [0])
    print(f'  last line naming Border Rider or [HYBRID]: {last_br}')
    placed = {}
    for l in lines:
        if 'placed in the editor' in l:
            u = l.split('] ', 1)[-1].split(' placed', 1)[0]
            placed[u] = placed.get(u, 0) + 1
    print(f'  editor placements by unit (Byzantine units plugin): {placed}')
    noinfo = [l.split('plugins\\', 1)[-1].split(']', 1)[0] for l in lines if 'Mod has no info.json' in l]
    print(f'  folders without info.json: {noinfo}')

receipts = {   # installed hash per ISSUES.md FWP-U-36 / FWP-D2-01 / FWP-D1-02 receipts (full DLL hashes, info.json prefixes)
    'ByzantineMountedHybrid/ByzantineMountedHybrid.dll': '4CDCF0641EE196C136A74267FA3CE1626E03727AC7A712F9253E72FD1C8D8D84',
    'ByzantineMountedHybrid/info.json': '4E9C1E0E',
    'ByzantineBorderRiderActions/ByzantineBorderRiderActions.dll': 'CCC69AA48D0866CCE8F118533930A637FED0C35CE2A86EBB8E6BD3BAB3A85559',
    'ByzantineBorderRiderActions/info.json': '4C5F6785',
    'ByzantineArmorerUI/ByzantineArmorerUI.dll': 'BE1DE023',
    'ByzantineArmorerUI/info.json': '9FE5A37E',
    'ByzantineGoodsIntegration/ByzantineGoodsIntegration.dll': 'E39ABDD2',
    'ByzantineGoodsIntegration/info.json': '867CE5D6',
    'ByzantineNaval/ByzantineNaval.dll': 'A8CDE536CF27A16AB5069377C603E3226CF35830236B93ABEBE61130E12B5673',
    'ByzantineNaval/info.json': '9D4A434D',
}
print('== installed bytes vs receipts (read-only)')
for rel, want in receipts.items():
    h = hashlib.sha256((game / 'BepInEx/plugins' / rel).read_bytes()).hexdigest().upper()
    print(f'  {rel}: {h[:8]} {"MATCH" if h.startswith(want) else "MISMATCH want " + want[:8]}')
asm = game / 'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'
print(f'  Assembly-CSharp.dll: {hashlib.sha256(asm.read_bytes()).hexdigest()[:8]} (pin bc8b6a39)')
j = (game / 'BepInEx/byzantine-install-journal.jsonl').read_text(encoding='utf-8').splitlines()
names = [r.split('/')[0] for r in receipts]
touch = [i + 1 for i, l in enumerate(j) if i + 1 > 327 and any(n in l for n in names)]
print(f'  journal lines={len(j)}; lines after 327 naming one of the five folders: {touch}')
