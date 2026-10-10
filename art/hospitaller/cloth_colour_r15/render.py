"""Matched native Cycles before/after, garment-role mask and native-team proofs."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import recipe
sys.path.insert(0,str(HERE.parent/'sword_inspection_idle_r12'))
from render_idle import trim_render_scene, atlas


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def mask_copy(mat,role=None):
    copy=mat.copy()
    nodes,links=copy.node_tree.nodes,copy.node_tree.links
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    emission=nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value=(0,0,0,1)
    if mat.get('r11_team_mask_node'):
        signal=nodes[mat['r11_team_mask_node']].outputs[0]
        if role is not None:
            multiply=nodes.new('ShaderNodeMixRGB')
            multiply.blend_type='MULTIPLY'
            multiply.inputs[0].default_value=1
            multiply.inputs[2].default_value=dict(coat=(1,0,0,1),cloak=(0,1,0,1),mantle=(0,0,1,1)).get(role,(0,0,0,1))
            links.new(signal,multiply.inputs[1])
            signal=multiply.outputs[0]
        links.new(signal,emission.inputs['Color'])
    links.new(emission.outputs[0],out.inputs['Surface'])
    return copy


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    r=json.loads(a.source.with_name('material.json').read_text())
    b=json.loads(a.source.with_name('bake.json').read_text())
    assert r['candidate_sha256']==sha(a.source)
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(b['start'])
    trim_render_scene(scene)
    cfg=json.loads((HERE.parents[1]/'hoplite/sprites/sprite_config.json').read_text())
    cfg['render'].update(threads=2,persistent_data=False)
    for role in ('key','fill'):
        light=cfg['lighting']['presets'][cfg['lighting']['preset']][role]
        light['offset_m']=[v*2.5 for v in light['offset_m']]
        light['size_m']*=2.5
        light['energy_w']*=6.25
    cfg['lighting']['target_m']=[0,0,2.1]
    atlas.setup_render(cfg,32)
    atlas.setup_lights(cfg,cfg['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use=device.type=='OPTIX'
    assert any(d.use for d in prefs.devices)
    scene.cycles.device='GPU'
    scene.render.resolution_x,scene.render.resolution_y=480,576
    scene.render.resolution_percentage=100
    scene.render.dither_intensity=0
    scene.cycles.seed=0
    scene.cycles.use_adaptive_sampling=False
    camera=bpy.data.objects.new('R15 matched review',bpy.data.cameras.new('R15 fixed camera'))
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera.data.type='ORTHO'
    camera.data.ortho_scale=8.8
    views=dict(front=(0,.15),right=(270,.15),quarter=(45,.15),rear=(180,.15),
        game=(315,math.tan(math.radians(cfg['camera']['elevation_deg']))))
    visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    base={o.name:list(o.data.materials) for o in visible}
    # Baseline copies are render-session-only. Black uses the same approved0.13
    # dye selector on both sides; it is not the native grey multiplier alone.
    before={name:list(mats) for name,mats in base.items()}
    for name,t in r['targets'].items():
        before[name][t['slot']]=recipe.layer(bpy.data.materials[t['original']],t['role'],balance=False)
    colours=json.loads(recipe.PALETTE.read_text())['colours']
    teams={label:next(c['rgb'] for c in colours if c['index']==i) for label,i in (('red',1),('blue',2),('black',6))}
    masks={}
    roles={name:t['role'] for name,t in r['targets'].items()}
    for variant,slots in (('before',before),('after',base)):
        for name,mats in slots.items():
            for mat in mats:
                for kind in ('mask','roles'):
                    key=(variant,mat.name,kind)
                    if key not in masks:
                        masks[key]=mask_copy(mat,roles.get(name,'other') if kind=='roles' else None)
    outputs=[]
    garments=[bpy.data.objects[g['display']] for g in b['garments']]
    for variant,slots in (('before',before),('after',base)):
        for team,rgb in teams.items():
            for name,t in r['targets'].items():
                recipe.select(base[name][t['slot']],rgb)
            for name,t in r['targets'].items():
                recipe.select(before[name][t['slot']],rgb,baseline=True)
            for state in ('clothed','bare'):
                for obj in garments:
                    obj.hide_render=state=='bare'
                for kind in ('neutral','mask','roles'):
                    if team!='red' and kind!='neutral':
                        continue
                    for obj in visible:
                        for slot,mat in zip(obj.material_slots,slots[obj.name]):
                            slot.material=mat if kind=='neutral' else masks[variant,mat.name,kind]
                    scene.cycles.use_denoising=kind=='neutral'
                    for view,(degrees,elevation) in views.items():
                        angle=math.radians(degrees)
                        target=Vector((0,-.25,2.7))
                        direction=Vector((math.sin(angle),-math.cos(angle),elevation)).normalized()
                        camera.location=target+direction*16
                        camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
                        path=a.out/f'{variant}_{team}_{state}_{kind}_{view}.png'
                        scene.render.filepath=str(path)
                        bpy.ops.render.render(write_still=True)
                        outputs.append(dict(path=str(path),sha256=sha(path),variant=variant,team=team,state=state,kind=kind,view=view))
                    print('R15 RENDERED',variant,team,state,kind,flush=True)
    (a.out/'render.json').write_text(json.dumps(dict(source_sha256=sha(a.source),frame=b['start'],
        engine='CYCLES',lighting=cfg['lighting']['preset'],samples=32,dimensions=[480,576],
        ortho_scale=8.8,teams=teams,views=list(views),files=outputs,palette_sha256=sha(recipe.PALETTE),
        before_black_dye=.13,after_black_dye=.13,matched_cameras_frame_lighting=True),indent=2)+'\n')
    print('MATCHED MATERIAL REVIEW COMPLETE',len(outputs),flush=True)


if __name__=='__main__':
    main()
