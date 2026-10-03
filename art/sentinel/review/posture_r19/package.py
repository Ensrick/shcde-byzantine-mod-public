"""Clean candidate/action and actual Cycles review output. No borrowed gear saved."""
import importlib.util,json,sys,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r19_correct',HERE/'correct.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
CANDIDATE=HERE/'Sentinel_Level_Shoot_Posture_R19.blend'
ACTION='Sentinel_Level_Shoot_Posture_R19'

def action_hash(a):
    fc=[]
    if a.is_action_legacy:fc=list(a.fcurves)
    else:
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:fc.extend(bag.fcurves)
    return c.shot.current.h.render.digest([[f.data_path,f.array_index,
        [[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]] for f in fc])

def value(v):
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    try:return [value(x) for x in v]
    except TypeError:return str(v)

def materials():
    return {m.name:{'diffuse':list(m.diffuse_color),'roughness':m.roughness,'metallic':m.metallic,
        'nodes':[[n.name,n.bl_idname,[[s.name,value(s.default_value)] for s in n.inputs if hasattr(s,'default_value')]] for n in m.node_tree.nodes] if m.node_tree else [],
        'links':[[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in m.node_tree.links] if m.node_tree else []} for m in bpy.data.materials}

def build():
    audit=json.loads((HERE/'audit.json').read_text())
    assert audit['contacts_pass'] and audit['posture_profile_pass']
    assert audit['frames_sha256']==c.shot.sha(HERE/'frames.json')
    bpy.ops.wm.open_mainfile(filepath=str(c.r18.CANDIDATE))
    baseline=c.shot.snapshot();mats=materials();actions={a.name:action_hash(a) for a in bpy.data.actions}
    rig=bpy.data.objects[c.br.RIG];saved_action=rig.animation_data.action
    saved_pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones};saved_frame=bpy.context.scene.frame_current
    fs=c.frames(type('RigHolder',(),{'rig':rig})());a=bpy.data.actions.new(ACTION);a.use_fake_user=True
    rig.animation_data.action=a
    order=[('draw',p) for p in c.bs.DRAW_TABLE]+[('aim',1)]+[('release',p) for p in c.bs.RELEASE_TABLE]
    indexed={(f['block'],f['phase']):f for f in fs};starts={}
    for index,key in enumerate(order):
        frame=index*3+1;starts.setdefault('_'.join(map(str,key)),frame)
        pose=indexed[key]['pose']
        for n,m in pose.basis().items():
            pb=rig.pose.bones[n];pb.matrix_basis=m
            pb.keyframe_insert('location',frame=frame,group=n)
            pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=frame,group=n)
            pb.keyframe_insert('scale',frame=frame,group=n)
    for fc in a.fcurves:
        for k in fc.keyframe_points:k.interpolation='CONSTANT'
    a['sentinel_review']='R19 upright level shot; original geometry/fingers retained; author review pending'
    a['carrier_fps']=40;a['carrier_updates']=129;a['held_phase_frames']=json.dumps(starts,sort_keys=True)
    rig.animation_data.action=saved_action
    bpy.context.scene.frame_set(saved_frame)
    for n,m in saved_pose.items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update()
    current=c.shot.snapshot()
    assert current['meshes']==baseline['meshes'] and current['rest_bones']==baseline['rest_bones']
    assert materials()==mats
    assert {a.name:action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),check_existing=False)
    c.json_write('preservation.json',{'source_sha256':c.shot.sha(c.r18.CANDIDATE),
        'candidate_sha256':c.shot.sha(CANDIDATE),'baseline':baseline,'materials':mats,'original_actions':actions,
        'new_action':ACTION,'phase_start_frames':starts,'author_review':'pending'})

def fresh():
    record=json.loads((HERE/'preservation.json').read_text());assert c.shot.sha(CANDIDATE)==record['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));state=c.shot.snapshot()
    assert state['meshes']==record['baseline']['meshes'] and state['rest_bones']==record['baseline']['rest_bones']
    assert materials()==record['materials']
    assert {a.name:action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==record['original_actions']
    rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[ACTION]
    fs=c.frames(type('RigHolder',(),{'rig':rig})());error=0
    for f in fs:
        bpy.context.scene.frame_set(record['phase_start_frames'][f'{f["block"]}_{f["phase"]}'])
        error=max(error,max(abs(rig.pose.bones[n].matrix[i][j]-m[i][j]) for n,m in f['pose'].m.items() for i in range(4) for j in range(4)))
    assert error<2e-5,error
    c.json_write('saved_scene_audit.json',{'fresh_reopen':True,'geometry_material_uv_weights_mount_rest_original_actions_preserved':True,
        'native_action_world_matrix_max_error':error,'phases_checked':17,'candidate_sha256':record['candidate_sha256'],
        'note':'Clean scene only; borrowed bow/helmet/arrow render geometry added in memory by R18 dressing adapter.'})

def clips():
    c.r18.CANDIDATE=CANDIDATE;sen=c.setup();fs=c.frames(sen);c.shot.OUT=c.OUT
    for f in fs:
        c.shot.render(sen,f,'close',45)
        c.shot.render(sen,f,'game',45,native=True)
        front=sen.H.to_3x3()@sen.chest_front(f['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
        c.shot.render(sen,f,'front',zero)
        c.shot.render(sen,f,'side',zero+90)
        print('## review rendered',f['block'],f['phase'],flush=True)
    # Matched cameras for the actual complaint phase.
    f=fs[3];front=sen.H.to_3x3()@sen.chest_front(f['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for label,angle in [('front',zero),('side',zero+90),('threequarter',zero+45)]:
        c.shot.render(sen,f,'after_'+label,angle)
        old=c.r18.poses(sen)[3];c.shot.render(sen,old,'before_matched_'+label,angle)
    hidden=sen.review_shield+[sen.quiver,bpy.data.objects['Hip_Quiver_Strap']]
    for o in hidden:o.hide_render=True
    for f in fs:c.shot.render(sen,f,'unobstructed',zero)
    for o in hidden:o.hide_render=False
    c.json_write('review_inputs.json',{'inputs':c.shot.inputs(),'candidate_sha256':c.shot.sha(CANDIDATE),
        'review_helpers_sha256':{p.name:c.shot.sha(p) for p in HERE.glob('*.py')},
        'motion_sha256':c.shot.sha(HERE/'frames.json'),'cycles':value(bpy.context.scene.cycles.device),
        'samples':bpy.context.scene.cycles.samples,'atlas_lights':[o.name for o in bpy.data.objects if o.type=='LIGHT'],
        'review_pending':True})

if __name__=='__main__':{'build':build,'fresh':fresh,'clips':clips}[sys.argv[sys.argv.index('--')+1]]()
