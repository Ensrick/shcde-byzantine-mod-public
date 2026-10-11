"""Own files and exact shared rows only, preserving other sessions/index."""
import json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';W.mkdir(exist_ok=True)
manifest=json.loads((O/'review_manifest.json').read_bytes());assert manifest['complete_visual_review']!='pending self-review; fill only after inspecting all decoded views'
data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_bytes())
def find(o):
    if isinstance(o,dict):
        if o.get('id')=='U-BOR-01':return o
        for v in o.values():
            r=find(v)
            if r:return r
    if isinstance(o,list):
        for v in o:
            r=find(v)
            if r:return r
item=find(data);assert item;old=item['evidence']
addition=' R150 RIGHT-shoulder RESET (2026-10-10): author withdraws subsequent LEFT trials and corrects side to RIGHT shoulder/horse RIGHT flank. Rebuilt from protected R147 actors; R148/R149 fitting/compensation absent and historical evidence byte-preserved. Proposed complete stationary forward/rear sources: full2.76m lance,38mm garment-to-center short support,near-upright rest10/20degrees and diagonal on turn. '+str(manifest['total_saved_samples'])+' reopened whole/half/targeted-quarter native poses pass with no pole intersections; original209 mesh datasets,35 actions,host transforms/drivers/material values/texture bytes preserved per source. Three full native camera views per shot self-reviewed; source backups verified. Exact source/media/checks: art/border_rider/review/right_shoulder_carry_r150/review_manifest.json. Author source verdict, remaining aims/moving clocks/variants/facings/native layers/export/install/live QA remain OPEN. No runtime/sprite/install/game/desktop writes.'
claim=next(r['text'] for r in json.loads((O/'claim.json').read_bytes())['rows'] if r['path']=='WORK_LOG.md')
entry={'date':'2026-10-10','state':manifest['state'],'active':False,'review':(O/'README.md').relative_to(R).as_posix(),'manifest':(O/'review_manifest.json').relative_to(R).as_posix(),'source_bank':(O/'fitting_manifest_f.json').relative_to(R).as_posix(),'source_actions':manifest['source_actions'],'side':'RIGHT anatomical shoulder / horse RIGHT flank','author_review':'pending','installed':False,'sprites_exported':False,'rigid_body_simulation':False,'remaining':manifest['remaining']}
insert='  "right_shoulder_carry_r150": '+json.dumps(entry,indent=2).replace('\n','\n  ')+',\n  "rested_carry_r149": {'
result='2026-10-10 Sol R150F RESULT: reset left-side fitting and rebuilt RIGHT-shoulder mount from R147; complete forward/rear stationary source trials with close38mm support and near-upright10/20degree rest. '+str(manifest['total_saved_samples'])+' saved whole/half/targeted-quarter checks pass; original actors/fists/meshes/actions/hosts/materials/textures preserved. All three native camera loops self-reviewed; independent author verdict pending. R148/R149 withdrawn, evidence unchanged; native backups verified. Other aims/moving clocks/full variants/layers/export/install/live QA OPEN. No game/runtime/sprite/desktop changes. U-BOR-01 OPEN; claim released. Evidence art/border_rider/review/right_shoulder_carry_r150/review_manifest.json.'
rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(old,ensure_ascii=False),json.dumps(old+addition,ensure_ascii=False)]]},{'path':'ISSUES.md','text':'','replace':[[old,old+addition]]},{'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[['  "rested_carry_r149": {',insert]]},{'path':'WORK_LOG.md','after':None,'text':result,'replace':[[claim,'~~'+claim+'~~']]},{'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'\n## R150F right-shoulder source trial ready for review\n\nTwo complete stationary forward/rear sources; RIGHT shoulder and right-flank rest,near-upright10/20degree opening,38mm short loop support and diagonal turn. '+str(manifest['total_saved_samples'])+' actual saved poses checked,including targeted quarter poses; no new pole intersections. Original body/fists/cloth/materials/keys protected. Three complete native camera views per shot self-reviewed; author verdict pending. R148/R149 left trials withdrawn and preserved. Native backups verified. Remaining aims/moving-horse clocks/joins/all variants/facings/layers/export/install/live QA OPEN. Exact authority: review/right_shoulder_carry_r150/review_manifest.json. No install.'}]
whole=[p.relative_to(R).as_posix() for p in sorted(O.rglob('*')) if p.is_file() and '_work' not in p.relative_to(O).parts and '__pycache__' not in p.parts]
(W/'final_commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2)+'\n',encoding='utf-8');(W/'final_commit_message.txt').write_text('art(border-rider): rebuild carry on right shoulder from protected checkpoint\n\nComplete native forward/rear review trials; keep other aims and game integration open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8');print('Owned files',len(whole),'shared row edits',len(rows))
