"""Compare actual reloaded equipped mounts rather than trusting cached matrices."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);root=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26');report={}
for name,path in [('fit',root/'fit_clear_v10/Lord_R26_Original_Arms_Carry.blend'),('bound',root/'bound_v3/Lord_R26_Original_Arms_Bound.blend'),('review',root/'covered_v5/Lord_R26_Original_Arms_Bound.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace'];fit=json.loads((path.parent/'fit.json').read_text());palms={side:[list(r) for r in rig.matrix_world@rig.pose.bones['hand_'+side].matrix@Matrix(fit['palms'][side]['local'])] for side in ['l','r']};positions={side:{n:list(rig.matrix_world@rig.pose.bones[n+'_'+side].head) for n in ['upperarm','lowerarm','hand']} for side in ['l','r']}
 actual=np.array(rig.matrix_world);saved=np.array(json.loads((root/'reset_v5/reset.json').read_text())['bind']['world']);report[name]=dict(path=str(path),arm_world=actual.tolist(),source_world_delta=float(np.max(np.abs(actual-saved))),positions=positions,palms=palms,palm_target_error_mm={side:float(np.linalg.norm(np.array(palms[side])[:3,3]-np.array(fit['hands_world'][side])[:3,3])*1000) for side in ['l','r']},body_spine=[list(r) for r in body.pose.bones['spine_03'].matrix],parent_inverse=[list(r) for r in rig.matrix_parent_inverse],parent_basis=[list(r) for r in rig.matrix_basis])
(out/'mount.json').write_text(json.dumps(report,indent=2));print('## R27 actual reloaded palm target errors',json.dumps({n:d['palm_target_error_mm'] for n,d in report.items()}),flush=True)
