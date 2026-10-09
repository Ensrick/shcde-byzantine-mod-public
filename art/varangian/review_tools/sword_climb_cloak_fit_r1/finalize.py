"""Commit only the completed, inspected, pending-author cloak review evidence."""
import json,subprocess,sys
from common import *
assert REVISION=='r25'
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
v=json.loads((OUT/'visual_review.json').read_text());assert v['candidate_sha256']==r['candidate_sha256'] and len(v['inspected_banks'])==18 and len(v['inspected_angles'])==20
p=json.loads((OUT/'review_progress.json').read_text());assert p['status']=='packaged_pending_visual_inspection'
for name in ('native_checks','cloth_checks','shield_checks'):
 c=json.loads((OUT/(name+'.json')).read_text());assert c['candidate_sha256']==r['candidate_sha256'] and not c['issues']
loop=json.loads((OUT/'loop_checks.json').read_text());assert loop['position_within_2mm'] and loop['velocity_within_2mm']
videos=json.loads((OUT/'video_checks.json').read_text());assert len(videos)==3 and all(x['decoded_timing_table_sample_count']==145 and x['constant_fps']==30 for x in videos.values())
p.update(status='visually_inspected_pending_author',visual_review=str(OUT/'visual_review.json'));record('review_progress.json',p)
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args]).decode('utf-8')
board=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'));item=next(i for parent in board['deliverables'] for i in parent['items'] if i['id']=='U-VAR-01');old=item['evidence']
append=' October9 fitted climb cloak R25: resting collar/shoulder shape, small connected side-hem opening for sheathed sword;20mm additional back-shield clearance. Local fitted display deformation, raw physics failure preserved. Original74 meshes/56 materials/33 images,65-bone motion and40 fingers preserved. All145 actual equipment/body/cloak/ladder/floor samples clear; moving-root position/velocity gates pass. Complete435 native three-view frames and20 outfit/hilt angles self-inspected; exact30fps clips packaged. Author review pending, no export/install/runtime/game changes. See art/varangian/review_tools/sword_climb_cloak_fit_r1/REVIEW.md.'
new=old+append if 'October9 fitted climb cloak R25:' not in old else old
check='art/varangian/CHECKLIST_SWORD_SHIELD.md';old_check=next(l for l in git('show','HEAD:'+check).splitlines() if l.startswith('| 9 |'))
new_check='| 9 | Ladder climb | none | [Fitted cloak / sheathed four-limb R25](review_tools/sword_climb_cloak_fit_r1/REVIEW.md): both hands/feet climb; sword in left-hip sheath, shield on back,30-degree lean, ascent and no ground shadow; complete three-view native clips and20 outfit/hilt views | All145 actual gear/cloth contact frames clear; original assets/motion/fingers preserved; cloak position/velocity gates pass. Fitted display deformation, self-inspected; author review pending | Author review of fitted cloak, sheath and four-limb motion; runtime route separate | [ ] |'
work=git('show','HEAD:WORK_LOG.md');claim=next(l for l in work.splitlines() if l.startswith('2026-10-09 Sol claim: Varangian sword four-limb climb cloak refit'))
done='2026-10-09 Sol completed R25 fitted-cloak preview packaging: actual all145 gear/cloth contacts and native loop gates pass; protected source assets/motion/fingers retained.20 native outfit/hilt stills and435 native game/quarter/side frames self-inspected; exact30fps clips packaged. FailedR1..R24 evidence preserved. Fitted display deformation, not untouched physics; author review pending. No sprites/runtime/install/game/desktop changes. Evidence art/varangian/review_tools/sword_climb_cloak_fit_r1/REVIEW.md.'
spec=dict(whole=[f.relative_to(ROOT).as_posix() for f in sorted(H.iterdir()) if f.suffix in ('.py','.md')],rows=[dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]),dict(path=check,after=None,text='',replace=[[old_check,new_check]]),dict(path='WORK_LOG.md',after=None,text=done,replace=[[claim,'~~'+claim+'~~']])])
record('final_commit_spec.json',spec);msg=OUT/'final_commit_message.txt';msg.write_text('Varangian: package fitted cloak and sheathed climb review\n\nAgent: Sol (ChatGPT Codex)\n')
def commit(specfile):subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(OUT/specfile),str(msg)],check=True)
commit('final_commit_spec.json')
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],check=True)
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],check=True)
old_line=next(l for l in git('show','HEAD:ISSUES.md').splitlines() if l.startswith('| U-VAR-01 -'));path=ROOT/'ISSUES.md';new_line=next(l for l in path.read_text().splitlines() if l.startswith('| U-VAR-01 -'))
record('issues_commit_spec.json',dict(whole=[],rows=[dict(path='ISSUES.md',after=None,text='',replace=[[old_line,new_line]])]))
raw=path.read_bytes();assert raw.count(new_line.encode())==1;path.write_bytes(raw.replace(new_line.encode(),old_line.encode(),1))
commit('issues_commit_spec.json')
