"""Production native R36 sequence; saved scene and motion remain unchanged.

blender -b out/hoplite_complete_r36_a.blend -t 6 -P render_motion.py -- --out out/review_a --device CPU
Default renders every native frame, including the exact recovery endpoint.
For a draft, --step 4 samples 60fps motion at 15fps plus the final endpoint.

Material marking, neutralization, overrides, mask and red tint are copied from
R20 prod_render.py. Only camera, resolution, samples and review timing change.
"""
import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

H = Path(__file__).resolve().parent
HOP = H.parents[1]
sys.path[:0] = [str(HOP / 'sleeve_join_r1'), str(HOP / 'actions'), str(HOP / 'sprites'), str(HOP / 'gear')]
sys.dont_write_bytecode = True
os.environ['HOPLITE_HELMET'] = 'metal'
import render_sprites as rs
import sleeve_colour_r2 as sleeve_colour, helmet_metal

REPO = H.parents[3]
DIRECTION_RECEIPT = H / 'out/directions_aj.json'
DIRECTION_SHA = '2031b8684989f89548a0381b00841ef06830431a11403f3f4d779796fa3a5bd2'
VIEW_OFFSETS = {}


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def portable(path):
    return Path(path).resolve().relative_to(REPO).as_posix()


def pose_digest(rig):
    basis = {b.name: [list(row) for row in b.matrix_basis] for b in rig.pose.bones}
    return hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest()


def phase_times(cycle):
    if 'knots' in cycle:
        phases = [{'t': float(k['t']), 'phase': k.get('phase', k.get('name', 'pose'))} for k in cycle['knots']]
    elif 'phase_times' in cycle:
        phases = [{'t': 0.0, 'phase': 'initial'}]
        phases += [{'t': float(t), 'phase': name} for name, t in cycle['phase_times'].items()]
    else:
        raise ValueError('Cycle requires knots or explicit phase_times')
    return sorted(phases, key=lambda k: k['t'])


def current_phase(t, phases, duration, cycle):
    if t <= 1e-8: return 'initial'
    if t >= duration - 1e-8:
        return 'shove finish / partial stroke' if cycle.get('motion_scope') == 'prefix' else 'complete recovery'
    if 'phase_times' in cycle:
        labels = {'ready': 'ready arms', 'shove': 'arm-led shove', 'lever': 'handle down / blade up',
                  'lift': 'loaded lift', 'toss': 'side toss', 'return': 'empty recovery', 'reset': 'recover initial'}
        for name, end in sorted(cycle['phase_times'].items(), key=lambda item: item[1]):
            if t <= float(end) + 1e-8: return labels.get(name, name)
    left = max((k for k in phases if k['t'] <= t + 1e-8), key=lambda k: k['t'])
    return cycle.get('phase_labels', {}).get(left['phase'], left['phase'])


def parse_frames(spec, start, end, step):
    if not spec:
        return sorted(set(range(start, end + 1, step)) | {end})
    result = []
    for item in spec.split(','):
        if ':' in item:
            values = list(map(int, item.split(':')))
            if len(values) not in (2, 3):
                raise ValueError('Frame range must be START:END[:STEP], inclusive')
            a, b = values[:2]
            stride = values[2] if len(values) == 3 else step
            if stride <= 0: raise ValueError('Frame step must be positive')
            result.extend(range(a, b + 1, stride))
        else:
            result.append(int(item))
    result = sorted(set(result))
    if not result or any(f < start or f > end for f in result):
        raise ValueError(f'Frames must be inside saved timeline {start}..{end}')
    return result


def load(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    a = np.array(im.pixels[:], dtype=np.float64).reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return a


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=H / 'out/review_motion')
    parser.add_argument('--views', default='front,back,left,right,front34,game')
    parser.add_argument('--frames', help='Comma list or inclusive START:END:STEP ranges')
    parser.add_argument('--static-checkpoint', action='store_true', help='Render one saved, unanimated diagnostic checkpoint; never a complete action')
    parser.add_argument('--step', type=int, default=1)
    parser.add_argument('--size', type=int, default=480)
    parser.add_argument('--samples', type=int, default=16)
    parser.add_argument('--device', choices=('OPTIX', 'CPU'), default='OPTIX')
    parser.add_argument('--resume', action='store_true', help='Resume only an identical pinned render manifest')
    parser.add_argument('--ortho', type=float, default=2.2)
    parser.add_argument('--focus', type=float, nargs=3, default=(0, -.40, .72))
    # Avoid Blender/Cycles' startup parser treating --cycle as an ambiguous
    # abbreviation of its own --cycles-* flags, before this script can run.
    parser.add_argument('--recipe-json', dest='cycle', type=Path, default=H / 'cycle.json')
    parser.add_argument('--diagnostic-hide-shield', action='store_true', help='Review-only unobstructed arm chain; never saves the scene')
    parser.add_argument('--diagnostic-clear-right', action='store_true', help='Hide back shield in right view only; other views remain equipped')
    parser.add_argument('--soil-preview', action='store_true', help='Preview-only dirt patch at z=0, for judging blade penetration; never saved')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if min(args.step, args.size, args.samples) <= 0 or args.size > 600 or args.ortho <= 0:
        raise ValueError('Size, samples, step and ortho must be positive; size may not exceed 600px')
    if sha(DIRECTION_RECEIPT) != DIRECTION_SHA:
        raise ValueError('Pinned anatomical direction receipt changed')
    direction = json.loads(DIRECTION_RECEIPT.read_text(encoding='utf-8'))
    VIEW_OFFSETS.update({name: tuple(Vector(vector) * 4) for name, vector in direction['camera_directions'].items()})
    VIEW_OFFSETS['front34'] = tuple((Vector(direction['camera_directions']['front']) + Vector(direction['camera_directions']['right'])).normalized() * 4)
    VIEW_OFFSETS['game'] = (-2.4, -2.4, 3.0)
    out = args.out.resolve()
    if not out.is_relative_to(H / 'out'):
        raise ValueError('Native review renders stay within owned R36/out')
    if out.exists() and any(out.iterdir()) and not args.resume:
        raise ValueError('Preserve prior frames; use a fresh output or explicit --resume')
    out.mkdir(parents=True, exist_ok=True)
    views = args.views.split(',')
    if not views or any(v not in VIEW_OFFSETS for v in views) or len(set(views)) != len(views):
        raise ValueError('Unknown or duplicate view; choices: ' + ','.join(VIEW_OFFSETS))
    scene = bpy.context.scene
    frames = parse_frames(args.frames, scene.frame_start, scene.frame_end, args.step)
    source = Path(bpy.data.filepath).resolve()
    if not source.is_file(): raise RuntimeError('Load a saved candidate scene first')
    source_hash = sha(source)
    metadata_path = out / 'render_manifest.json'
    existing = None
    if metadata_path.exists():
        existing = json.loads(metadata_path.read_text())
        if existing['source_sha256'] != source_hash:
            raise RuntimeError('Output belongs to another candidate hash; use a fresh output folder')
    cycle_hash = sha(args.cycle)
    cycle = json.loads(args.cycle.read_text(encoding='utf-8'))
    phases = phase_times(cycle)
    cfgpath = HOP / 'sprites/candidates/sleeve_match/sprite_config.candidate.json'
    cfg = json.loads(cfgpath.read_text())
    TEAM_RED = np.array((220, 57, 46)) / 255.0

    # Use the approved Chi-Rho's actual production selectors and shader hooks.
    # Its material is painted, not the retired blank team's material slot.
    paint_cfg=json.loads((HOP/'shield_icon_candidate/bright_gold_r6/chi_rho/sprite_config.candidate.json').read_text())
    cfg['team_colour']['regions']=[r for r in cfg['team_colour']['regions'] if r['object']!='Byzantine_Left_Forearm_Shield']+[r for r in paint_cfg['team_colour']['regions'] if r['object']=='Byzantine_Left_Forearm_Shield']
    sys.path.insert(0,str(HOP/'shield_icon_candidate/round2'))
    import decal
    original_neutral=rs.neutralize_team
    def neutral(mat,albedo):
        if mat.name!=decal.MATERIAL:return original_neutral(mat,albedo)
        nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];nt.links.new(nt.nodes['team_colour_texture'].outputs['Color'],bsdf.inputs['Base Color']);result=original_neutral(mat,albedo);mix=nt.nodes['Downloaded_Gold_Paint'];nt.links.new(bsdf.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return result
    rs.neutralize_team=neutral
    original_mask=rs.mask_material
    def painted_mask():
        mat=original_mask();obj=bpy.data.objects['Byzantine_Left_Forearm_Shield'];assert obj.get('hoplite_chi_rho')
        nt=mat.node_tree;comb=next(n for n in nt.nodes if n.type=='COMBINE_COLOR');team=comb.inputs['Red'].links[0].from_socket
        _,alpha=decal.nodes(nt,bpy.data.images[decal.IMAGE]);attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='OBJECT';attr.attribute_name='hoplite_chi_rho'
        flag=nt.nodes.new('ShaderNodeMath');flag.operation='MULTIPLY';nt.links.new(alpha,flag.inputs[0]);nt.links.new(attr.outputs['Fac'],flag.inputs[1]);inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;nt.links.new(flag.outputs[0],inv.inputs[1]);field=nt.nodes.new('ShaderNodeMath');field.operation='MULTIPLY';nt.links.new(team,field.inputs[0]);nt.links.new(inv.outputs[0],field.inputs[1]);nt.links.new(field.outputs[0],comb.inputs['Red']);return mat
    rs.mask_material=painted_mask

    # Preserve the R20 production material/mask recipe exactly.
    sleeve_colour.apply(cfg.get('sleeve_colour_candidate'))
    touched, regions = rs.mark_team_region(None, cfg['team_colour'])
    rs.remap_render_materials(cfg.get('render_material_overrides', []))
    rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'))
    helmet_metal.apply_from_env()
    by_mat = cfg['team_colour'].get('neutral_albedo_by_material', {})
    for m in touched:
        rs.neutralize_team(bpy.data.materials[m], by_mat.get(m, cfg['team_colour']['neutral_albedo']))
    rs.setup_render(cfg, args.samples)
    rs.setup_lights(cfg, cfg['lighting']['preset'])
    scene.cycles.device = 'CPU' if args.device == 'CPU' else 'GPU'
    if args.device == 'OPTIX':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == 'OPTIX'
        if not any(d.use for d in prefs.devices):
            raise RuntimeError('No enabled OptiX device')
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    for o in bpy.data.objects:
        if o.name in ('Ground', 'R13_Review_Ground') or o.name.startswith('IK_') or o.name.startswith('grip_'):
            o.hide_render = True
    review_shield=bpy.data.objects['Byzantine_Left_Forearm_Shield']
    shield_hidden_source=review_shield.hide_render
    if args.soil_preview:
        # Native procedural review context, independent of the saved character.
        # Top is exactly z=0; it occludes the buried blade during the deep press.
        material=bpy.data.materials.new('R36_Context_Soil_Material')
        material.use_nodes=True
        shader=material.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=(.12,.075,.035,1)
        shader.inputs['Roughness'].default_value=1.0
        shader.inputs['Metallic'].default_value=0.0
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=1,depth=.22,location=(0,-.5,-.11))
        patch=bpy.context.object;patch.name='R36_Preview_Soil'
        patch.scale=(1.10,1.10,1)
        patch.data.materials.append(material)
        patch['review_only']=True
    mask_mat = rs.mask_material()
    cam = scene.camera
    if cam is None:
        cd = bpy.data.cameras.new('ReviewCam')
        cam = bpy.data.objects.new('ReviewCam', cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.type = 'ORTHO'
    vl = bpy.context.view_layer
    focus = Vector(args.focus)
    rig = bpy.data.objects.get('Shared_Humanoid_CC0_Rig')
    if rig is None: raise RuntimeError('Expected Hoplite armature missing')
    fps = scene.render.fps / scene.render.fps_base
    duration = (scene.frame_end - scene.frame_start) / fps
    if args.static_checkpoint:
        if scene.frame_start != scene.frame_end or frames != [scene.frame_start]:
            raise ValueError('Static checkpoint must contain exactly its one saved ordinal frame')
        for obj in (rig, bpy.data.objects['B3_Shovel'], bpy.data.objects['B3_Soil_Lump'], review_shield):
            if obj.animation_data and (obj.animation_data.action or obj.animation_data.drivers or obj.animation_data.nla_tracks):
                raise ValueError('Static checkpoint must have no animation, driver or NLA controller')
        if scene.get('hoplite_motion_status') != 'DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY':
            validation = cycle.get('static_validation_receipt', {})
            validation_path = (REPO / validation.get('path', '')).resolve()
            if (not validation_path.is_relative_to(REPO) or not validation_path.is_file()
                    or sha(validation_path) != validation.get('sha256')):
                raise ValueError('Explicit validated static marker or pinned native pose receipt required')
            check = json.loads(validation_path.read_text(encoding='utf-8'))
            if 'rows' in check:
                check = next((row for row in check['rows'] if row.get('sha256') == source_hash), {})
            if not check.get('passed') or check.get('sha256') != source_hash:
                raise ValueError('Static receipt must pass and bind these exact native bytes')
    elif abs(float(cycle.get('fps', fps)) - fps) > 1e-6 or abs(float(cycle.get('duration', duration)) - duration) > 1e-5:
        raise ValueError('Saved native timeline must match the pinned cycle fps/duration')
    metadata = {
        'schema': 'hoplite_r36_native_motion_render/1', 'status': 'rendering',
        'static_validation_receipt': cycle.get('static_validation_receipt'),
        'source_scene': portable(source), 'source_sha256': source_hash,
        'render_script': portable(__file__), 'render_script_sha256': sha(__file__), 'production_recipe': portable(HOP / 'actions/dig_r20/prod_render.py'),
        'production_recipe_sha256': sha(HOP / 'actions/dig_r20/prod_render.py'),
        'sprite_config': portable(cfgpath), 'sprite_config_path': portable(cfgpath), 'sprite_config_sha256': sha(cfgpath),
        'cycle_path': portable(args.cycle), 'cycle_sha256': cycle_hash,
        'fps': fps, 'default_sample_step': args.step, 'frames': frames, 'views': views,
        'size_px': args.size, 'samples': args.samples, 'render_device': args.device, 'team_rgb': [220,57,46],
        'focus': list(focus), 'ortho_scale': args.ortho, 'team_regions': regions,
        'diagnostic_hidden_objects': ['Byzantine_Left_Forearm_Shield'] if args.diagnostic_hide_shield else [],
        'diagnostic_hidden_objects_by_view': {v:['Byzantine_Left_Forearm_Shield'] if args.diagnostic_hide_shield or (args.diagnostic_clear_right and v=='right') else [] for v in views},
        'view_labels': {v:('right (arm view)' if args.diagnostic_clear_right and v=='right' else v) for v in views},
        'preview_soil': {'enabled':args.soil_preview,'top_z_m':0.0,'bottom_z_m':-.22,'saved_in_candidate':False},
        'direction_receipt': portable(DIRECTION_RECEIPT), 'direction_receipt_sha256': DIRECTION_SHA,
        'camera_heading_basis': direction['camera_heading_basis'], 'fixed_anatomical_camera_vectors': direction['camera_directions'],
        'cardinal_views_level': True, 'front34_level': True, 'game_view': 'Original production raised offset (-2.4,-2.4,3.0)',
        'saved_timeline': {'start': scene.frame_start, 'end': scene.frame_end, 'duration_s': duration},
        'diagnostic_static_checkpoint': args.static_checkpoint,
        'phases': phases, 'full_timeline_endpoints_rendered': frames[0] == scene.frame_start and frames[-1] == scene.frame_end,
        'all_native_frames_rendered': frames == list(range(scene.frame_start, scene.frame_end + 1)),
        'scene_saved': False, 'coverage': 'Only these native frames; anatomy, contacts, soil physics and author review belong to independent motion reports.',
        'cameras': {}, 'records': [],
    }
    mutable_fields = ('status', 'cameras', 'records', 'native_image_count')
    identity = {k: v for k, v in metadata.items() if k not in mutable_fields}
    if existing:
        if {k: v for k, v in existing.items() if k not in mutable_fields} != identity:
            raise ValueError('Resume source/recipe/camera/settings differ from the pinned render')
        metadata = existing
    metadata_path.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    for name in views:
        (out / name).mkdir(exist_ok=True)
    for frame in frames:
        scene.frame_set(frame)
        vl.update()
        pose_before_render = pose_digest(rig)
        t = (frame-1)/fps if args.static_checkpoint else (frame-scene.frame_start)/fps
        phase = current_phase(t, phases, float(cycle['duration']) if args.static_checkpoint else duration, cycle)
        matching = [q for q in metadata['records'] if q['frame'] == frame]
        row = matching[0] if matching else {'frame': frame, 't': t, 'phase': phase, 'views': {}}
        if not matching: metadata['records'].append(row)
        for name in views:
            if name in row['views']:
                old = row['views'][name]
                if sha(out / old['image']) != old['sha256']: raise ValueError('Previously rendered PNG changed')
                continue
            review_shield.hide_render=shield_hidden_source or args.diagnostic_hide_shield or (args.diagnostic_clear_right and name=='right')
            off = Vector(VIEW_OFFSETS[name])
            cam.location = focus + off
            cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
            cam.data.ortho_scale = args.ortho
            vl.update()
            metadata['cameras'][name] = {
                'matrix_world': [list(r) for r in cam.matrix_world], 'offset': list(off),
                'projection': 'ORTHO', 'focus': list(focus), 'ortho_scale': args.ortho,
            }
            bp = out / name / f'_f{frame:05d}_beauty.png'
            mp = out / name / f'_f{frame:05d}_mask.png'
            vl.material_override = None
            rs.set_view(scene, cfg['render']['view_transform'], cfg['render']['look'])
            rs.render_to(bp)
            vl.material_override = mask_mat
            rs.set_view(scene, cfg['render']['mask_view_transform'])
            rs.render_to(mp)
            vl.material_override = None
            b, m = load(bp), load(mp)
            amt = m[:, :, 0:1]
            rgb = b[:, :, :3] * (1 - amt + amt * TEAM_RED)
            alpha = b[:, :, 3:4]
            bg = np.array((.86,.85,.82))
            comp = rgb * alpha + bg * (1-alpha)
            img = bpy.data.images.new(f'R36_{name}_{frame}', b.shape[1], b.shape[0], alpha=False)
            img.pixels = np.concatenate([comp, np.ones_like(alpha)],axis=2).ravel().tolist()
            image_path = out / name / f'f{frame:05d}.png'
            if image_path.exists(): raise ValueError('Unrecorded native output exists; preserve it and use a fresh output')
            img.filepath_raw = str(image_path); img.file_format = 'PNG'; img.save()
            bpy.data.images.remove(img)
            # Only these exact temporary outputs created by this render are removed.
            bp.unlink(); mp.unlink()
            hand_points = {}
            for side in 'lr':
                bone = rig.pose.bones['hand_'+side]
                centre = rig.matrix_world @ bone.head.lerp(bone.tail, .65)
                uv = world_to_camera_view(scene, cam, centre)
                hand_points[side] = [uv.x*args.size, (1-uv.y)*args.size]
            row['views'][name] = {
                'image': str(image_path.relative_to(out)), 'sha256': sha(image_path),
                'hand_crop_centres_px': hand_points,
                'hand_crop_limit': 'Projected hand-bone centre, not measured palm contact; occlusion may hide fingers.',
            }
            metadata_path.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
            print('R36_REVIEW_FRAME', frame, name, phase, flush=True)
        if pose_digest(rig) != pose_before_render: raise ValueError('Renderer changed the native pose')
        row['native_pose_basis_sha256'] = pose_before_render
        metadata_path.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    rs.set_view(scene, cfg['render']['view_transform'], cfg['render']['look'])
    if sha(source) != source_hash or sha(args.cycle) != cycle_hash:
        raise ValueError('Source scene or cycle changed while rendering')
    metadata['status'] = 'complete'
    metadata['native_image_count'] = sum(len(q['views']) for q in metadata['records'])
    metadata_path.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    print('R36_REVIEW_DONE', portable(metadata_path), flush=True)


if __name__ == '__main__': main()
