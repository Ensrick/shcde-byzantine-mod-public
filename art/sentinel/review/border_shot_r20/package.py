"""Save clean source-derived motion and verify independently after reopening."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_adapter_package',HERE/'adapt.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sp=importlib.util.spec_from_file_location('r20_preservation',HERE.parent/'posture_r19/package.py');p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
CANDIDATE=HERE/'Sentinel_Border_Rider_Shot_R20.blend';ACTION='Sentinel_Border_Rider_Shot_R20'
def mounts():
    return {o.name:{'parent':o.parent.name if o.parent else None,'type':o.parent_type,'bone':o.parent_bone,
        'basis':a.shot.plain(o.matrix_basis),'inverse':a.shot.plain(o.matrix_parent_inverse)} for o in bpy.data.objects if o.type=='MESH'}
def build():
    audit=json.loads((HERE/'audit.json').read_text())
    assert audit['frames_sha256']==a.shot.sha(HERE/'frames.json')
    assert all(r['surface_pairs']==0 and r['contained']==0 for r in audit['phases'])
    bpy.ops.wm.open_mainfile(filepath=str(a.r18.CANDIDATE))
    baseline=a.shot.snapshot();mats=p.materials();actions={x.name:p.action_hash(x) for x in bpy.data.actions};attachments=mounts()
    rig=bpy.data.objects[a.br.RIG];saved_action=rig.animation_data.action
    saved_pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones};saved_frame=bpy.context.scene.frame_current
    fs=a.frames(type('RigHolder',(),{'rig':rig})());action=bpy.data.actions.new(ACTION);action.use_fake_user=True
    rig.animation_data.action=action
    starts={}
    for index,phase in enumerate(a.DONOR['shot_table']):
        frame=index*2+1;starts.setdefault(str(phase),frame)
        for n,m in fs[phase-1]['pose'].basis().items():
            pb=rig.pose.bones[n];pb.matrix_basis=m
            pb.keyframe_insert('location',frame=frame,group=n)
            pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=frame,group=n)
            pb.keyframe_insert('scale',frame=frame,group=n)
    for fc in action.fcurves:
        for k in fc.keyframe_points:k.interpolation='CONSTANT'
    action['source']='Border Rider R36/R38, 32-phase shooting fitted to Sentinel geometry'
    action['review']='Author review pending; source cadence 78 updates at 40 fps; Archer carrier resampling not installed'
    action['phase_starts']=json.dumps(starts)
    rig.animation_data.action=saved_action;bpy.context.scene.frame_set(saved_frame)
    for n,m in saved_pose.items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update()
    current=a.shot.snapshot()
    assert current['meshes']==baseline['meshes'] and current['rest_bones']==baseline['rest_bones']
    assert p.materials()==mats and mounts()==attachments
    assert {x.name:p.action_hash(x) for x in bpy.data.actions if x.name!=ACTION}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),check_existing=False)
    a.write('preservation.json',{'source_sha256':a.shot.sha(a.r18.CANDIDATE),'candidate_sha256':a.shot.sha(CANDIDATE),
        'baseline':baseline,'materials':mats,'mounts':attachments,'original_actions':actions,'new_action':ACTION,'phase_starts':starts})
def fresh():
    record=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    snap=a.shot.snapshot();assert snap['meshes']==record['baseline']['meshes'] and snap['rest_bones']==record['baseline']['rest_bones']
    assert p.materials()==record['materials'] and mounts()==record['mounts']
    assert {x.name:p.action_hash(x) for x in bpy.data.actions if x.name!=ACTION}==record['original_actions']
    rig=bpy.data.objects[a.br.RIG];rig.animation_data.action=bpy.data.actions[ACTION];fs=a.frames(type('RigHolder',(),{'rig':rig})())
    error=0
    for f in fs:
        bpy.context.scene.frame_set(record['phase_starts'][str(f['phase'])])
        error=max(error,max(abs(rig.pose.bones[n].matrix[i][j]-m[i][j]) for n,m in f['pose'].m.items() for i in range(4) for j in range(4)))
    assert error<2e-5,error
    a.write('saved_scene_audit.json',{'fresh_reopen':True,'geometry_uvs_weights_materials_rest_mounts_original_actions_preserved':True,
        'candidate_sha256':a.shot.sha(CANDIDATE),'native_matrix_max_error':error,'phases':32})
def clips():
    a.r18.CANDIDATE=CANDIDATE;sen=a.setup();fs=a.frames(sen);a.shot.OUT=a.OUT
    front=sen.H.to_3x3()@sen.chest_front(fs[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for f in fs:
        for name,turn in (('close',45),('front',zero),('side',zero+90)):
            a.render(sen,f,name,turn)
        a.render(sen,f,'game',45,native=True)
        hidden=sen.review_shield+[sen.quiver,bpy.data.objects['Hip_Quiver_Strap']]
        for obj in hidden:obj.hide_render=True
        a.render(sen,f,'unobstructed',zero)
        for obj in hidden:obj.hide_render=False
        print('## R20 rendered',f['phase'],flush=True)
    a.write('review_inputs.json',{'candidate_sha256':a.shot.sha(CANDIDATE),'frames_sha256':a.shot.sha(HERE/'frames.json'),
        'source_inputs':a.shot.inputs(),'review_helpers_sha256':{x.name:a.shot.sha(x) for x in HERE.glob('*.py')},
        'coverage':'32 current-equipped motion phases; fixed front/side/three-quarter views, unobstructed arms, atlas camera/light/tint. Source timing 1.95 seconds; not Archer runtime timing.',
        'author_review':'pending','installed':False})
if __name__=='__main__':{'build':build,'fresh':fresh,'clips':clips}[sys.argv[sys.argv.index('--')+1]]()
