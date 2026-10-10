"""New native garments from approved drape; retain raw samples, freeze playback."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *


def copy_settings(source,target):
    copied={}
    for field in source.bl_rna.properties:
        name=field.identifier
        if name=='rna_type' or field.is_readonly or field.type in ('POINTER','COLLECTION'):
            continue
        value=getattr(source,name)
        try:
            setattr(target,name,value)
            copied[name]=list(value) if field.is_array else value
        except (TypeError,AttributeError):
            pass
    return copied


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--guided',action='store_true')
    parser.add_argument('--wind-strength',type=float,default=20)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    r=json.loads(args.source.with_name('build.json').read_text())
    assert sha(args.source)==r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    scene.frame_set(1)
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    contacts=bpy.data.collections.new('R12 | isolated native contacts')
    scene.collection.children.link(contacts)
    effectors=bpy.data.collections.new('R12 | smooth headwind only')
    scene.collection.children.link(effectors)
    bpy.ops.object.effector_add(type='WIND',location=(0,-6,2))
    wind=bpy.context.object
    wind.name='R12 | gentle noise-free headwind'
    for collection in list(wind.users_collection):
        collection.objects.unlink(wind)
    effectors.objects.link(wind)
    wind.rotation_euler=Vector((0,1,.02)).normalized().to_track_quat('Z','Y').to_euler()
    wind.field.strength=args.wind_strength
    wind.field.noise=0
    wind.field.flow=1
    wind.hide_render=True
    colliders=[o for o in scene.objects if o.type=='MESH' and
               (o.name.startswith('Foot R1 | closed skin ') or
                (not o.hide_render and o.name not in GARMENTS))]
    for obj in colliders:
        contacts.objects.link(obj)
        obj.hide_viewport=False
        obj.hide_set(False)
        mod=next((m for m in obj.modifiers if m.type=='COLLISION'),None)
        if mod is None:
            mod=obj.modifiers.new('R12 | actual equipped surface','COLLISION')
        mod.show_viewport=mod.show_render=True
        obj.collision.thickness_outer=.014
        obj.collision.cloth_friction=.3
    native_records=[]
    arrays={}
    live_objects=[]
    scene.frame_end=r['end']
    for role,old_name in zip(('mantle','cloak'),GARMENTS):
        old=bpy.data.objects[old_name]
        obj=old.copy()
        obj.data=old.data.copy()
        obj.name='R12 | native '+role
        scene.collection.objects.link(obj)
        obj.hide_render=False
        obj.hide_viewport=False
        obj.hide_set(False)
        old.hide_render=True
        obj.animation_data_clear()
        constraint=obj.constraints.new('CHILD_OF')
        constraint.name='R12 | sewn torso frame'
        constraint.target, constraint.subtarget=rig,P+'Spine2'
        constraint.inverse_matrix=fit.world(rig,rig.pose.bones[P+'Spine2']).inverted()
        cloth=obj.modifiers.new('R12 | fresh native '+role,'CLOTH')
        # Simulation operates on the approved base mesh before display thickness/smoothing.
        with bpy.context.temp_override(object=obj,active_object=obj):
            bpy.ops.object.modifier_move_up(modifier=cloth.name)
        while list(obj.modifiers).index(cloth)>0:
            with bpy.context.temp_override(object=obj,active_object=obj):
                bpy.ops.object.modifier_move_up(modifier=cloth.name)
        original=next(m for m in bpy.data.objects['Foot R1 | '+role].modifiers if m.type=='CLOTH')
        copied=copy_settings(original.settings,cloth.settings)
        copied_collision=copy_settings(original.collision_settings,cloth.collision_settings)
        cloth.settings.quality=10
        support=None
        if args.guided:
            old_group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
            new_group=obj.vertex_groups.new(name='R12 | graded native rest support')
            upper_seam=max((obj.matrix_world@v.co).z for v in obj.data.vertices
                           if any(g.group==old_group and g.weight>.9 for g in v.groups))
            weights=[]
            for vertex in obj.data.vertices:
                point=obj.matrix_world@vertex.co
                old_weight=next((g.weight for g in vertex.groups if g.group==old_group),0)
                level=max(0,min(1,(point.z-.9)/2.8))
                weight=(.45+.22*level) if role=='mantle' else (.35+.30*level)
                if old_weight>.9 and point.z>=upper_seam-.20:
                    weight=1
                else:
                    weight=max(weight,min(.7,old_weight))
                new_group.add([vertex.index],weight,'REPLACE')
                weights.append(weight)
            cloth.settings.vertex_group_mass=new_group.name
            cloth.settings.pin_stiffness=3
            cloth.settings.goal_friction=40
            cloth.settings.air_damping=20
            support=dict(group=new_group.name,minimum=min(weights),maximum=max(weights),
                pin_stiffness=3,goal_damping=40,air_damping=20,
                hard_attachment_vertices=sum(w>.99 for w in weights),
                source_upper_seam_z=upper_seam,attachment_band=.20,rest_support=True)
        cloth.settings.effector_weights.collection=effectors
        cloth.settings.effector_weights.wind=1
        cloth.settings.effector_weights.turbulence=0
        cloth.collision_settings.collection=contacts
        cloth.collision_settings.use_collision=True
        cloth.collision_settings.use_self_collision=True
        cloth.collision_settings.collision_quality=8
        cloth.collision_settings.distance_min=.012
        cloth.collision_settings.self_distance_min=.01
        cloth.point_cache.frame_start,cloth.point_cache.frame_end=1,r['end']
        cloth.point_cache.use_disk_cache=True
        cloth.point_cache.name='inspection_r12_'+role
        group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
        pins=[v.index for v in obj.data.vertices if any(g.group==group and g.weight>.9 for g in v.groups)]
        assert len(pins)>5
        after=[m for m in obj.modifiers if m!=cloth]
        for mod in after:
            mod.show_viewport=False
        scene.frame_set(1)
        native_scene=args.out/'inspection_native.blend'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(native_scene),compress=True)
        bpy.context.view_layer.objects.active=obj
        print('NATIVE BAKE START',role,len(obj.data.vertices),r['end'],flush=True)
        with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
            bpy.ops.ptcache.free_bake()
            bpy.ops.ptcache.bake(bake=True)
        assert cloth.point_cache.is_baked
        states=[]
        for frame in range(1,r['end']+1):
            scene.frame_set(frame)
            ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=ev.to_mesh()
            coords=np.array([list(v.co) for v in mesh.vertices],dtype=np.float32)
            ev.to_mesh_clear()
            assert coords.shape==(len(obj.data.vertices),3) and np.isfinite(coords).all()
            assert np.abs(coords).max()<12,'Exploded native cloth'
            states.append(coords)
        states=np.array(states)
        arrays[role]=states
        display=obj.copy()
        display.data=obj.data.copy()
        display.name='R12 | frozen native '+role
        scene.collection.objects.link(display)
        for mod in list(display.modifiers):
            if mod.type=='CLOTH':
                display.modifiers.remove(mod)
            else:
                mod.show_viewport=mod.show_render=True
        for index,coords in enumerate([np.array([list(v.co) for v in display.data.vertices]),*states]):
            key=display.shape_key_add(name='Basis' if index==0 else f'Native {index:04d}')
            display.data.shape_keys.use_relative=False
            key.data.foreach_set('co',coords.ravel())
            key.interpolation='KEY_LINEAR'
        display.data.shape_keys.driver_add('eval_time').driver.expression=f'min(max(frame,1),{r["end"]})*10'
        cloth.show_viewport=cloth.show_render=False
        obj.hide_render=True
        obj.hide_set(True)
        for mod in after:
            mod.show_viewport=mod.show_render=True
        if role=='mantle':
            contacts.objects.link(display)
            display.modifiers.new('R12 | cape on fresh mantle','COLLISION')
            display.collision.thickness_outer=.012
            display.collision.cloth_friction=.3
        record=dict(role=role,object=obj.name,display=display.name,vertices=len(obj.data.vertices),
            pin_vertices=len(pins),native_settings=copied,collision_settings=copied_collision,
            guided_support=support,
            quality=10,collision_quality=8,self_collision=True,raw_frames=len(states),
            maximum_step=float(np.linalg.norm(np.diff(states,axis=0),axis=2).max()),
            end_start_max_delta=float(np.linalg.norm(states[r['end']-1]-states[r['start']-1],axis=1).max()))
        native_records.append(record)
        live_objects.append(obj)
        print('NATIVE BAKE DONE',role,json.dumps({k:v for k,v in record.items() if k not in ('native_settings','collision_settings')}),flush=True)
    np.savez_compressed(args.out/'native_cloth.npz',**arrays)
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    for obj in live_objects:
        obj.hide_render=True
        obj.hide_set(True)
    scene.frame_start,scene.frame_end=r['start'],r['end']
    scene.frame_set(r['start'])
    result=args.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(result),compress=True)
    report=dict(precloth_sha256=r['candidate_sha256'],candidate=str(result),candidate_sha256=sha(result),
        action=r['action'],start=r['start'],end=r['end'],fps=r['fps'],
        colliders=[o.name for o in colliders],garments=native_records,
        wind=dict(direction=[0,1,.02],strength=args.wind_strength,noise=0,isolated=True),
        raw_samples_sha256=sha(args.out/'native_cloth.npz'),
        deterministic=True,final_live_physics=0,postfilter=False,postprojection=False,
        body_build=str(args.source.with_name('build.json')),author_status='PROPOSED; complete saved geometry and visual review pending')
    (args.out/'bake.json').write_text(json.dumps(report,indent=2)+'\n')
    print('FROZEN COMPLETE',result,report['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()
