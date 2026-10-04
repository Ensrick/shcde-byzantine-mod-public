"""Save/reopen two new actions; preserve the frozen scene and 181 old actions."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r40_motion',HERE/'motion.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
def build():
    data=json.loads((HERE/'fitted.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(a.SOURCE));pk=a.pk
    baseline=pk.protected_snapshot();materials=pk.p.materials();mounts=pk.old.mounts();actions={x.name:pk.old.action_hash(x) for x in bpy.data.actions}
    rig=bpy.data.objects[a.c.br.RIG];original=rig.animation_data.action;frame=bpy.context.scene.frame_current;poses={b.name:b.matrix_basis.copy() for b in rig.pose.bones};modes={b.name:b.rotation_mode for b in rig.pose.bones}
    for kind,rows in data['basis'].items():
        assert len(rows)==65
        action=bpy.data.actions.new(a.ACTIONS[kind]);action.use_fake_user=True;rig.animation_data.action=action
        times=1+np.arange(65)/64*a.DURATIONS[kind]*a.FPS
        for n in rows[0]:
            trs=[Matrix(b[n]).decompose() for b in rows];qs=[x[1].copy() for x in trs]
            for j in range(1,65):
                if qs[j-1].dot(qs[j])<0:qs[j].negate()
            for prop,values in [('location',[x[0] for x in trs]),('scale',[x[2] for x in trs]),('rotation_quaternion',qs)]:
                if prop=='rotation_quaternion' and modes[n]!='QUATERNION':prop='rotation_euler';values=[q.to_euler(modes[n]) for q in qs]
                for i in range(len(values[0])):
                    curve=action.fcurves.new(f'pose.bones["{n}"].{prop}',index=i,action_group=n);curve.keyframe_points.add(65);curve.keyframe_points.foreach_set('co',np.column_stack([times,[v[i] for v in values]]).ravel())
                    for k in curve.keyframe_points:k.interpolation='LINEAR'
                    curve.update()
        action['source_sha256']=a.c.shot.sha(a.SOURCE);action['human_reference']=a.CLIPS[kind];action['duration_s']=a.DURATIONS[kind];action['fps']=a.FPS;action['review']='R40 complete loop, pending author, RAM current-gear adapter required';action['bow_mount']=json.dumps(data['mount']);action['rest_nock']=json.dumps(data['rest_nock'])
    rig.animation_data.action=original;bpy.context.scene.frame_set(frame)
    for n,mat in poses.items():rig.pose.bones[n].matrix_basis=mat
    bpy.context.view_layer.update();bpy.context.scene.render.fps=a.FPS;bpy.context.scene.frame_end=37
    assert pk.protected_snapshot()==baseline and pk.p.materials()==materials and pk.old.mounts()==mounts
    assert {x.name:pk.old.action_hash(x) for x in bpy.data.actions if x.name not in a.ACTIONS.values()}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(a.CANDIDATE),compress=True,check_existing=False)
    a.write('preservation.json',{'candidate_sha256':a.c.shot.sha(a.CANDIDATE),'source_sha256':a.c.shot.sha(a.SOURCE),'baseline':baseline,'materials':materials,'mounts':mounts,'original_actions':actions,'new_actions':a.ACTIONS,'native_modes':modes,'vendor_meshes_saved':False,'duration_s':a.DURATIONS,'keys_per_action':65,'fps':a.FPS})
    print('## R40 saved two actions; preserved',len(actions),flush=True)
def native(sen,kind,u):
    ad=sen.rig.animation_data;ad.action=bpy.data.actions[a.ACTIONS[kind]]
    f=1+u*a.DURATIONS[kind]*a.FPS;bpy.context.scene.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update()
    p=a.c.br.Pose(sen.rig).fk({b.name:b.matrix_basis.copy() for b in sen.rig.pose.bones})
    return a.frame(sen,p,kind,round(u*64))
def fresh():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(a.CANDIDATE));pk=a.pk
    if '--pose-only' not in sys.argv:
        assert pk.protected_snapshot()==receipt['baseline'] and pk.p.materials()==receipt['materials'] and pk.old.mounts()==receipt['mounts']
        assert {x.name:pk.old.action_hash(x) for x in bpy.data.actions if x.name not in a.ACTIONS.values()}==receipt['original_actions']
    rig=bpy.data.objects[a.c.br.RIG];assert {b.name:b.rotation_mode for b in rig.pose.bones}==receipt['native_modes'];data=json.loads((HERE/'fitted.json').read_text())['basis'];records={}
    for kind,rows in data.items():
        rig.animation_data.action=bpy.data.actions[a.ACTIONS[kind]];maximum=0;steps=[];first=None;previous=None;finger=0;scales=0;lengths=0;finger_details={};step_details=[]
        for j,b in enumerate(rows):
            f=1+j/64*a.DURATIONS[kind]*a.FPS;bpy.context.scene.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update()
            wanted=a.c.br.Pose(rig).fk({n:Matrix(mat) for n,mat in b.items()});current={n:rig.pose.bones[n].matrix.copy() for n in wanted.m}
            maximum=max(maximum,max(abs(current[n][i][k]-mat[i][k]) for n,mat in wanted.m.items() for i in range(4) for k in range(4)))
            if previous is not None:
                angles={n:math.degrees(previous[n].to_quaternion().rotation_difference(mat.to_quaternion()).angle) for n,mat in current.items()};angles={n:min(x,360-x) for n,x in angles.items()};steps.append(max(angles.values()));step_details.append({'key':j,'joint':max(angles,key=angles.get),'angle':max(angles.values())})
            if first is None:first=current
            for n in rig.pose.bones.keys():
                scales=max(scales,max(abs(v-1) for v in rig.pose.bones[n].scale))
                lengths=max(lengths,abs((rig.pose.bones[n].tail-rig.pose.bones[n].head).length-rig.data.bones[n].length))
                if n in a.MOUNT['basis'] and n.split('_')[0] in ('thumb','index','middle','ring','pinky'):
                    error=max(abs(rig.pose.bones[n].matrix_basis[i][k]-a.MOUNT['basis'][n][i][k]) for i in range(4) for k in range(4));finger=max(finger,error);finger_details[n]=max(finger_details.get(n,0),error)
            previous=current
        loop=max(abs(first[n][i][k]-previous[n][i][k]) for n in first for i in range(4) for k in range(4))
        print('## fresh pose',kind,'matrix',maximum,'finger',finger,'scale',scales,'length',lengths,'loop',loop,'step',max(steps),flush=True)
        records[kind]={'samples':65,'native_matrix_max_error':maximum,'original_finger_error':finger,'finger_details':finger_details,'step_details':step_details,'scale_error':scales,'length_error_m':lengths,'largest_step_deg':max(steps),'loop_matrix_error':loop}
    a.write('fresh_probe.json' if '--pose-only' in sys.argv else 'saved_scene_audit.json',{'candidate_sha256':a.c.shot.sha(a.CANDIDATE),'source_action_count':len(receipt['original_actions']),'fresh_reopen':True,'protected_assets_preserved':'--pose-only' not in sys.argv,'actions':records,'coverage':'All 65 native key poses per complete loop; all 181 old actions, meshes, weights, UV, rest, material and native mounts only when pose-only not requested. Limb lengths/scales and original fingers. Does not certify posed contacts, cloth or game acceptance.'})
    assert all(r['native_matrix_max_error']<2e-5 and r['original_finger_error']<2e-5 and r['scale_error']<2e-5 and r['length_error_m']<2e-5 and r['loop_matrix_error']<2e-5 and r['largest_step_deg']<25 for r in records.values())
if __name__=='__main__':{'build':build,'fresh':fresh}[sys.argv[sys.argv.index('--')+1]]()
