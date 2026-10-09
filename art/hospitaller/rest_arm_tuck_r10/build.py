"""A bounded upper-arm tuck from the exact R9 rest; preserve all source assets."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'rest_cloth_shields_r9'))
sys.path.insert(0, str(HERE.parents[1]/'tools'))
from probe import fit, audit as regions, module
from guard_check import limits
from audit import actions
from shields import select
import anim_cookbook as ac

native = module('native_guard_r10', HERE.parent/'rest_wrist_r8/guard.py')
preserve = module('preserve_r10', HERE.parents[1]/'reference_workflow/checks/compare_preservation.py')
SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-cloth-shields-r9-20261009/shields_c/rest_cloth_shields_r9.blend')
HASH = '135071a46c500bf2b5a948c5ff523604f9f12322bd0b8e413cc4734f1e32f3a9'
P = 'mixamorig:'
SWORD = ['Foot R6 | '+n for n in ('Blade_low', 'Guard_low', 'Hild_low', 'R4 | Arming Sword D octagonal pommel')]


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def assets():
    # Hash each datablock before visiting the next; do not retain the entire donor bank.
    result = {'meshes':{},'materials':{},'images':{},'rig':{}}
    limitations = []
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        record = dict(data_name=mesh.name,coordinates=[list(v.co) for v in mesh.vertices],
            edges=[list(e.vertices) for e in mesh.edges],
            polygons=[(list(p.vertices),p.material_index,p.use_smooth) for p in mesh.polygons],
            uv_layers={u.name:[list(d.uv) for d in u.data] for u in mesh.uv_layers},
            uv_active_render=[u.name for u in mesh.uv_layers if u.active_render],
            vertex_groups=[(g.index,g.name,g.lock_weight) for g in obj.vertex_groups],
            weights=[[(g.group,g.weight) for g in v.groups] for v in mesh.vertices],
            material_bindings=[(s.link,s.material.name if s.material else None) for s in obj.material_slots],
            shape_keys=None if mesh.shape_keys is None else dict(use_relative=mesh.shape_keys.use_relative,
                keys=[dict(name=k.name,coordinates=[list(v.co) for v in k.data],relative=k.relative_key.name,
                           group=k.vertex_group,interpolation=k.interpolation,mute=k.mute,frame=k.frame,
                           minimum=k.slider_min,maximum=k.slider_max) for k in mesh.shape_keys.key_blocks]),
            parent=obj.parent.name if obj.parent else None,parent_type=obj.parent_type,parent_bone=obj.parent_bone,
            matrix_parent_inverse=[list(row) for row in obj.matrix_parent_inverse])
        result['meshes'][obj.name] = preserve.digest(record)
        del record
    for mat in bpy.data.materials:
        result['materials'][mat.name] = preserve.digest(dict(properties=preserve.rna_payload(mat,'materials/'+mat.name,
            limitations,{'node_tree','animation_data','texture_paint_images','texture_paint_slots'}),
            node_tree=preserve.node_tree_payload(mat.node_tree,limitations)))
    for image in bpy.data.images:
        packed = [hashlib.sha256(bytes(e.packed_file.data)).hexdigest() for e in image.packed_files]
        if not packed and image.packed_file is not None:
            packed = [hashlib.sha256(bytes(image.packed_file.data)).hexdigest()]
        if not packed:
            limitations.append(dict(path=image.name,reason='unpacked image pixels not hashed'))
        result['images'][image.name] = preserve.digest(dict(size=list(image.size),source=image.source,
            colorspace=image.colorspace_settings.name,alpha_mode=image.alpha_mode,packed=packed,
            external=None if packed else bpy.path.abspath(image.filepath)))
    rig = bpy.data.objects['Templar']
    result['rig'] = {b.name:preserve.digest(dict(parent=b.parent.name if b.parent else None,
        matrix=[list(row) for row in b.matrix_local],length=b.length,deform=b.use_deform,
        inherit_scale=b.inherit_scale,rotation_mode=rig.pose.bones[b.name].rotation_mode)) for b in rig.data.bones}
    return result,limitations


def contacts():
    body = bpy.data.objects['Foot R1 | body']
    surfaces = {n:fit.evaluated(bpy.data.objects[n]) for n in
                ('Foot R1 | body', 'Helmet', 'R9 | posed static mantle', 'R6 | fitted static cloak')}
    mantle = surfaces['R9 | posed static mantle']
    result = {'mantle':{}, 'sword':{}}
    for side in ('Right', 'Left'):
        region = regions.selection(body, [side+'Arm', side+'ForeArm'], .35)
        result['mantle'][side] = dict(selection=region[2], crossings=len(fit.crossings(*mantle, *region[:2])))
    for name in ('Foot R1 | body', 'Helmet'):
        result['mantle'][name] = len(fit.crossings(*mantle, *surfaces[name]))
    for name in SWORD:
        mesh = fit.evaluated(bpy.data.objects[name])
        result['sword'][name] = {n:len(fit.crossings(*mesh, *surface)) for n,surface in surfaces.items()
                                if not (name.endswith('Hild_low') and n == 'Foot R1 | body')}
    lower = regions.selection(body, ['RightForeArm'], .55)
    torso = regions.selection(body, ['Spine'], .55)
    result['right_forearm_torso'] = dict(forearm=lower[2], torso=torso[2],
                                        crossings=len(fit.crossings(*lower[:2], *torso[:2])))
    return result


def require_clear(result):
    assert result['mantle']['Right']['crossings'] == result['mantle']['Left']['crossings'] == 0, result
    assert result['mantle']['Foot R1 | body'] == result['mantle']['Helmet'] == 0, result
    assert not any(v for row in result['sword'].values() for v in row.values()), result
    assert result['right_forearm_torso']['crossings'] == 0, result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    assert sha(SOURCE) == HASH
    receipt = json.loads(SOURCE.with_name('fit.json').read_text())
    assert receipt['candidate_sha256'] == HASH
    ancestor = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-wrist-r8-20261009/candidate_f/rest_wrist_r8.blend')
    axis_receipt = json.loads(ancestor.with_name('fit.json').read_text())
    assert sha(ancestor) == axis_receipt['candidate_sha256'] == '2abc5d3d38818ac426a5468c1a38800726245a2eb4f4829230f9b0f5be32c950'
    receipt['r8_sword_axis'] = axis_receipt['r8_sword_axis']
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    upper, lower, hand = [rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
    guard = native.RestGuard(rig, receipt['r8_sword_axis'])
    baseline_guard = guard.check()
    original_limits = limits(rig)
    # Hidden alternatives have deferred transforms: evaluate the same choices on both sides.
    for choice in json.loads(scene['r9_shields']):
        select(scene,choice)
    select(scene,'templar_heater')
    original_actions = actions()
    original_assets, limitations = assets()
    print('SOURCE SEALED', {k:len(v) for k,v in original_assets.items()}, flush=True)
    matrices = {}
    for f in (1,60.5,135,269.5,270):
        scene.frame_set(int(f),subframe=f%1)
        matrices[f] = {o.name:np.array(o.matrix_world).copy() for o in bpy.data.objects if o.type == 'MESH'}
        for choice in json.loads(scene['r9_shields']):
            select(scene,choice)
    scene.frame_set(270)
    select(scene,'templar_heater')
    collision_mounts = {}
    for suffix in ('RightArm','RightForeArm','RightHand'):
        obj = bpy.data.objects['Foot R1 | closed skin '+P+suffix]
        assert obj.parent == rig and obj.parent_type == 'BONE' and obj.parent_bone == P+suffix and obj.hide_render
        collision_mounts[obj.name] = fit.world(rig,rig.pose.bones[obj.parent_bone]).inverted() @ obj.matrix_world
    source_q = {b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
    mounts = {n:fit.world(rig, hand).inverted() @ bpy.data.objects[n].matrix_world for n in SWORD}
    baseline_positions = {n:list(fit.position(rig, b)) for n,b in [('shoulder',upper),('elbow',lower),('wrist',hand)]}
    baseline_contacts = contacts()
    require_clear(baseline_contacts)
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    original_world_q = fit.world(rig, upper).to_quaternion()
    blade = Vector(baseline_guard['blade_direction']).normalized()
    attempts = []

    # Rotate the connected chain about the blade axis, rather than rolling the wrist.
    for degrees in (10, 8, 6):
        for b in rig.pose.bones:
            b.rotation_quaternion = source_q[b.name]
        fit.update()
        fit.set_rotation(rig, upper, Quaternion(blade, math.radians(degrees)) @ original_world_q)
        # A hundredth-degree down bias keeps the strict blade bound off its float boundary.
        fit.set_rotation(rig, hand, Quaternion(Vector((1,0,0)), math.radians(.01)) @ fit.world(rig,hand).to_quaternion())
        for name,mount in mounts.items():
            bpy.data.objects[name].matrix_world = fit.world(rig,hand) @ mount
        fit.update()
        try:
            measured = guard.check()
            checked = contacts()
            require_clear(checked)
            lateral_before = abs(baseline_positions['elbow'][0]-baseline_positions['shoulder'][0])
            lateral_after = abs(fit.position(rig,lower).x-fit.position(rig,upper).x)
            assert lateral_after < lateral_before-.025
            attempts.append(dict(degrees=degrees, accepted_for_review=True, measured=measured, contacts=checked))
            break
        except (ValueError, AssertionError) as error:
            attempts.append(dict(degrees=degrees, accepted_for_review=False, rejection=str(error)))
    else:
        (args.out/'rejected.json').write_text(json.dumps(dict(attempts=attempts),indent=2)+'\n')
        raise ValueError('No small connected tuck passed the unchanged guard and actual contacts')

    negative_tests = []
    for amount in (-90,90):
        before = tuple(hand.rotation_quaternion)
        try:
            guard.attempt(lambda: setattr(hand,'rotation_quaternion', hand.rotation_quaternion @
                                         Quaternion(Vector((0,1,0)), math.radians(amount))))
            raise AssertionError('Excessive wrist roll accepted')
        except ValueError as error:
            assert tuple(hand.rotation_quaternion) == before
            negative_tests.append(dict(wrist_roll=amount, rejected=True, exact_rollback=True, reason=str(error)))
    keys = {}
    for b in rig.pose.bones:
        for path, values in [('rotation_quaternion',b.rotation_quaternion),('location',b.location),('scale',b.scale)]:
            for index,value in enumerate(values):
                keys[(f'pose.bones["{b.name}"].'+path,index)] = [1,value,270,value]
    guard.check()
    ac.write_keys('Foot R10 | small right upper arm rest tuck static', rig, keys)
    scene.frame_set(270)
    assert limits(rig) == original_limits
    candidate = args.out/'rest_arm_tuck_r10.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    candidate_sha = sha(candidate)
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False,use_scripts=False)
    scene, rig = bpy.context.scene,bpy.data.objects['Templar']
    after_assets, after_limitations = assets()
    assert after_assets == original_assets, 'Asset/weight/UV/material/rest preservation failed'
    print('REOPENED ASSETS PASS',flush=True)
    after_actions = actions()
    assert all(after_actions[n] == h for n,h in original_actions.items())
    assert limits(rig) == original_limits
    print('REOPENED ACTIONS AND LIMITS PASS',flush=True)
    new_guard = native.RestGuard(rig,receipt['r8_sword_axis'])
    samples = []
    shapes = json.loads(scene['r9_shields'])
    for choice in shapes:
        select(scene,choice)
    select(scene,'templar_heater')
    for frame in (1,60.5,135,269.5,270):
        scene.frame_set(int(frame), subframe=frame%1)
        measured = new_guard.check()
        checked = contacts()
        require_clear(checked)
        assert max(float(np.max(np.abs(np.array(fit.world(rig,rig.pose.bones[P+'RightHand']).inverted() @
                                                bpy.data.objects[n].matrix_world)-np.array(m))))
                   for n,m in mounts.items()) < 2e-5
        assert all(float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-m))) < 1e-5
                   for n,m in matrices[frame].items() if n not in SWORD and n not in collision_mounts)
        for name,mount in collision_mounts.items():
            obj = bpy.data.objects[name]
            assert obj.hide_render and obj.parent == rig and obj.parent_type == 'BONE'
            desired = fit.world(rig,rig.pose.bones[obj.parent_bone]) @ mount
            assert float(np.max(np.abs(np.array(obj.matrix_world)-np.array(desired)))) < 2e-5
        assert all(tuple(b.rotation_quaternion) == tuple(source_q[b.name]) for b in rig.pose.bones
                   if b.name not in (P+'RightArm',P+'RightHand'))
        shields = {}
        for choice,record in shapes.items():
            select(scene,choice)
            board = fit.evaluated(bpy.data.objects[record['board']])
            counts = {n:len(fit.crossings(*board,*fit.evaluated(bpy.data.objects[n]))) for n in
                      ('Foot R1 | body','Helmet','R9 | posed static mantle','R6 | fitted static cloak')}
            assert not any(counts.values()), (choice,counts)
            shields[choice] = counts
        samples.append(dict(frame=frame, measured=measured, contacts=checked, shields=shields))
        print('STATIC SAMPLE PASS',frame,flush=True)
    final_positions = {n:list(fit.position(rig,rig.pose.bones[P+'Right'+b])) for n,b in
                       [('shoulder','Arm'),('elbow','ForeArm'),('wrist','Hand')]}
    result = dict(source=str(SOURCE),source_sha256=HASH,candidate=str(candidate),candidate_sha256=candidate_sha,
        baseline_guard=baseline_guard,baseline_positions=baseline_positions,baseline_contacts=baseline_contacts,
        candidate_positions=final_positions,tuck_degrees=degrees,attempts=attempts,negative_tests=negative_tests,
        protected_counts={k:len(v) for k,v in original_assets.items()},protected_asset_hashes=after_assets,
        original_actions_preserved=len(original_actions),original_constraints_IK_preserved=True,
        original_assets_preserved=True,other_mesh_matrices_preserved=True,fingers_and_left_chain_preserved=True,
        native_right_collision_proxy_mounts_preserved=True,
        collision_proxy_mounts={n:[list(row) for row in m] for n,m in collision_mounts.items()},
        source_mounts={n:[list(row) for row in m] for n,m in mounts.items()},static_samples=samples,
        r8_sword_axis=receipt['r8_sword_axis'],coverage_limitations=limitations+after_limitations,
        full_motion_checked=False,author_status='proposed static rest only',
        open_debt='Inherited back-cloak/body contacts and full garment motion remain separate pending work.')
    (args.out/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS',json.dumps(dict(candidate=str(candidate),tuck=degrees,positions=final_positions)),flush=True)


if __name__ == '__main__':
    main()
