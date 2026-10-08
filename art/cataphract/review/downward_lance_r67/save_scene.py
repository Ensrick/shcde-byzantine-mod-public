"""Freeze exactly the checked 100-frame review into a self-contained keyed scene.
Called with the original pose driver's namespace; no control re-solving.
"""
from pathlib import Path
import json,hashlib
import bpy,numpy as np

def save(ns, destination):
    rig,horse=ns['rig'],ns['horse']
    scene=ns['scene'];cape=ns['cloth'];plume=bpy.data.objects['Cataphract_Plume']
    protected_meshes={name:value for name,value in ns['meshes'].items() if name not in [cape.name,plume.name]}
    mesh_changes=[name for name,value in protected_meshes.items() if ns['c'].mesh_hash(bpy.data.objects[name])!=value]
    assert not mesh_changes,mesh_changes
    tracked=[rig,horse,ns['shield'],bpy.data.objects['Cataphract_Cloak_Brooch']]
    records=[]; protected_world=[];protected_props=[]
    def channels(value):
        rot=list(value.rotation_quaternion) if value.rotation_mode=='QUATERNION' else (
            list(value.rotation_axis_angle) if value.rotation_mode=='AXIS_ANGLE' else list(value.rotation_euler))
        return (list(value.location),rot,list(value.scale))
    for frame in range(101):
        ns['pose'](frame)
        records.append({
            'objects':{o.name:channels(o) for o in tracked},
            'bones':{o.name:{p.name:channels(p) for p in o.pose.bones} for o in [rig,horse]},
        })
        protected_world.append({o.name:{p.name:np.array(o.matrix_world@p.matrix) for p in o.pose.bones} for o in [rig,horse]})
        protected_props.append({o.name:np.array(o.matrix_world) for o in tracked if o.type!='ARMATURE'})
    def set_channels(value, data, frame):
        value.location=data[0];value.scale=data[2]
        attr='rotation_quaternion' if value.rotation_mode=='QUATERNION' else (
            'rotation_axis_angle' if value.rotation_mode=='AXIS_ANGLE' else 'rotation_euler')
        setattr(value,attr,data[1])
        for name in ['location',attr,'scale']:value.keyframe_insert(data_path=name,frame=frame)
    for ob in tracked:
        ob.animation_data_create();ob.animation_data.action=bpy.data.actions.new('R67_Protected_'+ob.name)
    for frame,data in enumerate(records):
        for ob in tracked:set_channels(ob,data['objects'][ob.name],frame)
        for arm in [rig,horse]:
            for bone in arm.pose.bones:set_channels(bone,data['bones'][arm.name][bone.name],frame)
    for ob,key in [(cape,'cape'),(plume,'plume')]:
        raw=ns['CLOTH'][key]
        assert raw.shape[0]==101
        if ob.data.shape_keys:ob.shape_key_clear()
        ob.data.vertices.foreach_set('co',raw[0].ravel());ob.data.update()
        ob.shape_key_add(name='Basis')
        for phase in range(100):
            block=ob.shape_key_add(name=f'R67_Phase_{phase:03d}')
            block.data.foreach_set('co',raw[phase].ravel())
            times={0:0.0,100:0.0,phase:1.0}
            if phase>0:times[phase-1]=0.0
            times[phase+1]=0.0
            if phase==0:times[100]=1.0;times[99]=0.0
            for frame,value in sorted(times.items()):block.value=value;block.keyframe_insert(data_path='value',frame=frame)
    for action in bpy.data.actions:
        if action.name.startswith('R67_') or action in [o.data.shape_keys.animation_data.action for o in [cape,plume]]:
            for curve in action.fcurves:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
    scene.render.fps=40;scene.frame_start=0;scene.frame_end=99
    scene['R67_status']='PROPOSED complete medium lance adaptation; frozen PBD trajectory, author review pending'
    scene['R67_source']='Approved Border Rider R127 medium thrust adapted through Cataphract native controls; measured 5/12 shaft grip; fresh cape and approved plume resampling'
    max_pose_error=0.0;max_cape_error=0.0;guard_failures=[]
    for frame in range(101):
        scene.frame_set(frame);bpy.context.view_layer.update()
        for arm in [rig,horse]:
            for p in arm.pose.bones:
                max_pose_error=max(max_pose_error,float(np.abs(np.array(arm.matrix_world@p.matrix)-protected_world[frame][arm.name][p.name]).max()))
        for name,expected in protected_props[frame].items():
            max_pose_error=max(max_pose_error,float(np.abs(np.array(bpy.data.objects[name].matrix_world)-expected).max()))
        failures=[v for v in ns['guard'].inspect(rig)['failures'] if v!='rest elbow too high']
        if failures:guard_failures.append({'frame':frame,'failures':failures})
        values=np.array([list(v.co) for v in cape.data.shape_keys.key_blocks['Basis'].data])
        for block in cape.data.shape_keys.key_blocks[1:]:
            if block.value:values+=block.value*(np.array([list(v.co) for v in block.data])-np.array([list(v.co) for v in cape.data.shape_keys.key_blocks['Basis'].data]))
        max_cape_error=max(max_cape_error,float(np.abs(values-ns['CLOTH']['cape'][frame%100]).max()))
    assert max_pose_error<5e-6,max_pose_error
    assert max_cape_error<2e-6,max_cape_error
    assert not guard_failures,guard_failures
    scene.frame_set(0)
    path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True)
    arrays={arm.name:np.array([[protected_world[f][arm.name][p.name] for p in arm.pose.bones] for f in range(101)]) for arm in [rig,horse]}
    arrays.update({'PROP_'+name:np.array([protected_props[f][name] for f in range(101)]) for name in protected_props[0]})
    np.savez_compressed(path.with_suffix('.poses.npz'),**arrays)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    receipt={'scene':str(path),'sha256':sha,'status':'PROPOSED, not approved or deployed',
             'integer_samples':101,'pose_matrix_max_error':max_pose_error,'cape_key_max_error':max_cape_error,
             'native_attack_guard_failures':guard_failures,'fps':40,'period_frames':100,
             'physics':'Frozen custom PBD cape samples; native Cloth modifier remains disabled to avoid double simulation.',
             'scope':'Integer source poses/cache samples checked. Subframe contacts and author visual approval pending.'}
    receipt['protected_other_mesh_signatures']=protected_meshes
    receipt['protected_other_mesh_changes']=mesh_changes
    path.with_suffix('.json').write_text(json.dumps(receipt,indent=2))
    print('## R67 saved scene',json.dumps(receipt),flush=True)
