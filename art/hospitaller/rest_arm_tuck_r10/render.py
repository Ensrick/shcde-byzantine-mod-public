"""Fixed native-lit rest views, plus unobstructed shoulder/elbow/hand views."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'hoplite/sprites'))
import render_sprites as atlas


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    for name in ('source','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    receipt = json.loads(args.source.with_name('fit.json').read_text())
    assert sha(args.source) == receipt['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    cfg = json.loads((HERE.parents[1]/'hoplite/sprites/sprite_config.json').read_text())
    cfg['render'].update(threads=6,persistent_data=False)
    for role in ('key','fill'):
        light = cfg['lighting']['presets'][cfg['lighting']['preset']][role]
        light['offset_m'] = [v*2.5 for v in light['offset_m']]
        light['size_m'] *= 2.5
        light['energy_w'] *= 6.25
    cfg['lighting']['target_m'] = [0,0,2.1]
    atlas.setup_render(cfg,32)
    atlas.setup_lights(cfg,cfg['lighting']['preset'])
    scene.render.resolution_percentage = 100
    scene.render.resolution_x,scene.render.resolution_y = 520,620
    scene.render.dither_intensity = 0
    scene.cycles.seed = 0
    scene.cycles.use_adaptive_sampling = False
    camera = bpy.data.objects.new('R10 review camera',bpy.data.cameras.new('R10 review camera'))
    scene.collection.objects.link(camera)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 7.8
    scene.camera = camera
    meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    original_visibility = {o.name:o.hide_render for o in meshes}
    base = {o.name:list(o.data.materials) for o in meshes}
    masks = {}
    for obj in meshes:
        for mat in base[obj.name]:
            if mat.name in masks:
                continue
            mask = mat.copy()
            nodes,links = mask.node_tree.nodes,mask.node_tree.links
            output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            emission = nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = (0,0,0,1)
            if mask.get('r11_team_mask_node'):
                links.new(nodes[mask['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
            links.new(emission.outputs[0],output.inputs['Surface'])
            masks[mat.name] = mask
    shield_objects = {n for row in json.loads(scene['r9_shields']).values() for n in row['objects']}
    shield_objects.update(json.loads(scene['r9_common_supports']))
    omitted = shield_objects | {'R9 | posed static mantle','R6 | fitted static cloak'}
    modes = {'clothed':[('front',0),('right',270),('front_left',45),('left',90),('back',180)],
             'arms':[('front',0),('right',270),('oblique',310)]}
    for mode,views in modes.items():
        folder = args.out/mode
        folder.mkdir()
        for obj in meshes:
            obj.hide_render = original_visibility[obj.name] or (mode == 'arms' and obj.name in omitted)
        for stage in ('neutral','mask'):
            for obj in meshes:
                for slot,mat in zip(obj.material_slots,base[obj.name]):
                    slot.material = masks[mat.name] if stage == 'mask' else mat
            scene.cycles.use_denoising = stage == 'neutral'
            for name,degrees in views:
                target = Vector((0,0,2.3))
                a = math.radians(degrees)
                direction = Vector((math.sin(a),-math.cos(a),.15)).normalized()
                camera.location = target+direction*16
                camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
                scene.render.filepath = str(folder/f'{stage}_{name}_270.png')
                bpy.ops.render.render(write_still=True)
                print('RENDERED',mode,stage,name,flush=True)
    (args.out/'render.json').write_text(json.dumps(dict(source_sha256=sha(args.source),
        modes={k:[n for n,_ in views] for k,views in modes.items()},samples=32,
        lighting=cfg['lighting']['preset'],dimensions=[520,620],static_only=True,
        diagnostic_omitted=sorted(omitted)),indent=2)+'\n')


if __name__ == '__main__':
    main()
