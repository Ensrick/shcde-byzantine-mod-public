"""Slow the entire approved equipped action; retain its exact pose path."""
import argparse,bpy, hashlib, json, math, shutil,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from clock import map_frame

SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r4/icon_bearer_varangian_cut_r4_BODY_ONLY.blend')
ap=argparse.ArgumentParser();ap.add_argument('--revision',choices=('7','9','10'),default='7');ap.add_argument('--factor',type=int,choices=(3,9),default=3);ap.add_argument('--first',type=int,default=145)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r'+args.revision)
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)=='3d1a3636d7c65a558505535a50d8b300a2e535f23f12b64dc7d2f39bb69b54de'
OUT.mkdir(parents=True,exist_ok=True)
INPUT=OUT/(OUT.name+'_INPUT.blend')
assert not INPUT.exists(),'Use a fresh revision; never replace the approved source'
body=json.loads((SOURCE.parent/'body_receipt.json').read_text())
old_first,old_last=body['frames']['action'];FACTOR=args.factor;FIRST=args.first
clock={'source_first':old_first,'source_last':old_last,'factor':FACTOR,'first':FIRST}
if args.revision=='10':
    assert FACTOR==9
    clock['knots']=[[1,1],[84,84],[85,FIRST],[115,FIRST+270],[121.75,FIRST+594],[130,FIRST+627],[190,FIRST+867]]
    clock['active_source_end']=121.75
    clock['active_end']=map_frame(121.75,clock)
LAST=round(map_frame(old_last,clock));END=LAST+45
assert FIRST>=old_first
def mapped(f):return map_frame(f,clock) if args.revision=='10' else (f if f<old_first else FIRST+FACTOR*(f-old_first))
def frame(f):bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
owners=[rig]+[bpy.data.objects[n] for n in ('IB_Mantle_Clasp','IB_Mantle_Fastening_-1','IB_Mantle_Fastening_1')]
samples=[old_first+i/4 for i in range((old_last-old_first)*4+1)]
reference={}
for f in samples:
    frame(f)
    reference[f]={'bones':{n:np.array(pb.matrix).copy() for n,pb in rig.pose.bones.items()},'props':{o.name:np.array(o.matrix_world).copy() for o in owners[1:]},'blade':np.array(bpy.data.objects['IB_Spathion'].matrix_world).copy(),'standard':np.array(bpy.data.objects['IB_Icon_Standard'].matrix_world).copy()}
actions=[]
frame(old_first);entry={n:np.array(pb.matrix_basis).copy() for n,pb in rig.pose.bones.items()}
entry_props={o.name:np.array(o.matrix_world).copy() for o in owners[1:]}
frame(121.75)
recovered_error=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m).max()) for n,m in entry.items())
recovered_prop_error=max(float(np.abs(np.array(bpy.data.objects[n].matrix_world)-m).max()) for n,m in entry_props.items())
assert max(recovered_error,recovered_prop_error)<1e-5,(recovered_error,recovered_prop_error)
for o in owners:
    src=o.animation_data.action;src.use_fake_user=True
    dst=src.copy();dst.name='IB_Cut_Settle_R'+args.revision+'_'+o.name;dst.use_fake_user=True
    curves=list(dst.fcurves)
    assert curves and all(p.interpolation=='LINEAR' for c in curves for p in c.keyframe_points),'Exact retime requires current linear channels'
    for c in curves:
        assert not c.modifiers and not c.mute
        if args.revision=='10':
            for f in (84,85,115,121.75,130,190):
                if not any(abs(p.co.x-f)<1e-6 for p in c.keyframe_points):
                    p=c.keyframe_points.insert(f,c.evaluate(f));p.interpolation='LINEAR'
        for p in c.keyframe_points:
            p.co.x=mapped(p.co.x);p.handle_left.x=mapped(p.handle_left.x);p.handle_right.x=mapped(p.handle_right.x)
        c.update()
    o.animation_data.action=dst
    actions.append({'object':o.name,'source_action':src.name,'candidate_action':dst.name,'curves':len(curves)})
errors={'native_bone_matrix':0.,'independent_clasp_world_matrix':0.,'sword_world_matrix':0.,'standard_world_matrix':0.}
for f,ref in reference.items():
    frame(mapped(f))
    errors['native_bone_matrix']=max(errors['native_bone_matrix'],max(float(np.abs(np.array(rig.pose.bones[n].matrix)-m).max()) for n,m in ref['bones'].items()))
    errors['independent_clasp_world_matrix']=max(errors['independent_clasp_world_matrix'],max(float(np.abs(np.array(bpy.data.objects[n].matrix_world)-m).max()) for n,m in ref['props'].items()))
    for k,n,r in [('sword_world_matrix','IB_Spathion','blade'),('standard_world_matrix','IB_Icon_Standard','standard')]:errors[k]=max(errors[k],float(np.abs(np.array(bpy.data.objects[n].matrix_world)-ref[r]).max()))
assert max(errors.values())<1e-5,errors
sc.frame_start,sc.frame_end,sc.render.fps=FIRST,LAST,30;frame(FIRST)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(INPUT),compress=True)
shutil.copy2(INPUT,OUT/(OUT.name+'_BODY_ONLY.blend'))
body.update(prefix='IB_Cut_Settle_R'+args.revision+'_',action=actions[0]['candidate_action'],body_file=INPUT.name,body_sha256=sha(INPUT),revision=args.revision,state='PROPOSED_BODY',author_review='Prior motion accepted; new cloth timing pending')
body['frames']={'walk':[FIRST,END],'review':[FIRST,LAST],'action':[FIRST,LAST],'cycle_frames':0,'fps':30,'phase_frames':[FIRST+(LAST-FIRST)*j/23 for j in range(24)]}
body['retiming']={'source_file':str(SOURCE),'source_sha256':sha(SOURCE),'source_first':old_first,'source_last':old_last,'factor':FACTOR,'first':FIRST,'last':LAST,'original_duration_seconds':(old_last-old_first)/30,'native_duration_seconds':(LAST-FIRST)/30,'intended_playback_rate':FACTOR,'original_body_motion_preserved':True,'additional_rest_preroll_frames':FIRST-old_first,'independent_actions':actions,'mapped_samples':len(samples),'max_equipped_matrix_errors':errors,'limits':'Exact curve retiming and saved-body audit do not certify native cloth settling or in-game attack timing.'}
if args.revision=='10':
    body['retiming'].update(knots=clock['knots'],active_source_end=clock['active_source_end'],active_end=clock['active_end'],intended_playback_rate='Inverse piecewise source clock, exactly once',recovered_native_pose_error=recovered_error,recovered_independent_prop_error=recovered_prop_error,active_runtime_seconds=(121.75-old_first)/30,late_recovery_factor=48,held_diagnostic_factor=4)
(OUT/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n');(HERE/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n')
(OUT/'executed_body_recipe.py').write_text(Path(__file__).read_text())
print('## retimed complete equipped cut',body['retiming'],flush=True)
