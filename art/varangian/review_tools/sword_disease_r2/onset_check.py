"""Physical loss-of-support regression; does not certify natural appearance."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r2'
physics=json.loads((OUT/'body_physics.json').read_text());r=json.loads((OUT/'manifest.json').read_text())
failed=json.loads((ROOT/'art/varangian/review_tools/sword_disease_r1/manifest.json').read_text())
baseline={'state':'RED','frozen_candidate_sha256':failed['candidate_sha256'],'method':failed['method'],'reason':'Blended donor onset through18; physics from greataxe checkpoint, no fresh sword-guard body release.'}
assert 'transition' in failed['method'] and failed['sword_release_frame']==19
rows=physics['rows'];head=[x['matrices']['Head'][2][3] for x in rows[:19]];pelvis=[x['matrices']['pelvis'][2][3] for x in rows[:19]]
result={'body_release_frame':physics['release_frame'],'head_drop_by12_m':head[0]-head[12],'pelvis_drop_by12_m':pelvis[0]-pelvis[12],'first18_head_rise_m':max(head)-head[0]}
assert result['body_release_frame']==2 and result['head_drop_by12_m']>.3 and result['pelvis_drop_by12_m']>.3 and result['first18_head_rise_m']<.004,result
assert not any(set(x)=={'Head','shield'} for x in physics['initial_seam_exclusions'])
guard_failure=json.loads((OUT/'failed_coupled_guard_body_physics.json').read_text())
assert any(set(x)=={'lowerarm_r','sword'} for x in guard_failure['initial_seam_exclusions'])
assert all('hand_r' in x for x in physics['initial_seam_exclusions'] if 'sword' in x)
word=json.loads((OUT/'sword_physics.json').read_text());old_word=json.loads((OUT/'failed_coarse_sword_sword_physics.json').read_text())
def release_xy_jump(record):
    f=record['release_frame'];a=record['rows'][f-1]['matrix'];b=record['rows'][f]['matrix'];return math.hypot(b[0][3]-a[0][3],b[1][3]-a[1][3])
word_regression={'failed_coarse_hull_release_xy_jump_m':release_xy_jump(old_word),'corrected_coupled_release_xy_jump_m':release_xy_jump(word),'maximum_release_xy_jump_m':.03}
assert word_regression['failed_coarse_hull_release_xy_jump_m']>.03
assert word_regression['corrected_coupled_release_xy_jump_m']<.03
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Body_Bullet_Authoring.blend'),load_ui=False)
body_buffers={n:bpy.data.objects['Bullet '+n].rigid_body.collision_margin for n in ('Head','shield')}
assert abs(body_buffers['Head']-.015)<1e-6 and abs(body_buffers['shield']-.020)<1e-6
sword_buffers={n:bpy.data.objects['Bullet '+n].rigid_body.collision_margin for n in ('pelvis','spine_01','spine_02','spine_03')}
assert all(abs(v-.035)<1e-6 for v in sword_buffers.values())
assert abs(bpy.data.objects['Bullet lowerarm_r'].rigid_body.collision_margin-.015)<1e-6
early=bpy.data.objects['Joint initial grip clearance, enables collision6']
bpy.context.scene.frame_set(5);assert early.rigid_body_constraint.disable_collisions
bpy.context.scene.frame_set(6);assert not early.rigid_body_constraint.disable_collisions
sword_rb=bpy.data.objects['Bullet sword'].rigid_body
assert sword_rb.type=='ACTIVE' and abs(sword_rb.mass-1.3)<1e-5 and word['authoring_sha256']==physics['authoring_sha256']
assert word['release_frame']==2 and 'coupled_sword' in physics
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc.frame_set(0);bpy.context.view_layer.update()
errors={n:max(abs(x-y) for a,b in zip(Matrix(m),rig.pose.bones[n].matrix_basis) for x,y in zip(a,b)) for n,m in physics['original_basis'].items() if n!='root'}
assert max(errors.values())<.001,('Initial guard changed',max(errors.values()))
lengths={n:(b.tail-b.head).length for n,b in rig.pose.bones.items()};bends=[]
for f in range(133):
    sc.frame_set(f);bpy.context.view_layer.update();row={'frame':f}
    for side in 'lr':
        for label,up,low,end in [('knee','thigh','calf','foot'),('elbow','upperarm','lowerarm','hand')]:
            a=rig.pose.bones[up+'_'+side];b=rig.pose.bones[low+'_'+side];c=rig.pose.bones[end+'_'+side];u=b.head-a.head;v=c.head-b.head
            row[label+'_'+side]=math.degrees(u.angle(v))
    assert max(abs((b.tail-b.head).length-lengths[n]) for n,b in rig.pose.bones.items())<1e-4
    bends.append(row)
record={'candidate_sha256':r['candidate_sha256'],'baseline':baseline,'physical_onset':result,'sword_release_regression':word_regression,'reopened_body_collision_margins_m':body_buffers,'reopened_sword_body_collision_margins_m':sword_buffers,'initial_nonroot_basis_max_error':max(errors.values()),'bend_samples':bends,'all_passed':True,'limits':'Release/provenance, guard entry and unsigned original-rig limb bend observations; no signed anatomical/clinical calibration or naturalness certificate. Full actual surfaces and production visual review separate.'}
(OUT/'onset_checks.json').write_text(json.dumps(record,indent=2));print('ONSET_GATE_PASS',result,flush=True)
