"""One-handed equipped walk from the installed human-authored UAL1 cycle."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard, leg_pose

CLIP = 'Walk_Loop'
ACTION = 'Foot R18 | sword-shield walk | three review cycles'
START, END, PERIOD, FPS = 121, 241, 40, 30
AUTHORED = {P+n for n in MAP if n not in ('RightHand','LeftHand','RightForeArm','LeftForeArm')}


def foot_selection(obj, names):
    groups = {g.index for g in obj.vertex_groups if g.name in names}
    ids = [v.index for v in obj.data.vertices
           if sum(g.weight for g in v.groups if g.group in groups) > .5]
    assert len(ids) > 20, ('Empty sole selection', obj.name, names)
    return ids


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--source-sha', required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(a.source) == a.source_sha == SOURCE_SHA
    a.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(121)
    original, assets, limits = pose(rig), compact_assets(), prior.limits(rig)
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    body = bpy.data.objects['Foot R1 | body']
    body.hide_viewport = False
    body.hide_set(False)
    sole_ids = {s: foot_selection(body, [P+s+'Foot', P+s+'ToeBase'])
                for s in ('Left', 'Right')}
    gear = list(dict.fromkeys(SWORD + json.loads(scene['r9_shields'])['templar_heater']['objects'] +
                ['R6 shield | templar_heater | Handle', 'R6 shield | templar_heater | Strap']))
    mounts, sockets, prop_keys = {}, {}, {n: {} for n in gear}
    for name in gear:
        obj = bpy.data.objects[name]
        obj.hide_viewport = False
        obj.hide_set(False)
        bone = 'RightHand' if name in SWORD else 'LeftHand'
        mounts[name] = dict(bone=bone, matrix=[list(r) for r in
            fit.world(rig, rig.pose.bones[P+bone]).inverted() @ obj.matrix_world])
        c = obj.constraints[0]
        assert len(obj.constraints) == 1 and c.type == 'CHILD_OF'
        assert c.target == rig and c.subtarget == P+bone and c.influence == 1
        sockets[name] = dict(name=c.name, bone=c.subtarget,
            inverse=[list(r) for r in c.inverse_matrix], basis=[list(r) for r in obj.matrix_basis])
        obj.animation_data_clear()

    assert sha(DONOR) == DONOR_SHA
    old_objects, old_actions = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(DONOR))
    imported = set(bpy.data.objects) - old_objects
    donor = next(o for o in imported if o.type == 'ARMATURE')
    donor_action = next(x for x in set(bpy.data.actions)-old_actions
                        if x.name == CLIP or x.name.startswith(CLIP+'.'))
    assert list(donor_action.frame_range) == [0, PERIOD]
    prior.ac.play(donor, donor_action)
    mannequin = next(o for o in imported if o.type == 'MESH' and o.parent == donor
                     and all(n in o.vertex_groups for n in ('foot_l','foot_r','ball_l','ball_r')))
    donor_ids = {s: foot_selection(mannequin, ['foot_'+t, 'ball_'+t, 'ball_leaf_'+t])
                 for s, t in (('Left','l'), ('Right','r'))}
    adapter = rig.copy()
    adapter.data = rig.data.copy()
    adapter.animation_data_clear()
    adapter.name = 'R18 | disposable named rest adapter'
    scene.collection.objects.link(adapter)
    for n, d in MAP.items():
        adapter.data.bones[P+n].name = d
    mapped = prior.ac.retarget_action(donor, adapter, range(PERIOD+1),
                                    'R18 | raw human rest-aware transfer', move=('pelvis',))
    prior.ac.play(adapter, mapped)
    transfer, sole_heights = {}, {}
    for f in range(PERIOD+1):
        frame(f)
        transfer[f] = {n: dict(rotation=list(adapter.pose.bones[d].rotation_quaternion),
                              location=list(adapter.pose.bones[d].location)) for n,d in MAP.items()}
        points, _ = fit.evaluated(mannequin)
        sole_heights[f] = {s: min(points[i].z for i in ids) for s,ids in donor_ids.items()}
    donor_floor = min(v for row in sole_heights.values() for v in row.values())
    ratio = ((rig.data.bones[P+'LeftUpLeg'].head_local-rig.data.bones[P+'LeftFoot'].head_local).length /
             (donor.data.bones['thigh_l'].head_local-donor.data.bones['foot_l'].head_local).length)
    for obj in imported | {adapter}:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in set(bpy.data.actions)-old_actions:
        if not action.users:
            bpy.data.actions.remove(action)
    restore(rig, original)
    guard = Guard(rig)
    keys, previous, samples = {}, {}, []
    for f in range(1, END+1):
        t = 0 if f < START else (f-START) % PERIOD
        row = transfer[t]
        restore(rig, original)
        for name in MAP:
            bone = rig.pose.bones[P+name]
            if name == 'Hips' or any(name.startswith(s+x) for s in ('Left','Right')
                                      for x in ('UpLeg','Leg','Foot','ToeBase')):
                bone.rotation_quaternion = row[name]['rotation']
                if name == 'Hips':
                    bone.location = row[name]['location']
            elif name in ('Spine','Spine1','Spine2','Neck','Head'):
                bone.rotation_quaternion = prior.ac.layered_rotation(
                    Quaternion(original[bone.name]['rotation']), Quaternion(transfer[0][name]['rotation']),
                    Quaternion(row[name]['rotation']), .6 if name.startswith('Spine') else .3)
            elif name in ('RightShoulder','LeftShoulder','RightArm','LeftArm'):
                bone.rotation_quaternion = prior.ac.layered_rotation(
                    Quaternion(original[bone.name]['rotation']), Quaternion(transfer[0][name]['rotation']),
                    Quaternion(row[name]['rotation']), .08)
        fit.update()
        points, _ = fit.evaluated(body)
        targets = {}
        for side in ('Left', 'Right'):
            foot = rig.pose.bones[P+side+'Foot']
            height = max(0, sole_heights[t][side]-donor_floor)*ratio + .006
            ankle = fit.position(rig, foot).copy()
            ankle.z += height-min(points[i].z for i in sole_ids[side])
            targets[side] = (ankle, fit.position(rig, rig.pose.bones[P+side+'Leg']),
                             fit.world(rig, foot).to_quaternion())
        # Accommodate boot proportions by lowering the pelvis, never stretching a leg.
        drop = 0
        for side,(target, _, _) in targets.items():
            up, lo = [rig.pose.bones[P+side+x] for x in ('UpLeg','Leg')]
            head = fit.position(rig, up)
            reach = .995*((up.tail-up.head).length+(lo.tail-lo.head).length)
            horizontal = (head.x-target.x)**2+(head.y-target.y)**2
            assert horizontal < reach**2, 'Unreachable source step'
            drop = max(drop, head.z-target.z-math.sqrt(reach**2-horizontal))
        assert drop < .6, ('Excessive support correction',f,drop)
        rig.pose.bones[P+'Hips'].location += pelvis_local_shift(rig,(0,0,-drop))
        fit.update()
        for side,(target, guide, q) in targets.items():
            leg_pose(rig, side, target, guide, q)
        metrics = guard.check()
        for name, socket in sockets.items():
            obj = bpy.data.objects[name]
            obj.matrix_basis = Matrix(socket['basis'])
            obj.rotation_mode = 'QUATERNION'
            for path,value in (('location',obj.location),('rotation_quaternion',obj.rotation_quaternion),('scale',obj.scale)):
                put(prop_keys[name],path,value,f)
        for bone in rig.pose.bones:
            q = bone.rotation_quaternion.copy()
            if bone.name in AUTHORED and bone.name in previous:
                q.make_compatible(previous[bone.name])
            previous[bone.name] = q.copy()
            for path,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+path,value,f)
        samples.append(dict(frame=f,donor_frame=t,anatomy=metrics,pelvis_drop=drop,
                            sole_targets={s:list(v[0]) for s,v in targets.items()}))
        if f % 60 == 0:
            print('R18 WALK KEYED',f,flush=True)
    prior.ac.write_keys(ACTION,rig,keys)
    for name,bank in prop_keys.items():
        prior.ac.write_keys('Foot R18 | unchanged hand socket | '+name,bpy.data.objects[name],bank)
    scene.frame_start,scene.frame_end,scene.render.fps = START,END,FPS
    scene.frame_set(START)
    assert prior.limits(rig) == limits
    actual = compact_assets()
    assert all(actual[k].get(n)==value for k,bank in assets.items() for n,value in bank.items())
    target = a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(candidate=str(target),candidate_sha256=sha(target),source=str(a.source),
        source_sha256=a.source_sha,action=ACTION,start=START,end=END,fps=FPS,period=PERIOD,
        duration=(END-START)/FPS,source_pose=original,source_asset_hashes=assets,
        protected_counts={k:len(v) for k,v in assets.items()},native_limits=limits,
        mounts=mounts,socket_constraints=sockets,samples=samples,
        sole_ids=sole_ids,donor_sole_heights=sole_heights,donor_floor=donor_floor,leg_ratio=ratio,
        donor=dict(path=str(DONOR),sha256=DONOR_SHA,action=CLIP,range=[0,40],fps=30,
            limitation='Unarmed donor: sword/shield/fingers retain original grasp with restrained upper-arm layering.'),
        limitations=['In-place cycle; runtime translation/game cadence not verified.',
            'Native right-arm guard only, not universal or clinical limb limits.',
            'Cloth loop/contact quality and author review are separate pending gates.'],author_status='PROPOSED'))
    print('R18 BODY SAVED',sha(target),flush=True)


if __name__ == '__main__':
    main()
