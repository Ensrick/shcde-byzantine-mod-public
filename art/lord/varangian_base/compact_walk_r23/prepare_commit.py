"""Own only R23 files and exact Lord delivery rows."""
import json,copy,importlib.util,sys
from pathlib import Path
own=Path(__file__).resolve().parent;repo=own.parents[3];out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
sp=importlib.util.spec_from_file_location('board',repo/'tools/project_work_items.py');board=importlib.util.module_from_spec(sp);sp.loader.exec_module(board)
data=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));before=copy.deepcopy(data)
adds={'U-LORD-01':' Author2026-10-10 R22 static feedback: Looks good at first glance; requests walking preview, not final motion approval. R23 complete compact paired-carry walk PROPOSED in art/lord/varangian_base/compact_walk_r23/PROPOSED_REVIEW.json; actual241 half-native-frame saved checks and complete three-angle30fps motion reviewed. Original model/body/closed fingers/actions retained. Downloads/Lord_Compact_Carry_Walk_R23; author motion verdict pending, existing shoulder/hand seams open and new cape/equipment clearance FAILED, no sprites/install.', 'U-LORD-03':' R23 exact native cape replay reused, no new simulation. Actual121-frame source comparison reproduces new sleeve/cape83 and glove-background/cape97 maximum triangle contacts versus source0; arms/mace remain0. Cape fitting/re-simulation required before promotion/export. Original helmet/seam/wrap and all-action cloth issues remain open.'}
replacements=[]
for parent in data['deliverables']:
 for item in parent['items']:
  if item['id'] in adds:
   old=item['evidence'];item['evidence']+=adds[item['id']];replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(item['evidence'],ensure_ascii=False)])
def row(d,key):return next(s for s in board.render(d).decode('utf-8').splitlines() if s.startswith('| '+key+' - '))
issues=[[row(before,k),row(data,k)] for k in adds]
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8');old=next(s for s in check.splitlines() if s.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; R22 static first-glance positive feedback, [R23 complete compact carry walk](compact_walk_r23/PROPOSED_REVIEW.json) PROPOSED, author motion review pending |'
claim=next(s for s in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if s.startswith('- Sol 2026-10-10 CLAIM: Lord compact carry walk R23,'))
result='- Sol 2026-10-10 Lord R23 PROPOSED walking preview: complete121-step paired carry fit on original whole-body walk, native arm limits/rest/closed fingers preserved. Reopened241 half-native-frame body/grip/weapon checks and121 cape contact samples; full front/quarter/side30fps sequences inspected. Existing native cape replay retained, not resimulated; cape/equipment clearance FAILED versus source0 with new sleeve83 and glove-background97 maximum triangle pairs. Cape refitting/re-simulation blocks export/promotion. R22 first-glance positive feedback separate from pending motion verdict; existing shoulder intersections/hand-bracer seams and cloth wrap remain open. Actual renders Downloads/Lord_Compact_Carry_Walk_R23; recipes/evidence art/lord/varangian_base/compact_walk_r23. No sprites/export/install/game/desktop.'
rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=replacements),dict(path='ISSUES.md',text='',replace=issues),dict(path='art/lord/varangian_base/CHECKLIST.md',text='',replace=[[old,new]]),dict(path='WORK_LOG.md',after=None,text=claim),dict(path='WORK_LOG.md',after=None,text=result)]
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(own.iterdir()) if p.is_file()]
(out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2));(out/'message.txt').write_text('Animate compact Lord carry through the complete walk\n\nPreserve R22 appearance and original full-body walk. Fit both arms and one rigid mace with protected fingers/native limits; reopen between-key attachment and cape checks. Actual three-angle walking review, author pending. No deployment.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared exact owned R23 rows.')
