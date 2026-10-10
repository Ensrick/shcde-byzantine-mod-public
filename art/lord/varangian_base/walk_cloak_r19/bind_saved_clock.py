"""Preserve raw replay and explicitly restore its full actor clock after source reopen."""
import bpy,sys,json,hashlib,shutil
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/reference_workflow/checks')];import compare_preservation as cp
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');native=root/'native_v3';out=root/'replay_v1';out.mkdir(exist_ok=False);source=Path(bpy.data.filepath);r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];before=r.animation_data.action.name
with bpy.data.libraries.load(str(native/'Native_Setup.blend'),link=False) as (available,loaded):loaded.actions=['Lord R19 native60Hz walk clock']
clock=loaded.actions[0];assert clock;clock.use_fake_user=True;r.animation_data.action=clock;r.animation_data.action_slot=next(s for s in clock.slots if s.identifier=='OBShared_Humanoid_CC0_Rig')
bpy.context.scene.render.fps=60;bpy.context.scene.frame_start=240;bpy.context.scene.frame_end=360;bpy.context.scene.frame_set(240);bpy.context.view_layer.update();candidate=out/'Lord_Armed_Walk_R19_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(status='PROPOSED exact native replay with explicitly rebound actor clock; saved audit pending',raw_candidate=str(source),raw_candidate_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),native_setup=str(native/'Native_Setup.blend'),native_setup_sha256=cp.sha_file(native/'Native_Setup.blend'),raw_archive=str(native/'native_samples.npz'),raw_sha256=cp.sha_file(native/'native_samples.npz'),prior_binding=before,final_binding=clock.name,scope='Original native positions unchanged, original actor/source assets retained. Correct explicit actor clock binding after source reopen; no pose fits, raw smoothing/closure, sprite export or install.')
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R19 final clock binding',json.dumps(report),flush=True)
