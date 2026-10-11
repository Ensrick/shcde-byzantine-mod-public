"""Commit only R26 owned files and exact Lord ledger rows, never others' index."""
import json,copy,importlib.util,sys
from pathlib import Path
own=Path(__file__).resolve().parent;repo=own.parents[3];out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
sp=importlib.util.spec_from_file_location('board',repo/'tools/project_work_items.py');board=importlib.util.module_from_spec(sp);sp.loader.exec_module(board)
data=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));before=copy.deepcopy(data)
adds={
 'U-LORD-01':' Author2026-10-10 rejects R25 arm/left-wrist deformation and requests original Quaternius arms restored. R26 PROPOSED source mesh/UV/deform weights/source-rest skeleton reset, bind-aware human UAL2 equipped finger preset frozen, native one-axis elbow and bounded shoulder/pronation controls, neutral wrist and no limb stretching. Two complete arm chains plus rigid mace fit; source arms and rigid forearm bracers have0 measured chest/waist/neck contacts at review pose. New arm rig follows body spine_03; mace follows new hand_r.14 native rejection regressions and25 torso-follow binding samples pass, protected old body/head/legs/armor surfaces unchanged. Actual front/quarter/side/two-wrist images in Downloads/Lord_Original_Arms_R26; restored rear torso coverage, old sleeve duplicates hidden. Exact source/provenance/limits in art/lord/varangian_base/arm_reset_r26/PROPOSED_REVIEW.json. This is a model reset, not full-action/cloth approval; author verdict pending, no export/install.',
 'U-LORD-03':' R25 cape remains preserved but its replay was solved for the now-rejected arms and is hidden in the R26 diagnostic model. New arm binding requires a new equipped cloth solve after author model review;25 old-body follow samples prove binding continuity only, not cape motion. No cape/full-action acceptance or export/install in R26.'
}
replacements=[]
for parent in data['deliverables']:
 for item in parent['items']:
  if item['id'] in adds:
   old=item['evidence'];item['evidence']+=adds[item['id']];replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(item['evidence'],ensure_ascii=False)])
assert len(replacements)==2
def row(d,key):return next(s for s in board.render(d).decode('utf-8').splitlines() if s.startswith('| '+key+' - '))
issues=[[row(before,k),row(data,k)] for k in adds]
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8');old=next(s for s in check.splitlines() if s.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; R25 arms/wrist rejected, [R26 original Quaternius arms reset](arm_reset_r26/PROPOSED_REVIEW.json) PROPOSED model and binding only, neutral wrists/native bounds/source skin protected. Old body walk retained; new arm motion/cape solve and author review pending |'
claim=next(s for s in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if s.startswith('- Sol 2026-10-10 CLAIM: Lord original Quaternius arm reset R26,'))
result='- Sol 2026-10-10 Lord R26 PROPOSED original Quaternius arm reset: replaces rejected rebaked/reweighted arm rig with actual source-rest arm mesh/UV/weights and human UAL2 bind-aware equipped finger preset. Frozen fingers/neutral wrists, native shoulder/elbow/pronation bounds and no stretching;14 negative native tests reject bypasses and geometry/weight corruption. Actual forearm/bracer chest/waist/neck contacts0 at review pose. New arm rig/mace correctly bone-parented,25 inherited body-follow binding samples preserve source neutral wrists and relative grips. Original body/head/legs/armor surfaces retained; rear torso source coverage restored, old duplicate sleeves hidden. Actual model/two-wrist previews in Downloads/Lord_Original_Arms_R26. Frozen R25 retained; do not confuse old cape replay with a new solve. Model author review pending, full arm motion/cape rebind open. No sprite export/install/game/desktop. Exact receipt/recipe/provenance in art/lord/varangian_base/arm_reset_r26.'
rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=replacements),dict(path='ISSUES.md',text='',replace=issues),dict(path='art/lord/varangian_base/CHECKLIST.md',text='',replace=[[old,new]]),dict(path='WORK_LOG.md',after=None,text=claim),dict(path='WORK_LOG.md',after=None,text=result)]
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(own.iterdir()) if p.is_file()]
(out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2));(out/'message.txt').write_text('Restore original Quaternius Lord arms and neutral wrists\n\nRebuild source-bind arms with bounded elbow/shoulder/forearm controls, frozen human grip and rigid equipped attachments. Reject unsafe native edits; retain original body/head/legs and disclose pending new cape/action work. Actual multi-angle model proposal for author review, no deployment.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared exact owned R26 rows.')
