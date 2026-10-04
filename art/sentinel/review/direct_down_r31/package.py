"""Save complete dense native action without persisting borrowed vendor gear."""
import importlib.util,json,sys,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r31_motion',HERE/'motion.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);c=m.c
old=m.module('r31_preservation',m.BASE/'package.py');p=old.p
def curves(action):return list(action.fcurves)
def protected_snapshot():
    # Prior actions are independently checked with the source-equivalent bulk
    # digest below; avoid reading every key a second time for geometry checks.
    h=c.shot.current.h.render
    return {'meshes':{o.name:h.digest(h.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'},
            'rest_bones':{b.name:c.shot.plain(b.matrix_local) for b in bpy.data.objects[c.br.RIG].data.bones}}
def build():
    sen=m.setup();path=m.Path(sen);rows=[path.sample(j/m.FPS) for j in range(round(path.duration*m.FPS)+1)]
    controls=[]
    for f in rows:
        mount=f['pose'].m['hand_l'].inverted()@f['bow'];loc,q,scale=mount.decompose()
        arrow=f['pose'].m['hand_r'].inverted()@f['arrow'] if f['arrow'] is not None else Matrix.Identity(4)
        al,aq,asc=arrow.decompose();nl=f['bow'].inverted()@f['nock']
        controls.append({**{f'R31_grip_location_{i}':v for i,v in enumerate(loc)},**{f'R31_grip_quaternion_{i}':v for i,v in enumerate(q)},
                         **{f'R31_nock_{i}':v for i,v in enumerate(nl)},**{f'R31_arrow_location_{i}':v for i,v in enumerate(al)},
                         **{f'R31_arrow_quaternion_{i}':v for i,v in enumerate(aq)},'R31_arrow_visible':int(f['arrow'] is not None),
                         'R31_loaded':int(path.times[8]<=f['time_s']<=path.times[20]),'R31_source_phase':f['source_phase']})
    bpy.ops.wm.open_mainfile(filepath=str(c.SOURCE));baseline=protected_snapshot();materials=p.materials();mounts=old.mounts()
    actions={a.name:old.action_hash(a) for a in bpy.data.actions}
    rig=bpy.data.objects[c.br.RIG];original=rig.animation_data.action;original_frame=bpy.context.scene.frame_current
    poses={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    action=bpy.data.actions.new(m.ACTION);action.use_fake_user=True;rig.animation_data.action=action
    times=np.arange(len(rows),dtype=float)+1
    def fc(path,index,values,group,mode='LINEAR'):
        curve=action.fcurves.new(path,index=index,action_group=group);curve.keyframe_points.add(len(values))
        data=np.column_stack([times,values]).ravel();curve.keyframe_points.foreach_set('co',data)
        for k in curve.keyframe_points:k.interpolation=mode
        curve.update()
    for n in rows[0]['pose'].m:
        trs=[f['pose'].basis()[n].decompose() for f in rows]
        quats=[x[1].copy() for x in trs]
        for i in range(1,len(quats)):
            if quats[i-1].dot(quats[i])<0:quats[i].negate()
        bone=rig.pose.bones[n]
        for prop,values in [('location',[x[0] for x in trs]),('scale',[x[2] for x in trs]),('rotation_quaternion',quats)]:
            if prop=='rotation_quaternion' and bone.rotation_mode!='QUATERNION':
                prop='rotation_euler';values=[q.to_euler(bone.rotation_mode) for q in quats]
            for i in range(len(values[0])):fc(f'pose.bones["{n}"].{prop}',i,[v[i] for v in values],n)
    for key in controls[0]:
        rig[key]=controls[0][key];values=[r[key] for r in controls]
        if 'quaternion' in key:
            prefix=key.rsplit('_',1)[0];component=int(key.rsplit('_',1)[1]);qs=[Quaternion(tuple(r[prefix+'_'+str(i)] for i in range(4))) for r in controls]
            for j in range(1,len(qs)):
                if qs[j-1].dot(qs[j])<0:qs[j].negate()
            values=[q[component] for q in qs]
        fc('["'+key+'"]',0,values,'R31_Dependent_Props','CONSTANT' if key in ('R31_arrow_visible','R31_loaded') else 'LINEAR')
    action['source_sha256']=c.shot.sha(c.SOURCE);action['review']='R31 pending author; complete dense action; local fixed-string and vendor RAM dressing adapter required'
    action['bow_deformation_recipe_sha256']=c.shot.sha(HERE.parent/'recurve_unwind_r29/bow.py');action['fps']=m.FPS;action['phase_times_s']=json.dumps(path.times)
    rig.animation_data.action=original;bpy.context.scene.frame_set(original_frame)
    for n,mat in poses.items():rig.pose.bones[n].matrix_basis=mat
    bpy.context.view_layer.update();bpy.context.scene.render.fps=m.FPS;bpy.context.scene.frame_end=len(rows)
    current=protected_snapshot()
    assert current['meshes']==baseline['meshes'] and current['rest_bones']==baseline['rest_bones']
    assert p.materials()==materials and old.mounts()==mounts
    assert {a.name:old.action_hash(a) for a in bpy.data.actions if a.name!=m.ACTION}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(m.CANDIDATE),check_existing=False)
    m.write('preservation.json',{'source_sha256':c.shot.sha(c.SOURCE),'candidate_sha256':c.shot.sha(m.CANDIDATE),'baseline':baseline,'materials':materials,'mounts':mounts,'original_actions':actions,
                              'new_action':m.ACTION,'fps':m.FPS,'duration_s':path.duration,'frame_count':len(rows),'phase_times_s':path.times,'aim_start_s':path.anchor,'aim_end_s':path.aim_end,'source_phase_times_s':path.source_times,'aim_policy':'direct during raise/draw; no inserted level-to-angle interval','vendor_meshes_saved':False,'bow_recipe_sha256':c.shot.sha(HERE.parent/'recurve_unwind_r29/bow.py')})
    m.write('intended_samples.json',{'frames':[{k:c.shot.plain(v) for k,v in f.items() if k!='pose'}|{'basis':c.shot.plain(f['pose'].basis())} for f in rows]})
    print('## R31 saved native',len(rows),'frames; preserved',len(actions),'actions',flush=True)
def native(sen,time_s):
    scene=bpy.context.scene;frame=1+time_s*m.FPS;scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
    rig=sen.rig;pose=c.br.Pose(rig).fk({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
    def vec(prefix,n):return [rig[prefix+'_'+str(i)] for i in range(n)]
    bow=pose.m['hand_l']@Matrix.LocRotScale(Vector(vec('R31_grip_location',3)),Quaternion(vec('R31_grip_quaternion',4)).normalized(),Vector((1,1,1)))
    nock=(pose.m['hand_r']@sen.sock_r).translation if rig['R31_loaded'] else bow@Vector(vec('R31_nock',3))
    arrow=pose.m['hand_r']@Matrix.LocRotScale(Vector(vec('R31_arrow_location',3)),Quaternion(vec('R31_arrow_quaternion',4)).normalized(),Vector((1,1,1))) if rig['R31_arrow_visible'] else None
    if arrow is not None and rig['R31_loaded']:arrow=c.bs.frame_z(nock,(bow@sen.arrow_pass-nock).normalized(),c.bs.ARROW_ROLL,c.bs.UP)
    return {'pose':pose,'bow':bow,'nock':nock,'arrow':arrow,'phase':int(round(time_s*m.FPS))+1,'source_phase':rig['R31_source_phase'],'time_s':time_s}
def fresh():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(m.CANDIDATE))
    current=protected_snapshot()
    assert receipt['bow_recipe_sha256']==c.shot.sha(HERE.parent/'recurve_unwind_r29/bow.py')
    assert current['meshes']==receipt['baseline']['meshes'] and current['rest_bones']==receipt['baseline']['rest_bones']
    assert p.materials()==receipt['materials'] and old.mounts()==receipt['mounts']
    assert {a.name:old.action_hash(a) for a in bpy.data.actions if a.name!=m.ACTION}==receipt['original_actions']
    rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[m.ACTION];maximum=0.
    for j,f in enumerate(json.loads((HERE/'intended_samples.json').read_text())['frames']):
        bpy.context.scene.frame_set(j+1);bpy.context.view_layer.update()
        wanted=c.br.Pose(rig).fk({n:Matrix(mat) for n,mat in f['basis'].items()})
        maximum=max(maximum,max(abs(rig.pose.bones[n].matrix[i][k]-mat[i][k]) for n,mat in wanted.m.items() for i in range(4) for k in range(4)))
    assert maximum<2e-5,maximum
    m.write('saved_scene_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved':True,'fresh_reopen':True,'source_action_count':len(receipt['original_actions']),'samples':receipt['frame_count'],'native_matrix_max_error':maximum,'native_fps':bpy.context.scene.render.fps,'vendor_meshes_saved':False,'bow_recipe_sha256':c.shot.sha(HERE.parent/'recurve_unwind_r29/bow.py')})
    print('## R31 fresh reopen',maximum,flush=True)
if __name__=='__main__':{'build':build,'fresh':fresh}[sys.argv[sys.argv.index('--')+1]]()
