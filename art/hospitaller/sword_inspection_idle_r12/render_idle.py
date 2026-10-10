"""Paired garment visibility, source lighting and exact native-team mask passes."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
sys.path.insert(0,str(ART/'hoplite/sprites'))
import render_sprites as atlas


def trim_render_scene(scene):
    """Discard unused hidden history in this disposable render session only."""
    rig=bpy.data.objects['Templar']
    before={b.name:np.array(b.matrix).copy() for b in rig.pose.bones}
    keep={o for o in scene.objects if not o.hide_render}
    keep.add(rig)
    pending=list(keep)
    while pending:
        obj=pending.pop()
        references=[obj.parent]
        holders=[*obj.modifiers,*obj.constraints]
        if obj.type=='ARMATURE':
            holders.extend(c for bone in obj.pose.bones for c in bone.constraints)
        for holder in holders:
            for prop in holder.bl_rna.properties:
                if prop.type=='POINTER':
                    value=getattr(holder,prop.identifier,None)
                    if isinstance(value,bpy.types.Object):
                        references.append(value)
        for reference in references:
            if reference is not None and reference not in keep:
                keep.add(reference)
                pending.append(reference)
    removed=[]
    for obj in list(scene.objects):
        if obj not in keep and obj.type in ('MESH','ARMATURE','EMPTY'):
            removed.append(obj.name)
            bpy.data.objects.remove(obj,do_unlink=True)
    fit.update()
    assert max(float(np.max(np.abs(np.array(b.matrix)-before[b.name]))) for b in rig.pose.bones)<1e-6
    return dict(removed_hidden_objects=removed,kept_objects=sorted(o.name for o in keep),
                guard_pose_drift=0,source_file_unchanged=True,render_session_only=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frames',type=float,nargs='+')
    p.add_argument('--preview-fps',type=int,default=15)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--size',type=int,default=300)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--denoise',action=argparse.BooleanOptionalAction,default=True)
    p.add_argument('--gpu',action='store_true')
    p.add_argument('--trim',action='store_true')
    p.add_argument('--persistent',action='store_true')
    p.add_argument('--precloth',action='store_true')
    p.add_argument('--stages',nargs='+',default=['neutral','mask'],choices=['neutral','mask'])
    p.add_argument('--views',nargs='+',default=['front','right','quarter','game','rear','left'])
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    r=json.loads(a.source.with_name('build.json' if a.precloth else 'bake.json').read_text())
    if a.precloth:
        r['garments']=[dict(display=n) for n in GARMENTS]
    assert sha(a.source)==r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(int((a.frames or [r['start']])[0]))
    trimmed=trim_render_scene(scene) if a.trim else None
    cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())
    cfg['render'].update(threads=a.threads,persistent_data=a.persistent)
    for role in ('key','fill'):
        light=cfg['lighting']['presets'][cfg['lighting']['preset']][role]
        light['offset_m']=[v*2.5 for v in light['offset_m']]
        light['size_m']*=2.5
        light['energy_w']*=6.25
    cfg['lighting']['target_m']=[0,0,2.1]
    atlas.setup_render(cfg,a.samples)
    atlas.setup_lights(cfg,cfg['lighting']['preset'])
    devices=[]
    if a.gpu:
        preferences=bpy.context.preferences.addons['cycles'].preferences
        preferences.compute_device_type='OPTIX'
        preferences.refresh_devices()
        for device in preferences.devices:
            device.use=device.type=='OPTIX'
            devices.append(dict(name=device.name,type=device.type,enabled=device.use))
        assert any(device['enabled'] for device in devices),'No native OptiX render device'
        scene.cycles.device='GPU'
        scene.cycles.denoiser='OPTIX'
        # Session-only; never save shared Blender user preferences.
    scene.render.resolution_percentage=100
    scene.render.resolution_x,scene.render.resolution_y=a.size,round(a.size*1.2)
    scene.render.dither_intensity=0
    scene.cycles.seed=0
    scene.cycles.use_adaptive_sampling=False
    camera=bpy.data.objects.new('R12 | fixed complete-action review',bpy.data.cameras.new('R12 review'))
    scene.collection.objects.link(camera)
    camera.data.type='ORTHO'
    camera.data.ortho_scale=8.8
    scene.camera=camera
    garments=[bpy.data.objects[g['display']] for g in r['garments']]
    visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    base={o.name:list(o.data.materials) for o in visible}
    masks={}
    for obj in visible:
        obj.hide_viewport=False
        obj.hide_set(False)
        for mat in base[obj.name]:
            if mat.name in masks:
                continue
            mask=mat.copy()
            nodes,links=mask.node_tree.nodes,mask.node_tree.links
            output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
            emission=nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value=(0,0,0,1)
            if mask.get('r11_team_mask_node'):
                links.new(nodes[mask['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
            links.new(emission.outputs[0],output.inputs['Surface'])
            masks[mat.name]=mask
    views=dict(front=(0,.15),right=(270,.15),quarter=(45,.15),rear=(180,.15),left=(90,.15),game=(315,math.tan(math.radians(cfg['camera']['elevation_deg']))))
    frames=a.frames or [r['start']+i*r['fps']/a.preview_fps
                       for i in range(round((r['end']-r['start'])/r['fps']*a.preview_fps)+1)]
    helmet_regions=[]
    for stage in a.stages:
        for obj in visible:
            for slot,mat in zip(obj.material_slots,base[obj.name]):
                slot.material=masks[mat.name] if stage=='mask' else mat
        scene.cycles.use_denoising=a.denoise and stage=='neutral'
        for state in ('clothed','bare'):
            if a.persistent:
                # Clear cached shading when material or visibility context changes.
                scene.render.engine='BLENDER_WORKBENCH'
                scene.render.engine='CYCLES'
            for obj in garments:
                obj.hide_render=state=='bare'
            for view in a.views:
                degrees,elevation=views[view]
                angle=math.radians(degrees)
                target=Vector((0,-.25,2.7))
                direction=Vector((math.sin(angle),-math.cos(angle),elevation)).normalized()
                camera.location=target+direction*16
                camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
                for index,frame in enumerate(frames):
                    scene.frame_set(int(frame),subframe=frame%1)
                    path=a.out/f'{stage}_{state}_{view}_{index:03d}.png'
                    scene.render.filepath=str(path)
                    bpy.ops.render.render(write_still=True)
                    if stage=='neutral':
                        points,faces=fit.evaluated(bpy.data.objects['Helmet'])
                        polygons=[]
                        for face in faces:
                            p0,p1,p2=[points[i] for i in face]
                            normal=(p1-p0).cross(p2-p0)
                            if normal.dot(camera.location-(p0+p1+p2)/3)<=0:
                                continue
                            projected=[world_to_camera_view(scene,camera,p) for p in (p0,p1,p2)]
                            polygons.append([[p.x*a.size,(1-p.y)*round(a.size*1.2)] for p in projected])
                        helmet_regions.append(dict(state=state,view=view,index=index,frame=frame,polygons=polygons))
                print('RENDERED COMPLETE',stage,state,view,len(frames),flush=True)
    report=dict(candidate_sha256=sha(a.source),frames=frames,views=a.views,
        states=['clothed','bare'],stages=a.stages,samples=a.samples,
        dimensions=[a.size,round(a.size*1.2)],fps=r['fps'],preview_fps=a.preview_fps,duration=8,
        engine='CYCLES',lighting=cfg['lighting']['preset'],ortho_scale=8.8,
        denoising=a.denoise,threads=a.threads,persistent_data=a.persistent,
        devices=devices,gpu=a.gpu,
        trimmed=trimmed,
        native_team_mask='mask' in a.stages,live_physics=False,cloth_baked=not a.precloth,matching_rig_equipment=True,
        visibility_only=[g['display'] for g in r['garments']])
    (a.out/'render.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.out/'helmet_regions.json').write_text(json.dumps(helmet_regions)+'\n')


if __name__=='__main__':
    main()
