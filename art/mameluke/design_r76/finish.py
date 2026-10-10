from pathlib import Path
import json,hashlib,shutil,copy,sys,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256'];assert len(S['saved_reopened_checks'])==65 and not any(r['failed'] for r in S['saved_reopened_checks']);assert len(M['framing_checks'])==96 and not any(r['edge_pixels'] for r in M['framing_checks'])
for row in M['outputs']:assert sha(row['file'])==row['sha256']
paths=[Path(p) for p in M['inspection_sheets']]
paths += [H/(Path(r['file']).stem+f'_frame{f:02d}.png') for r in M['outputs'] for f in [0,16,31]]
paths += [O/'review'/v/f'p{f:03d}.png' for v,f in [('right',1),('right',17),('front',1),('game',1),('right',32)]]+[O/'review/arm_uncovered.png']
assert all(p.exists() for p in paths)
# Run only AFTER all listed native full-phase sheets/critical/encoded images
# were actually viewed. This records authoring-agent self-review, not approval.
V={'reviewer':'Codex authoring agent self-review; not independent','actual_opened_images':{str(p):sha(p) for p in paths},'scene_sha256':S['scene_sha256'],'outputs':M['outputs'],'coverage':'All32 native phases per3 fixed views in6 sheets, full critical PNGs/uncovered chain and both decoded GIF start/mid/end. No real-time video playback claim.','observations':'Hips remain seated, lower back/chest absorb horse pitch, head stays substantially more upright. Original arm bends/palm/lance intact, lance forward, shield and native source appearance retained.','author_review':'pending','installed':False}
(H/'visual_review.json').write_text(json.dumps(V,indent=2),encoding='utf-8')
logs=[]
for tag in ['mam_r76_inventory','mam_r76_inventory_actual_names','mam_r76_stabilized_probe','mam_r76_bake','mam_r76_signature_diagnostic','mam_r76_saved_audit_correct','mam_r76_render']:
 for ext in ['log','err']:
  p=R/'art/varangian/_scratch/logs'/f'{tag}.{ext}'
  if p.exists():
   dest=O/'logs'/p.name;dest.parent.mkdir(exist_ok=True);shutil.copy2(p,dest);logs.append({'file':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size})
(H/'raw_log_receipt.json').write_text(json.dumps({'logs':logs,'native_source_failure_preserved':I['source_scene_sha256']},indent=2),encoding='utf-8')
deps=json.loads((H.parent/'design_r75/recipe_dependencies.json').read_text(encoding='utf-8'))['dependencies']
for p,digest in deps.items():assert sha(p)==digest,p
deps[I['source_scene']]=I['source_scene_sha256'];deps[I['source_gif']]=I['source_gif_sha256']
for p in [H.parent/'design_r75/gallop.py',H.parent/'design_r75/scene_receipt.json',H.parent/'design_r75/media_receipt.json']:deps[str(p)]=sha(p)
(H/'recipe_dependencies.json').write_text(json.dumps({'dependencies':deps,'frozen_actual_input_count':len(deps)},indent=2),encoding='utf-8')
case={'status':'READY FOR AUTHOR NATIVE REVIEW','request':I['request'],'source_verdict':I['source_verdict'],'scene':S['scene'],'scene_sha256':S['scene_sha256'],'media':M['outputs'],'actual_saved_half_phase_checks':65,'head_motion':S['head_motion'],'preservation':S['preservation'],'visual_self_review_sha256':sha(H/'visual_review.json'),'scope':'Full-speed plain-lance representative native gallop only; R74 relaxed idles unchanged, no horse/cloth/appearance/fist/rig-guard edits.','source_limitation':S['source_limitation'],'remaining':'Author verdict, other appearances/action banks, sprites/runtime/game.','author_native_approval':False,'installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
d=S['head_motion'];(H/'changes.md').write_text(f"Torso and neck now absorb saddle pitch while hips/legs remain seated.\nActual saved head pitch range {d['source_head_pitch_range_deg']:.2f} to {d['candidate_head_pitch_range_deg']:.2f} degrees; AP travel {d['source_head_AP_range_m']:.3f} to {d['candidate_head_AP_range_m']:.3f}m.\n65 saved equipped phases, original40 fingers/meshes/shaders/actions and native guards checked.\n32 native frames in3 views plus exact R75 before/after; existing rear cloth seam retained.\nNative author verdict pending; no sprites/runtime/game or other action edits.\n",encoding='utf-8')
tail='\n\n## R76 coordinated riding balance (2026-10-09)\n\nR75 FAILED native author review: rigid rider/head rocking with the horse (exact quote and native hashes in design_r76/intake.json). R76 separate additive lower-back/chest/neck counter-pitch on the complete original stride; exact original saddle/hip/leg/finger poses, arm guards, native meshes/materials/source actions retained. Actual saved65 half-phase checks and motion regression; see design_r76/case.json for measured reduction. No horse/barding simulation or appearance changes. Complete3-view native loop and exact source/candidate comparison ready; author verdict pending. R74 relaxed approval remains. No sprites/runtime/install/game. Alert idle/other appearances/banks remain open.\n'
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md']:
 if '## R76 coordinated riding balance' not in p.read_text(encoding='utf-8'):
  with p.open('a',encoding='utf-8') as f:f.write(tail)
p=H.parents[2]/'DESIGN.md'
if 'Mameluke coordinated riding balance, 2026-10-09' not in p.read_text(encoding='utf-8'):
 with p.open('a',encoding='utf-8') as f:f.write('\n\n### Mameluke coordinated riding balance, 2026-10-09\n\nAuthor rejects rigid full-speed rider/head rocking. Preserve forward lance and seated hips; absorb motion with coordinated spine/neck rotation, without finger deformation or detached body. Native review before sprites. Approved relaxed idle stays unchanged.\n')
print('Self-review, source hashes and scoped native handoff recorded; author verdict pending')
