"""Own R21 records and exact Lord rows without sweeping other chat edits."""
import json,copy,importlib.util,sys
from pathlib import Path
own=Path(__file__).resolve().parent;repo=own.parents[3];out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('board',repo/'tools/project_work_items.py');board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
data=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));before=copy.deepcopy(data)
adds={'U-LORD-01':' R20 FAILED author3D review2026-10-10: There\'s a gap, confirmed elbow/forearm armor. Separate immutable rejection preserved. R21 PROPOSED restores continuous original arm coverage under bracers, existing padded shader; old/new mask-boundary regression and121-pose protected motion audit in art/lord/varangian_base/elbow_join_r21/SAVED_AUDIT.json. Four static angles and complete two-view walk inspected; Downloads/Lord_Elbow_Join_R21. Author verdict and other-action propagation pending; no sprites/install.',
'U-LORD-03':' R20 elbow appearance rejected, prior cloak/body approvals retained. R21 exact cape/weapon preservation through121 poses and zero arm/cape contacts; all-action cloth/export acceptance remains open.'}
replacements=[]
for p in data['deliverables']:
 for item in p['items']:
  if item['id'] in adds:
   old=item['evidence'];item['evidence']=old+adds[item['id']];replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(item['evidence'],ensure_ascii=False)])
def row(d,key):return next(s for s in board.render(d).decode('utf-8').splitlines() if s.startswith('| '+key+' - '))
issues=[[row(before,k),row(data,k)] for k in adds]
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8');old=next(s for s in check.splitlines() if s.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; R20 rejected elbow gap, [R21 continuous original elbow coverage](elbow_join_r21/PROPOSED_REVIEW.json) PROPOSED, author verdict pending |'
claim=next(s for s in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if s.startswith('- Sol 2026-10-10 CLAIM: Lord elbow join R21,'))
finished='- Sol 2026-10-10 Lord elbow R21 PROPOSED: R20 gap reproduced as omitted elbow/forearm source faces; original continuous arm restored under bracers. Saved old/new joint-boundary regression and121-pose audit passed; body/actions/geometry/UV/deform weights/fists/weapon/cape protected, new cape contacts0. Four static views and complete two-angle31-frame15fps walk sequences inspected. Actual60fps action unchanged. Downloads/Lord_Elbow_Join_R21; exact evidence art/lord/varangian_base/elbow_join_r21/PROPOSED_REVIEW.json. Author verdict and other action propagation pending; no sprites/install/game/desktop. R20 failed bytes/media preserved; prior scoped approvals retained.'
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(own.iterdir()) if p.is_file()]+['art/lord/varangian_base/upper_arm_r20/REJECTED_REVIEW.json']
rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=replacements),dict(path='ISSUES.md',text='',replace=issues),dict(path='art/lord/varangian_base/CHECKLIST.md',text='',replace=[[old,new]]),dict(path='WORK_LOG.md',after=None,text=claim),dict(path='WORK_LOG.md',after=None,text=finished)]
(out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2));(out/'message.txt').write_text('Restore continuous Lord elbow surface beneath forearm armor\n\nPreserve failed R20 appearance and replace the incomplete face-count gate with an actual joint mask-boundary regression. Original geometry, rig, action, fists, mace and cape unchanged. Source review pending; no deployment.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared exact owned Lord rows and R21 records.')
