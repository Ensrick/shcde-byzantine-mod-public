"""Record review coverage and commit only owned media and additive evidence rows."""
import hashlib,json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
git=lambda *a:subprocess.check_output(['git','-C',str(R),*a])
m=json.loads((O/'review_manifest.json').read_bytes());inputs=json.loads((O/'inputs.json').read_bytes())
for a in inputs['actions']:assert sha(R/a['source'])==a['source_sha256']
for a in m['media']:assert sha(R/a['file'])==a['sha256']
reviewed=[p for p in O.glob('*_phases.jpg')]+[p for p in (O/'_work').glob('*_decoded_*.jpg')]
assert len(reviewed)==15
review=dict(date='2026-10-14',status='PROPOSED equipment continuity review; previous source approvals preserved',review_manifest='review_manifest.json',review_manifest_sha256=sha(O/'review_manifest.json'),opened_proofs=[dict(file=p.relative_to(O).as_posix(),sha256=sha(p)) for p in sorted(reviewed)],opened_overviews=[a['file'] for a in m['media']],native_frames=sum(x['native_frames'] for x in m['coverage'].values()),minimum_new_frame_alpha_margin_px=min(x['minimum_alpha_margin_px'] for x in m['coverage'].values()),observations=['Actual original material/lighting, full horse and equipment present in both fixed views.', 'Thrust windup, extension and recovery retained at one second; bow remains in fitted saddle case.', 'Victory raises/returns original lance; spear tip remains in frame.', 'Both original full falls and final spear/bow-case ground endings retained; arrow death retains arrows and blood pools.', 'Reused upright relaxed/attentive and balanced riding native pixels remain unchanged; panels retain their own source clocks.'],limits=['Visual source review only, not arbitrary unsampled contact or anatomy certification.', 'No new cloth simulation, motion or equipment fitting performed.', 'Cross-action cloth joins and independent runtime layer/clock integration remain untested.', 'One coat/round-shield combination; all variant export and game acceptance pending.'],author_verdict='pending',installed=False)
(O/'SELF_REVIEW.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf8')

def find(v,key):
 if isinstance(v,dict):
  if v.get('id')==key:return v
  for a in v.values():
   hit=find(a,key)
   if hit:return hit
 elif isinstance(v,list):
  for a in v:
   hit=find(a,key)
   if hit:return hit

board=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'));rows=[]
for key in ('U-BOR-02','U-BOR-03'):
 item=find(board,key);assert item['status']=='open'
 extra=' R163 other-action equipment review (2026-10-14): author asks to see other actions before leaving cape/equipment review. Six existing fitted-case sources rendered read-only through native Cycles: complete level/high/low one-second thrusts, victory and both deaths;540 native frames/two fixed views, exact endpoints, minimum7px framing margin. Original sources rehashed unchanged;15 opened complete native/decoded proof sheets and four overview movies. Reused approved relaxed/lift, upright attentive and balanced start/ride/stop source pixels. '+P+'/README.md and review_manifest.json. No new motion, fitting or physics; author equipment verdict pending, source approvals preserved. Independent clocks/layers/transitions/variants/export/install/live acceptance remain OPEN; no game write.'
 rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(item['evidence'],ensure_ascii=False)[1:-1],json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]]]})
anchor='  "all_eight_moving_back_slide_r162_author_approval": {'
entry='  "other_actions_check_r163": {"date":"2026-10-14","status":"PROPOSED current-equipment review of existing non-shooting motions","review":"'+P+'/README.md","manifest":"'+P+'/review_manifest.json","active_source":false,"installed":false},\n'
rows.append({'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,entry+anchor]]})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'### R163 other-action equipment check - 2026-10-14\n\nAuthor: "Ok, 1 seems fine, let\'s see the other actions just to be sure." Complete current fitted-case level/high/low thrusts, victory and both deaths rendered read-only (540 native frames, two cameras, exact endpoints, source timing retained); reused exact approved R137 rest/lift, upright R142 attentive and balanced R143 start/ride/stop source pixels. Four labeled loops and15 complete native/decoded sheets inspected: review/other_actions_check_r163/README.md, review_manifest.json and SELF_REVIEW.json. All six scenes and reused frame hashes unchanged; no new fitting/physics/motion. Author verdict on propagated equipment pending. Prior motion/R160/R162 approvals retained; no manual swap animation gate. Independent clocks/layers/cloth joins/variants/export/install/live gates OPEN. No game changes.'})
claim='2026-10-14 Sol CLAIM R163 OTHER-ACTION EQUIPMENT REVIEW: author says item1 seems fine and asks to see other actions. Own new art/border_rider/review/other_actions_check_r163 and exact additive checklist/U-BOR-02/03/work-log rows only. Freeze current R136 fitted-case thrust/victory/death sources, reuse approved R137 rest/lift, R142 upright attentive and R143 balanced movement native pixels. Review-only renders; no model/motion/material edits, sprites/runtime/install/game/desktop work. Preserve all source approvals and Claude general ownership.'
rows.extend([{'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':'2026-10-14 Sol R163 RESULT, CLAIM RELEASED: complete existing current non-shooting action review gathered in '+P+'/README.md. Six read-only scenes/540 native Cycles frames with two fixed views, original timing and exact endpoint checks; minimum7px alpha margin. Four GIFs decode fully; six native phase sheets, nine complete decoded sheets and all overview frames opened. R137 rest/lift, upright R142 attentive and balanced R143 riding native pixels reused exactly. Source hashes unchanged; no new motion/fitting/physics. Optional unrelated Bitsquid uvicorn startup warning preserved in ignored raw log, renderer exits0. Author equipment verdict and independent clocks/layers/joins/variants/export/install/live gates remain OPEN. All previous approvals retained; no runtime/install/game/desktop changes.'}])
whole=[p.relative_to(R).as_posix() for p in O.iterdir() if p.is_file() and p.name not in ('commit_spec.json','commit_message.txt')]
(O/'_work/commit_spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2,ensure_ascii=False)+'\n',encoding='utf8')
(O/'_work/commit_message.txt').write_text('art(border-rider): preview remaining fitted-equipment actions\n\nR163 opens six existing current sources read-only and renders540\nnative frames at original timing. Reuse approved upright idles,\nlift and balanced movement; preserve all source verdicts.\nEquipment review pending; no new motion or game changes.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf8')
print('Prepared owned review media and exact U-BOR-02/03/current/checklist/log evidence.')
