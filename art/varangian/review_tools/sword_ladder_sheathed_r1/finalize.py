"""Record only inspected pending-review evidence; preserve shared ledger rows."""
import json,subprocess,sys,datetime
from common import *
assert REVISION=='r2'
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
v=json.loads((OUT/'visual_review.json').read_text());assert v['candidate_sha256']==r['candidate_sha256'] and len(v['inspected_banks'])==18
progress=json.loads((OUT/'progress.json').read_text());assert progress['status'] in ('packaged_pending_visual_review','visually_inspected_pending_author')
checks=json.loads((OUT/'native_checks.json').read_text());assert checks['frame_count']==145 and not checks['issues']
videos=json.loads((OUT/'video_checks.json').read_text());assert len(videos)==3 and all(x['decoded_timing_table_sample_count']==145 and x['constant_fps']==30 for x in videos.values())
progress.update(status='visually_inspected_pending_author',visual_review=str(OUT/'visual_review.json'));record('progress.json',progress)
append=' October9 sheath/four-limb R2: original sword fitted to left-hip scabbard, both hands and feet climb. All145 actual new-gear/body/cloth/ladder/floor frames clear; original asset/rest and40 finger preservation retained. All435 native game/quarter/side samples self-inspected and exact30fps clips packaged. Cloak fitting remains unresolved (current torso contacts changed with shoulder skinning; pinned velocity residual inherited). Author review pending; no export/install. See art/varangian/review_tools/sword_ladder_sheathed_r1/REVIEW.md.'
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args]).decode('utf-8')
head_board=git('show','HEAD:PROJECT_WORK_ITEMS.json');board=json.loads(head_board)
item=next(i for p in board['deliverables'] for i in p['items'] if i['id']=='U-VAR-01');old=item['evidence'];new=old+append if 'October9 sheath/four-limb R2:' not in old else old
old_value=json.dumps(old,ensure_ascii=False)
new_value=json.dumps(new,ensure_ascii=False)
checklist='art/varangian/CHECKLIST_SWORD_SHIELD.md';old_check=next(l for l in git('show','HEAD:'+checklist).splitlines() if l.startswith('| 9 |'))
new_check='| 9 | Ladder climb | none | [Sheathed four-limb R2](review_tools/sword_ladder_sheathed_r1/REVIEW.md): both hands/feet climb; sword in fitted left-hip sheath, shield on back,30-degree lean, ascent and no ground shadow; complete three-view native clips | New equipment clears all145 frames; self-inspected for author review. Cloak fitting and pinned velocity unresolved; no automatic approval | Author review of sheath/four-limb motion; correct cloak fitting/loop before promotion; runtime route separate | [ ] |'
work='2026-10-09 Sol sheathed climb R2: fitted actual sword into Vanguard-derived left-hip scabbard; restored R94 right climbing chain on original65-bone/finger look. R1 torso-fit and masked-feet checker failures preserved. R2 all145 actual gear/body/arms/cloak/ladder/floor samples clear, complete435 native three-view banks self-inspected, exact30fps clips packaged. Cloak torso/shield contacts and pinned velocity remain open; no author approval, export, game/runtime/desktop or installation. Evidence art/varangian/review_tools/sword_ladder_sheathed_r1/REVIEW.md; unrelated shared work retained.'
spec=dict(whole=[p.relative_to(ROOT).as_posix() for p in sorted(H.iterdir()) if p.suffix in ('.py','.md')],rows=[dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[old_value,new_value]]),dict(path=checklist,after=None,text='',replace=[[old_check,new_check]]),dict(path='WORK_LOG.md',after=None,text=work)])
record('final_commit_spec.json',spec);msg=OUT/'final_commit_message.txt';msg.write_text('Varangian: record complete sheathed climb preview, author review pending\n')
subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(OUT/'final_commit_spec.json'),str(msg)],check=True)
# Generate shared board view as required, but commit ONLY the owned U-VAR-01 line.
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],check=True)
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],check=True)
old_issues=next(l for l in git('show','HEAD:ISSUES.md').splitlines() if l.startswith('| U-VAR-01 -'))
new_issues=next(l for l in (ROOT/'ISSUES.md').read_text().splitlines() if l.startswith('| U-VAR-01 -'))
record('issues_commit_spec.json',dict(whole=[],rows=[dict(path='ISSUES.md',after=None,text='',replace=[[old_issues,new_issues]])]))
# --render already applied OUR line in the working tree. Restore only that line
# to its HEAD baseline so rowcommit can apply the same edit to all three versions.
# Every other rendered/foreign row and outside-section byte stays untouched.
issue_path=ROOT/'ISSUES.md';raw=issue_path.read_bytes();newline=b'\r\n' if b'\r\n' in raw else b'\n'
current=new_issues.encode();baseline=old_issues.encode();assert raw.count(current)==1
issue_path.write_bytes(raw.replace(current,baseline,1))
subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(OUT/'issues_commit_spec.json'),str(msg)],check=True)
