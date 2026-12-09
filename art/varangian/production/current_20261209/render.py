"""Render native Varangian frames directly from the approved action scenes."""
import argparse
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *

SPRITES = ROOT/'art/hoplite/sprites'
sys.path[:0] = [str(SPRITES),str(ROOT/'runtime/preview/tools'),str(ROOT/'art/hoplite/actions')]
import render_sprites as rs
import unit_varangian as slots

BOSSED_PATTERNS = frozenset(('petals', 'diamond'))

# This legacy script executes main on import. Load its shared geometry only.
import types
identity = ROOT/'runtime/preview/tools/render_identity_sprites.py'
renderer = types.ModuleType('identity_geometry')
renderer.__file__ = str(identity)
exec(compile(identity.read_text(encoding='utf-8').split('\ndef main():')[0],
             str(identity),'exec'),renderer.__dict__)


class MaskPass:
    def __init__(self,materials):
        self.outputs = []
        for material in materials:
            # Cycles falls back to white for the old diffuse-only melee blood.
            # Preserve the saved diffuse color when creating the node graph.
            if not material.use_nodes:
                diffuse = tuple(material.diffuse_color)
                material.use_nodes = True
                shader = next(node for node in material.node_tree.nodes if node.type=='BSDF_PRINCIPLED')
                shader.inputs['Base Color'].default_value = diffuse
            tree = material.node_tree
            output = next((node for node in tree.nodes if node.type=='OUTPUT_MATERIAL'
                           and node.is_active_output),None)
            if not output:
                continue
            surface = output.inputs['Surface']
            prior = surface.links[0].from_socket if surface.is_linked else None
            emission = tree.nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = ((1,0,0,1) if material.get('team_colour')
                                                       else (0,0,0,1))
            pattern = tree.nodes.get('Sprite_Team_Mask_Varangian_R2')
            if pattern:
                red = tree.nodes.new('ShaderNodeCombineColor')
                tree.links.new(pattern.outputs['Color'],red.inputs['Red'])
                tree.links.new(red.outputs['Color'],emission.inputs['Color'])
            self.outputs.append((tree,surface,prior,emission))

    def set(self,enabled):
        for tree,surface,prior,emission in self.outputs:
            if enabled:
                tree.links.new(emission.outputs[0],surface)
            elif prior:
                tree.links.new(prior,surface)
            elif surface.is_linked:
                tree.links.remove(surface.links[0])


def apply_shield(inventory,pattern,library):
    boards = [p['name'] for p in inventory['props'] if p['verts']==851 and p['name'].endswith('_Shield')]
    assert len(boards)==1,boards
    board = bpy.data.objects[boards[0]]
    source = board.data
    material_name = f'Varangian {pattern} | neutral'
    keeps_boss = pattern in BOSSED_PATTERNS
    surface_name = 'Varangian shield paint | '+('annulus' if keeps_boss else 'full face')
    with bpy.data.libraries.load(str(library),link=False) as (src,dst):
        dst.meshes = [surface_name]
        if not keeps_boss:
            dst.meshes.append('Varangian round shield | bossless')
        dst.materials = [material_name,'Varangian matching fire-gilded helmet shell']
    material, helmet = dst.materials
    assert material is not None and helmet is not None and all(dst.meshes)
    scale = max(v.co.length for v in source.vertices)/.436
    if not keeps_boss:
        board.data = dst.meshes[1]
        board.data.transform(Matrix.Scale(scale,4))
        assert len(board.data.vertices)==384
    for item in inventory['props']:
        if 'paint' in item['name'].lower():
            bpy.data.objects[item['name']].hide_render = True
    paint = bpy.data.objects.new('Varangian production shield paint',dst.meshes[0])
    bpy.context.scene.collection.objects.link(paint)
    paint.parent = board
    paint.matrix_parent_inverse = Matrix.Identity(4)
    paint.matrix_basis = Matrix.Scale(scale,4)
    paint.data.materials[0] = material
    assert (board.data.as_pointer() == source.as_pointer()) == keeps_boss
    return helmet, dict(boss=keeps_boss, board_vertices=len(board.data.vertices),
                        paint_surface=surface_name)


def gild(helmet):
    # Reuse the approved plate/trim shader. Load only its function definition.
    import importlib.util
    cat = ROOT/'art/cataphract/review/variant_fit_finish_r114'
    module = importlib.util.spec_from_file_location('cataphract_finish',cat/'materials.py')
    sys.path.insert(0,str(cat))
    adapter = importlib.util.module_from_spec(module)
    module.loader.exec_module(adapter)
    recipe = TOOLS/'shield_and_gilded_r1/render.py'
    code = recipe.read_text(encoding='utf-8').split('def finish_copy(',1)[1].split('\n\nroles = ',1)[0]
    namespace = {'bpy':bpy,'VAR':VAR,'calibrated_gold':adapter.calibrated_gold}
    exec(compile('def finish_copy('+code,str(recipe),'exec'),namespace)
    roles = {'Varangian_Armour_Torso':'torso','Varangian_Armour_BG':'lamellar',
             'Varangian_Helmet_Steel':'shell','Varangian_Helmet_Gold':'silver'}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or obj.hide_render:
            continue
        for slot in obj.material_slots:
            source = slot.material
            if source is None or source.get('team_colour') or 'padded' in source.name.lower():
                continue
            role = 'silver' if source.name=='Antique bronze clasp' else roles.get(obj.name)
            if role:
                slot.link = 'OBJECT'
                slot.material = helmet if role=='shell' else namespace['finish_copy'](source,role)


def time_of(state,phase,alternate,lo,hi,loadout):
    if state=='walk':
        fraction = (phase+.5*alternate)/16
    elif state=='idle':
        fraction = (phase-1)/24
    elif state=='celebrate':
        fraction = (phase-1)/15
    elif state.startswith('death'):
        # Keep the hit at native game speed, then fit the fall and its settle
        # into the remaining carrier frames before the corpse hold.
        return float(np.interp(phase,[1,9,23,24],
                               [lo,min(hi,lo+18),min(hi,lo+105),hi]))
    elif state=='climb':
        fraction = (phase-1)/12
    else:
        # Align the delivery near the native seventh phase, then keep recovery.
        anchors = {'danish_axe':(36,48),'sword_shield':(55,46),'one_hand_axe':(55,46)}
        hit = anchors[loadout][int(state[-1])]
        assert lo<hit<hi
        return float(np.interp(phase,[1,7,12],[lo,hit,hi]))
    return lo+fraction*(hi-lo)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--loadout',required=True,choices=tuple(slots.LOADOUTS))
    parser.add_argument('--state',required=True,choices=STATES)
    parser.add_argument('--pattern',required=True)
    parser.add_argument('--finish',required=True,choices=('steel','gilded'))
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--samples',type=int,default=16)
    parser.add_argument('--probe',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out = args.out.resolve()
    inputs = read(WORK/'inputs.json')
    assert args.pattern in inputs['appearance']['patterns']
    item = next(x for x in inputs['actions'] if (x['loadout'],x['state'])==(args.loadout,args.state))
    source, library = ROOT/item['scene'], ROOT/inputs['appearance']['library']
    assert sha(source)==item['scene_sha256'] and sha(library)==inputs['appearance']['library_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene = bpy.context.scene
    cfg = read(SPRITES/'sprite_config.json')
    rs.setup_render(cfg,args.samples)
    cam = rs.Camera(cfg)
    lights = rs.setup_lights(cfg,cfg['lighting']['preset'])
    scene.render.use_motion_blur = False
    scene.render.dither_intensity = 0
    turn = bpy.data.objects['Shared_Humanoid_Height']
    for obj in scene.objects:
        if obj.type=='MESH' and (obj.name=='Ground' or 'ladder' in obj.name.lower() or
                               args.state=='deathA' and 'blood' in obj.name.lower()):
            obj.hide_render = True
    inventory = read(WORK/'inventory.json')[item['scene']]
    helmet, shield = apply_shield(inventory,args.pattern,library)
    if args.finish=='gilded':
        gild(helmet)
    geometry = renderer.Geometry(cfg,cam,('Ground','Melee death blood','Overnight melee blood',
                                           'Varangian_Helmet_Mail','Varangian_Helmet_Gold',
                                           'Varangian_Helmet_Silver'))
    visible = geometry.meshes()[0]
    masks = MaskPass({slot.material for obj in visible for slot in obj.material_slots if slot.material})
    blood_objects = [obj.name for obj in visible if 'blood' in obj.name.lower()]
    if args.state=='deathA':
        assert not blood_objects
    if args.state=='deathC':
        assert blood_objects
    block = f'{args.loadout}_{args.state}'
    folder = args.out/'raw'/block
    folder.mkdir(parents=True,exist_ok=False)
    lo,hi = inventory['frames']
    plan = ([(p,f,False,1088+(p-1)*8+f) for p in range(1,13) for f in range(8)]
            if args.state=='climb' else slots.frames(block))
    if args.probe:
        plan = [plan[i] for i in sorted({0,len(plan)//2+2,len(plan)-1})]
    frames = []
    for phase,facing,alt,slot in plan:
        time = time_of(args.state,phase,alt,lo,hi,args.loadout)
        key = f'{block}_p{phase:02d}_f{facing}'+('x' if alt else '')
        frames.append(dict(key=key,block=block,phase=phase,facing=facing,alt=alt,source_frame=time,
                           slot=f'body_swordsman-{slot}'+('x' if alt else ''),
                           image=key+'.png',raw_mask=key+'_raw_m.png',shadow=key+'.shadow.npz',
                           source=dict(source=item['scene'],sha256=item['scene_sha256'],action=inventory['action'])))

    def pose(row):
        time = row['source_frame']
        scene.frame_set(int(time),subframe=time%1)
        turn.rotation_euler.z = math.radians((3-row['facing'])*45)
        bpy.context.view_layer.update()

    for row in frames:
        pose(row)
        if args.state=='climb':
            np.savez_compressed(folder/row['shadow'],pts32=np.zeros((0,2)),topology=np.array('no_shadow.npy'))
        else:
            row.update(geometry.frame(row['key'],folder))
    if args.state=='climb':
        np.save(folder/'no_shadow.npy',np.zeros((0,3),dtype=np.int32))
    for mask,field in [(False,'image'),(True,'raw_mask')]:
        masks.set(mask)
        rs.set_view(scene,cfg['render']['mask_view_transform'] if mask else cfg['render']['view_transform'],
                    'None' if mask else cfg['render']['look'])
        for row in frames:
            pose(row)
            rs.render_to(folder/row[field])
    masks.set(False)
    gear = renderer.Gear()
    gear.note(visible)
    write(folder/'frames.json',dict(schema='preview_unit_raw/1',unit=f'Varangian/{args.loadout}',
          file='body_swordsman',group=block,frames=frames,camera=cam.info(),
          shadow=cfg['shadow'],mask=cfg['mask'],lighting=lights,gear=gear.report(),
          appearance=dict(pattern=args.pattern,finish=args.finish,library_sha256=sha(library),shield=shield),
          source_action_range=[lo,hi],source_fps=inventory['fps'],blood_objects=blood_objects,
          render=dict(cfg['render'],samples=args.samples),atlas_pixels_per_unit=cfg['atlas']['pixels_per_unit']))
    print('Completed',block,args.pattern,args.finish,len(frames),flush=True)


if __name__=='__main__':
    main()
