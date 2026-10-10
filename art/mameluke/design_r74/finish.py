"""Seal verified native previews; author verdict and deployment stay separate."""
from pathlib import Path
import json,hashlib,subprocess,sys,shutil
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
subprocess.run([sys.executable,str(H/'freeze_dependencies.py')],check=True)
V=json.loads((H/'visual_review.json').read_text());assert V['all_phase_sheets_inspected'] and V['critical_native_pngs_inspected'] and V['encoded_gif_frames_inspected']
cases={}
for loadout in ['saber','lance']:
 S=json.loads((H/(loadout+'_scene_receipt.json')).read_text());B=json.loads((H/(loadout+'_render_bow_checks.json')).read_text());R=json.loads((H/(loadout+'_render_receipt.json')).read_text());M=json.loads((H/(loadout+'_media_receipt.json')).read_text())
 assert all(v['scene_sha256']==sha(S['scene']) for v in [S,B,R,M]);assert not B['failed_samples'] and not any(r['failed'] for r in S['actual_saved_geometry_checks'])
 assert len(S['actual_reopened_checks'])==289 and len(S['actual_saved_geometry_checks'])==73 and M['total_duration_ms']==3600
 assert M['gif_sha256']==sha(M['gif']);assert all(sha(p)==d for p,d in M['native_png_sha256'].items())
 cases[loadout]={'scene':S['scene'],'scene_sha256':S['scene_sha256'],'gif':M['gif'],'gif_sha256':M['gif_sha256'],'actual_reopened_pose_and_underlap_samples':289,'actual_saved_equipped_geometry_samples':73,'render_only_bow_samples':73,'rendered_native_phases_per_view':72,'views':R['views'],'period_seconds':3.6}
for tag in ['mam_r74_bake_saber','mam_r74_bake_lance','mam_r74_render_saber','mam_r74_render_lance','mam_r74_lance_station_probe']:
 for suffix in ['log','err']:
  p=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/_scratch/logs')/(tag+'.'+suffix)
  if p.exists():shutil.copy2(p,H/p.name)
case={'status':'READY FOR AUTHOR NATIVE REVIEW','loadouts':cases,'intake_sha256':sha(H/'intake.json'),'recipe_dependencies_sha256':sha(H/'recipe_dependencies.json'),'visual_review_sha256':sha(H/'visual_review.json'),'hand_finger_deformation':False,'protected_assets':'Original meshes/UVs/weights/material bindings/rest and source action keys; original40 finger bases and native arm constraints','exceptions':'Accepted32-vertex sleeve correction and dedicated derived saddle underlap; rigid weapon mounts, native stow visibility and new idle actions','source':'Original Quaternius CC0 horse Idle; rider relative spine/head cycle is inherited local adaptation, not human mounted mocap','limits':'Sampled clearance only; authoring self-review, not independent human approval or actual real-time playback. Current ruddy/gold palette/plain saber and lance only. Remaining variants/alert idle/cheer/movement/export/runtime/install/game acceptance open.','author_native_approval':False,'sprites_exported':False,'installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
tracker=H.parent/'TRACKER.md';handoff=H.parent/'CODEX_HANDOFF_2026-10-07.md'
text='\n\n## R74 relaxed mounted idle native review (2026-10-09)\n\nR73 shown lance-arrow death is AUTHOR NATIVE APPROVED: "Grand! Next?", exact scene/GIF hashes in design_r73/AUTHOR_APPROVAL_2026-10-09.json. R74 separate saber and lance relaxed mounted loops are READY FOR AUTHOR NATIVE REVIEW: 3.6s each, original fist/limb bases and native guards preserved; existing CC0 horse Idle with inherited rider spine/head adaptation and actual horse-following seat. Original current meshes/materials/source actions preserved, except accepted32-vertex lance sleeve and derived live-fit saddle patch. Original R42 palm station.65 and corrected sleeve station1.333333 mismatch caught by unchanged grip gate; intact pole translated to same original palm/axis, no finger posing. Each saved/reopened scene passes289 pose/visible-patch comparisons,73 equipped geometry/guard/floor phases and73 actual licensed render-only bow phases. Complete72 native phases per3 views; actual sheets/GIF frames reviewed by authoring agent. Native human verdict pending; no export/runtime/install. See design_r74/case.json and verified Downloads Mameluke_R74_Relaxed_Mounted_Idles_Review.zip. Next after verdict: alert idle; other appearances/actions and game acceptance remain separate. No game/Steam/desktop control.\n'
for p in [tracker,handoff]:
 current=p.read_text(encoding='utf-8')
 if '## R74 relaxed mounted idle native review' not in current:
  with p.open('a',encoding='utf-8') as f:f.write(text)
print('Complete native idle evidence sealed; author verdict pending')
