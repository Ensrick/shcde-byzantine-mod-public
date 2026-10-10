"""Commit only R22 records and exact Lord delivery rows."""
import json,copy,importlib.util,sys
from pathlib import Path
own=Path(__file__).resolve().parent;repo=own.parents[3];out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
sp=importlib.util.spec_from_file_location('board',repo/'tools/project_work_items.py');board=importlib.util.module_from_spec(sp);sp.loader.exec_module(board)
data=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));before=copy.deepcopy(data)
adds={'U-LORD-01':' R22 PROPOSED static compact carry2026-10-10: both elbows bent/tucked, mace nearer chest, modest isolated upper-sleeve narrowing. Saved original fists/native protections/actions and rigid mace audit in art/lord/varangian_base/compact_carry_r22/PROPOSED_REVIEW.json. Actual full/diagnostic side views inspected; Downloads/Lord_Compact_Carry_R22. Author pose verdict pending; existing shoulder/hand seams disclosed. Complete walk and cloth adaptation remain open; no sprites/install.', 'U-LORD-03':' R22 pose-only candidate preserves source frame240 cape exactly; no new cloth solve claimed. Complete paired carry walk/cloth still pending author pose review.'}
replacements=[]
for parent in data['deliverables']:
 for item in parent['items']:
  if item['id'] in adds:
   old=item['evidence'];item['evidence']+=adds[item['id']];replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(item['evidence'],ensure_ascii=False)])
def row(d,key):return next(s for s in board.render(d).decode('utf-8').splitlines() if s.startswith('| '+key+' - '))
issues=[[row(before,k),row(data,k)] for k in adds]
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8');old=next(s for s in check.splitlines() if s.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; [R22 compact carry](compact_carry_r22/PROPOSED_REVIEW.json) static pose/sleeve candidate for author review only, full walk/cloth integration pending |'
claim=next(s for s in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if s.startswith('- Sol 2026-10-10 CLAIM: Lord compact carry/sleeve R22,'))
result='- Sol 2026-10-10 Lord R22 PROPOSED static compact carry: paired constrained arm solve, mace9.4cm nearer chest, right elbow down/in and left nearer left side, isolated sleeve tightening capped8mm. Original fists/bounds/rest/actions/materials/other geometry protected by reopened saved-scene audit. Rejected double weapon transport and shared sleeve mesh edits preserved; fixed audit world/rig-space mix without changing tolerances. Actual full and exposed arm views inspected; old shoulder intersections/hand seams remain disclosed. Downloads/Lord_Compact_Carry_R22 and art/lord/varangian_base/compact_carry_r22/PROPOSED_REVIEW.json. Author pose review pending, not a complete walk or new cloth solve; no export/install/game/desktop.'
rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=replacements),dict(path='ISSUES.md',text='',replace=issues),dict(path='art/lord/varangian_base/CHECKLIST.md',text='',replace=[[old,new]]),dict(path='WORK_LOG.md',after=None,text=claim),dict(path='WORK_LOG.md',after=None,text=result)]
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(own.iterdir()) if p.is_file()]
(out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2));(out/'message.txt').write_text('Prepare compact Lord carry pose and isolate sleeve fit\n\nPreserve R21 source and all original action curves. Reopen saved paired grips, protected fists and geometry with proper world/rig coordinates. Static author review only; full walk, cloth and export remain open.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared exact owned R22 rows.')
