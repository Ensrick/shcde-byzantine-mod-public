"""Prepare exact owned-row changes for the shared-checkout commit helper."""
import copy, importlib.util, json, sys
from pathlib import Path

owned=Path(__file__).resolve().parent
repo=owned.parents[3]
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('board',repo/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
data=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
before=copy.deepcopy(data)
receipt=json.loads((owned/'PROPOSED_REVIEW.json').read_text())
assert receipt['visual_review'].startswith('All eight')
adds={
 'U-LORD-01':' R18 current idle-cloak visual 3D-APPROVED after author withdrew objection (No actually, looking at an older image, this looks fine); scoped receipt art/lord/varangian_base/idle_cloak_r18/APPROVED_REVIEW.json. Remaining guard/action/geometry scopes not thereby approved.',
 'U-LORD-03':' R19 armed-walk cloak PROPOSED2026-10-10: current R18 appearance plus original approved whole walk; complete361-step native headwind bake, explicit saved clock rebind,121-time reopened body/raw replay checks and13 exact surface comparisons pass. Full61-frame30fps quarter/side movies and all eight contact pages inspected in Downloads/Lord_Walk_R19. Helmet seam46/sample self16 and12.326mm native wrap remain disclosed; no closure/filtering. Evidence art/lord/varangian_base/walk_cloak_r19/PROPOSED_REVIEW.json and README.md. Author walk-cloak verdict pending; other actions/export/install remain open.'
}
json_replacements=[]
for parent in data['deliverables']:
 for item in parent['items']:
  if item['id'] in adds:
   old=item['evidence'];item['evidence']=old+adds[item['id']]
   json_replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(item['evidence'],ensure_ascii=False)])
def own_row(rendered, key):
 return next(line for line in rendered.splitlines() if line.startswith('| '+key+' - '))
render_old=board.render(before).decode('utf-8');render_new=board.render(data).decode('utf-8')
issue_replacements=[[own_row(render_old,key),own_row(render_new,key)] for key in adds]
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8')
old=next(line for line in check.splitlines() if line.startswith('| 2 | Armed walk |'))
new=old[:-1].rstrip()+'; current appearance/continuous headwind cape [R19 proposed review](walk_cloak_r19/PROPOSED_REVIEW.json)2026-10-10, author cloak verdict pending; original body approval retained. Native wrap and measured helmet/self contacts disclosed; no sprites/install |'
claim=next(line for line in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if line.startswith('- Sol 2026-10-10 CLAIM: Lord armed-walk R19,'))
finished='- Sol 2026-10-10 Lord R19 PROPOSED: complete current-model armed walk with native steady headwind. Reopened121-time raw replay/body and13 exact surface checks pass; original fists/grip/actions retained. Full two-angle61-frame30fps previews self-reviewed in Downloads/Lord_Walk_R19. Covered helmet seam46, sampled self16 and12.326mm wrap disclosed; author verdict pending. Exact failed trials/recipes/source hashes and selected scene in art/lord/varangian_base/walk_cloak_r19/PROPOSED_REVIEW.json/README.md. R18 objection withdrawal recorded separately; other Lord actions, sprites and game installation remain open. No desktop/game/runtime changes.'
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(owned.iterdir()) if p.is_file()]
whole+=['art/lord/varangian_base/idle_cloak_r18/APPROVED_REVIEW.json']
rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=json_replacements),dict(path='ISSUES.md',text='',replace=issue_replacements),dict(path='art/lord/varangian_base/CHECKLIST.md',text='',replace=[[old,new]]),dict(path='WORK_LOG.md',after=None,text=claim),dict(path='WORK_LOG.md',after=None,text=finished)]
(out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2))
(out/'message.txt').write_text('Prepare Lord armed-walk native cape review and record scoped idle approval\n\nPreserve original walk/grip/current appearance; retain failed solves, correct whole-action and saved playback clocks, and archive complete two-angle review with remaining contacts/wrap disclosed. No sprite export or game installation.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared own files and U-LORD-01/03/checklist/log rows only.')
