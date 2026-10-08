"""Keep shared-checkout commit scoped to this action and two owned evidence rows."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=(HERE.parent/'javelin_sprint_counts_r117/commit_owned.py').read_text(encoding='utf-8')
start=s.index('own = [');end=s.index('\nmarker = ',start)
s=s[:start]+"""own = [
    'art/vanguard/animation_review/victory_r118',
    'art/vanguard/animation_review/JAVELIN_COUNT_REVIEW_DIRECTION.md',
    'art/vanguard/APPROVALS.md',
    'art/vanguard/animation_review/CURRENT_REVIEW.json',
    'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md'
]"""+s[end:]
s=s.replace('Vanguard reduced-count sprint R117 and R116 approval','Vanguard actual Hoplite celebration R118')
start=s.index('newrow = ');end=s.index('\nworklog.write_bytes',start)
s=s[:start]+"newrow = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard actual Hoplite celebration R118 | art/vanguard/animation_review/victory_r118/, owned approval/checklist rows and U-VAN-02/03 evidence | PROPOSED full-body B3 celebration on preserved current sword/shield appearance; saved/contact/material checks passed; author review and native/export/game work pending |'"+s[end:]
start=s.index('evidence = ');end=s.index("\nshared = ",start)
s=s[:start]+"""owned_ids = ('U-VAN-02', 'U-VAN-03')
evidence = {i['id']: i['evidence'] for p in board['deliverables'] if p['id'] == 'U-VAN' for i in p['items'] if i['id'] in owned_ids}
issue = {key: next(r for r in (REPO / 'ISSUES.md').read_bytes().splitlines() if r.startswith(('| ' + key + ' - ').encode())) for key in owned_ids}"""+s[end:]
start=s.index("    if path == 'ISSUES.md':");end=s.index('\nhead = ',start)
s=s[:start]+"""    if path == 'ISSUES.md':
        for key in owned_ids:
            rows = [r for r in raw.splitlines() if r.startswith(('| ' + key + ' - ').encode())]
            assert len(rows) == 1
            raw = raw.replace(rows[0], issue[key], 1)
        return raw
    data = json.loads(raw)
    for i in next(p['items'] for p in data['deliverables'] if p['id'] == 'U-VAN'):
        if i['id'] in evidence:
            i['evidence'] = evidence[i['id']]
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\\n').encode()
"""+s[end:]
s=s.replace("prefix='vanguard-r117-'", "prefix='vanguard-r118-'")
s=s.replace('art(vanguard): approve walk variants and review reduced-count sprint','art(vanguard): review actual Hoplite celebration on current sword kit')
start=s.index('Record exact R116 author approval.');end=s.index('\\n\\nAgent:',start)
s=s[:start]+'Capture actual B3 body poses through the Hoplite renderer. Preserve full body key transforms on the original-rest Vanguard display rig, current fists, gear and appearance. Complete saved asset and sampled contact checks plus full two-view review passed; interpolated motion, idle transition/native routing and author approval remain distinct. Record sprint-count verdict and end redundant count-only author previews. No export or installation.'+s[end:]
assert not (HERE/'commit_owned.py').exists()
(HERE/'commit_owned.py').write_text(s,encoding='utf-8')
print('R118 isolated staged-tree helper prepared; only U-VAN-02/03 evidence shared.')
