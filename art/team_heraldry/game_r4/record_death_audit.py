"""Prepare an isolated row commit for the Sentinel report; never render foreign rows."""
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('D:/CodexArtWork/team-heraldry-game-r4')
evidence = OUT / 'sentinel_death'
receipt = json.loads((evidence / 'compiled_route_checks.json').read_bytes())
assert receipt['passed'] and receipt['cases'] == 7000
dest = HERE / 'sentinel_death'
dest.mkdir(exist_ok=True)
(dest / 'compiled_route_checks.json').write_text(json.dumps(receipt, indent=2) + '\n')
capture = json.loads((evidence / 'capture.json').read_bytes())
assert all(not r.get('changed_during_capture') and not r.get('missing') for r in capture['files'].values())
summary = {k: capture[k] for k in ('collected_utc', 'source_commit', 'report', 'session_boundary')}
summary['capture_sha256'] = hashlib.sha256((evidence / 'capture.json').read_bytes()).hexdigest()
summary['preserved_files'] = len(capture['files'])
summary['assembly_sha256'] = receipt['installedSHA256']
summary['sheet_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in evidence.glob('installed_*.png')}
summary['status'] = 'Open author live report; no missing export reproduced; no correction installed'
summary['clarification'] = 'Backward with bow'
summary['observed'] = 'Installed arrow and blood present in all seven banks/eight final facings; actual compiled selectors retain all7000 death/corpse cases.'
summary['hypotheses'] = ['Live clipping/fade', 'Visibility at game scale', 'Session/asset lifecycle or later renderer overwrite']
summary['unverified'] = 'Actual live final output and causal reproduction; observer prepared only, source motion preserved'
(dest / 'incident.json').write_text(json.dumps(summary, indent=2) + '\n')

item = {'id': 'U-SEN-12', 'title': 'Arrow-death arrow and blood visibility',
        'status': 'open', 'required': True,
        'evidence': '2026-10-11 author reports missing chest arrow and possibly blood on backward bow death. art/team_heraldry/game_r4/sentinel_death/README.md records exact Units0.1.68/Sentinel atlas/log capture:70 stable files. Installed final arrow sprites visibly retain arrow/blood in all7 banks/8 facings. Actual compiled installed selectors pass7000 complete death/corpse cases from shooting. Live symptom not reproduced at the native/Unity boundary; bounded final-assignment/clipping/fade observer prepared for R4, not installed. No speculative motion/attachment edit, no game write; source approvals preserved. Diagnosis and author live verdict OPEN.',
        'acceptance': 'Author verifies backward bow death with visible chest arrow and final blood on the corrected exact installation; trace actual selected frame/material/cutoff/fade and preserve approved motion, corpse timing, other actions and units.'}
board = json.loads((ROOT / 'PROJECT_WORK_ITEMS.json').read_bytes())
parent = next(p for p in board['deliverables'] if p['id'] == 'U-SEN')
assert not any(i['id'] == item['id'] for i in parent['items'])
parent['items'].insert(1, item)
spec = importlib.util.spec_from_file_location('owned_row_renderer', ROOT / 'tools/project_work_items.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
line = next(s for s in renderer.render(board).decode().splitlines() if s.startswith('| U-SEN-12 -'))
anchor = '        {\n          "id": "U-SEN-01",'
insert = '\n'.join('        ' + s for s in json.dumps(item, ensure_ascii=False, indent=2).splitlines()) + ',\n' + anchor
whole = ['art/team_heraldry/game_r4/render_sentinel.py',
         'art/team_heraldry/game_r4/finish_group.py', 'art/team_heraldry/game_r4/finish_available.py',
         'art/team_heraldry/game_r4/sentinel_death_audit.py', 'art/team_heraldry/game_r4/record_death_audit.py',
         'runtime/team-heraldry/HeraldryRuntime.csproj', 'runtime/team-heraldry/SpriteArtwork.cs',
         'runtime/team-heraldry/SentinelDeathDiagnostics.cs', 'runtime/team-heraldry/tools/Graft.cs']
whole += [p.relative_to(ROOT).as_posix() for p in dest.iterdir() if p.is_file()]
whole += [p.relative_to(ROOT).as_posix() for p in (ROOT / 'runtime/team-heraldry/tests').glob('*')
          if p.is_file() and p.name in ('RuntimeChecks.cs', 'RuntimeChecks.csproj', 'UnityBoundary.cs',
                                       'InstalledSentinelDeaths.cs', 'InstalledSentinelDeaths.csproj')]
claim = '2026-10-11 Sol CLAIM Sentinel arrow-death regression: author reports chest arrow absent and possibly blood. Own art/team_heraldry/game_r4/sentinel_death_audit.py and sentinel_death incident/evidence only; preserve installed .68 provider, full Sentinel bank and current session log before correction. Audit approved R57 attachment through R66 export, actual native death/corpse selection and final sprite. Preserve approved motion and every other unit/runtime behavior; no game launch/desktop. Color R4 test export remains active, standard provisional.'
result = '2026-10-11 Sol Sentinel arrow-death audit PROPOSED/open: actual70-file .68/atlas/log capture stable;56 installed final sprites retain arrow and blood;7000 actual compiled selector cases preserve full death/corpse routing. Author confirms backward bow death; live visibility failure remains unlocalized. Bounded final-assignment observer (slot/bank/facing/cutoff/fade/rect/PPU,64 lines maximum) and30 actual source checks prepared, not installed. Approved motion/attachments and every other compiled behavior retained. R4 render queues resumed from completed groups in hidden detached helpers; immutable Sentinel geometry cache reuses approved poses/shadows with original source/camera/mask/pose guards intact. No R4 game write, standard/live verdict OPEN.'
rows = [{'path': 'PROJECT_WORK_ITEMS.json', 'text': '', 'replace': [[anchor, insert]]},
        {'path': 'ISSUES.md', 'after': '| U-SEN-11 -', 'text': line},
        {'path': 'WORK_LOG.md', 'text': claim + '\n' + result}]
(OUT / 'death_rowcommit_spec.json').write_text(json.dumps({'whole': whole, 'rows': rows}, indent=2))
(OUT / 'death_rowcommit_message.txt').write_text('Audit Sentinel arrow death and preserve color export progress\n')
print('Prepared', len(whole), 'owned files and3 isolated ledger rows')
