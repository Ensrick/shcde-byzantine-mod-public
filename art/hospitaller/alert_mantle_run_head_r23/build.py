"""Separate R23 candidates: head-only pitch and mantle-only native collisions."""
import argparse
import copy
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import compact_assets, dump, fit, frame, P, prior, sha
from build_idle import put
from bake_cloth import copy_settings
from collision_input import closed_body, closed_shield, fit_seed


def protect(before):
    after = compact_assets()
    changes = [(category, name) for category, items in before.items()
               for name, value in items.items() if after[category].get(name) != value]
    assert not changes, changes
    return dict(original_asset_drift=changes, originals=len(before['meshes']))


def save(out, report, before):
    report['preservation'] = protect(before)
    frame(report['start'])
    bpy.context.preferences.filepaths.save_version = 0
    target = out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    report.update(candidate=str(target), candidate_sha256=sha(target), author_status='PROPOSED', final_live_physics=0)
    dump(out/'bake.json', report)
    print('R23 FROZEN COMPLETE', report['candidate_sha256'], flush=True)


def head_candidate(a, report, before):
    rig = bpy.data.objects['Templar']
    old = rig.animation_data.action
    keys, previous, rows = {}, None, []
    for f in np.arange(1, report['end']+.01, .5):
        frame(float(f))
        head = rig.pose.bones[P+'Head']
        original = fit.world(rig, head)
        axis = (fit.world(rig, rig.pose.bones[P+'RightShoulder']).translation -
                fit.world(rig, rig.pose.bones[P+'LeftShoulder']).translation).normalized()
        fit.set_rotation(rig, head, Quaternion(axis, math.radians(a.raise_head)) @ original.to_quaternion())
        q = head.rotation_quaternion.copy()
        if previous is not None:
            q.make_compatible(previous)
        previous = q.copy()
        put(keys, f'pose.bones["{head.name}"].rotation_quaternion', q, float(f))
        after = fit.world(rig, head)
        old_tilt = math.degrees(original.to_3x3().col[1].normalized().angle(Vector((0,0,1))))
        new_tilt = math.degrees(after.to_3x3().col[1].normalized().angle(Vector((0,0,1))))
        assert new_tilt < old_tilt, (f, old_tilt, new_tilt)
        assert (after.translation-original.translation).length < 2e-6
        rows.append(dict(frame=float(f), before_tilt=old_tilt, after_tilt=new_tilt))
    rig.animation_data.action = None
    temporary = prior.ac.write_keys('R23 | temporary head channels', rig, keys)
    source_bag = prior.ac.channelbag(temporary, rig.animation_data.action_slot)
    new = old.copy()
    new.name = 'Foot R23 | sprint head raised only'
    rig.animation_data.action = new
    bag = prior.ac.channelbag(new, rig.animation_data.action_slot)
    path = f'pose.bones["{P}Head"].rotation_quaternion'
    for curve in list(bag.fcurves):
        if curve.data_path == path:
            bag.fcurves.remove(curve)
    for curve in source_bag.fcurves:
        dst = bag.fcurves.new(curve.data_path, index=curve.array_index)
        dst.keyframe_points.add(len(curve.keyframe_points))
        for src, key in zip(curve.keyframe_points, dst.keyframe_points):
            key.co = src.co
            key.interpolation = 'LINEAR'
        dst.update()
    new.use_fake_user = True
    bpy.data.actions.remove(temporary)
    report.update(action=new.name, scope='Head rotation only; all other curves and frozen cloth unchanged',
                  head_raise_degrees=a.raise_head, head_samples=rows, rebaked=False)
    save(a.out, report, before)


def warmup_action(report, offset, out):
    """Repeat the exact source cycle for settling; restore it before freezing."""
    if not offset:
        return None, None
    period = report['end']-1
    assert offset > 0 and offset % period == 0
    rig = bpy.data.objects['Templar']
    original = rig.animation_data.action
    gear = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]
    wind = next(iter(next(m for m in bpy.data.objects['R21 | native mantle'].modifiers
                          if m.type == 'CLOTH').settings.effector_weights.collection.objects))
    phases = np.arange(1, report['end']+.01, .5)

    def sample():
        return (np.array([np.array(fit.world(rig, b)) for b in rig.pose.bones]),
                np.array([np.array(o.matrix_world) for o in gear]),
                np.concatenate((np.array(wind.matrix_world).ravel(),
                                [wind.field.strength, wind.field.noise])))

    baseline = []
    for phase in phases:
        frame(float(phase))
        baseline.append(sample())
    temporary = original.copy()
    temporary.name = 'R23 | verified source cycle for cloth warm-up'
    rig.animation_data.action = temporary
    for curve in prior.ac.channelbag(temporary, rig.animation_data.action_slot).fcurves:
        if len(curve.keyframe_points) > 1:
            lo, hi = curve.range()
            assert abs(lo-1) < 1e-6 and abs(hi-report['end']) < 1e-6, (curve.data_path, lo, hi)
            cycle = curve.modifiers.new('CYCLES')
            cycle.mode_before = cycle.mode_after = 'REPEAT'
    maxima = [0., 0., 0.]
    for phase, old in zip(phases, baseline):
        frame(float(phase+offset))
        current = sample()
        for i, (a, b) in enumerate(zip(old, current)):
            maxima[i] = max(maxima[i], float(np.abs(a-b).max()))
    check = dict(pre_roll_frames=offset, source_period_frames=period,
        original_action=original.name, half_frame_phase_checks=len(phases),
        maximum_body_bone_drift=maxima[0], maximum_gear_matrix_drift=maxima[1],
        maximum_wind_state_drift=maxima[2], pass_exact_source_repeat=max(maxima) < 2e-6)
    dump(out/'warmup_check.json', check)
    assert check['pass_exact_source_repeat'], check
    report['native_warmup'] = check
    frame(1)
    return original, temporary


def mantle_candidate(a, report, before):
    scene = bpy.context.scene
    source_action, warmup = warmup_action(report, a.warmup, a.out)
    cache_end = report['end'] + a.warmup
    frame(1)
    seed = bpy.data.objects['R21 | native mantle']
    old = bpy.data.objects['R21 | frozen native mantle']
    original = next(m for m in seed.modifiers if m.type == 'CLOTH')
    obj = seed.copy()
    obj.data = seed.data.copy()
    obj.name = 'R23 | native mantle'
    scene.collection.objects.link(obj)
    obj.hide_render = obj.hide_viewport = False
    obj.hide_set(False)
    for m in list(obj.modifiers):
        if m.type in ('CLOTH','COLLISION'):
            obj.modifiers.remove(m)
    cloth = obj.modifiers.new('R23 | native mantle collision correction','CLOTH')
    cloth.show_viewport = cloth.show_render = False
    while list(obj.modifiers).index(cloth) > 0:
        with bpy.context.temp_override(object=obj,active_object=obj):
            bpy.ops.object.modifier_move_up(modifier=cloth.name)
    copy_settings(original.settings,cloth.settings)
    copy_settings(original.collision_settings,cloth.collision_settings)
    copy_settings(original.settings.effector_weights,cloth.settings.effector_weights)
    cloth.settings.effector_weights.collection = original.settings.effector_weights.collection
    exclusion_report=None
    if a.only_hard_exclusion:
        pins=obj.vertex_groups[cloth.settings.vertex_group_mass].index
        old_group=obj.vertex_groups[cloth.collision_settings.vertex_group_object_collisions].index
        hard={v.index for v in obj.data.vertices if any(g.group==pins and g.weight>.99 for g in v.groups)}
        previous={v.index for v in obj.data.vertices if any(g.group==old_group and g.weight>0 for g in v.groups)}
        expected_hard=next(g['hard_pins'] for g in report['garments'] if g['role']=='mantle')
        assert len(hard)==expected_hard==150 and len(previous)==456
        group=obj.vertex_groups.new(name='R23 | exclude fully sewn collar only')
        group.add(sorted(hard),1.,'REPLACE')
        cloth.collision_settings.vertex_group_object_collisions=group.name
        obj.data.calc_loop_triangles()
        triangles=[set(t.vertices) for t in obj.data.loop_triangles]
        exclusion_report=dict(before_group=original.collision_settings.vertex_group_object_collisions,
            after_group=group.name,before_vertices=len(previous),after_vertices=len(hard),
            before_excluded_triangles=sum(t<=previous for t in triangles),
            after_excluded_triangles=sum(t<=hard for t in triangles),
            exactly_original_hard_pins=True,fastening_weights_unchanged=True)
    assert cloth.settings.effector_weights.collection is not None
    assert len(cloth.settings.effector_weights.collection.objects)==1
    wind=next(iter(cloth.settings.effector_weights.collection.objects))
    assert wind.field.type=='WIND' and abs(wind.field.strength-6)<1e-6 and wind.field.noise==0
    # Original collection also contains the frozen mantle, added for the later
    # cloak bake. It must not collide with its own replacement during this bake.
    contacts = bpy.data.collections.new('R23 | mantle equipped contacts')
    scene.collection.children.link(contacts)
    colliders = [o for o in original.collision_settings.collection.objects if o != old]
    proxies, proxy_report = [], []
    if a.closed_body:
        proxies, proxy_report = closed_body(fit, frame, prior, cache_end, contacts, dominant=a.dominant_body)
        colliders = [o for o in colliders if o.name != 'Foot R1 | body']
        frame(1)
    if a.closed_shield:
        shield_input,shield_report=closed_shield(fit,frame,prior,cache_end,contacts)
        proxies.append(shield_input)
        proxy_report.append(shield_report)
        colliders=[o for o in colliders if o.name!='R9 board | templar_heater']
    for o in proxies:
        if o.name.endswith(('mixamorig:RightArm','mixamorig:RightShoulder')):
            o.collision.thickness_outer=a.shoulder_margin
        elif o.name=='R23 | source-tracked closed heater':
            o.collision.thickness_outer=a.shield_margin
    for info in proxy_report:
        info['outer_margin']=bpy.data.objects[info['object']].collision.thickness_outer
    settings = []
    restore_collisions = []
    for o in colliders:
        contacts.objects.link(o)
        o.hide_viewport = False
        o.hide_set(False)
        mod = next(m for m in o.modifiers if m.type=='COLLISION')
        mod.show_viewport = mod.show_render = True
        outer = o.collision.thickness_outer
        friction = o.collision.cloth_friction
        culling, normal = o.collision.use_culling, o.collision.use_normal
        if o.name == 'Foot R1 | body':
            o.collision.thickness_outer = a.body_margin
        elif o.name == 'R9 board | templar_heater':
            o.collision.thickness_outer = a.shield_margin
        if a.mantle_stage_colliders and o.name == 'Foot R1 | short sheath':
            o.collision.thickness_outer = .035
            o.collision.cloth_friction = .2
        if a.solid_normals and o.name in ('Foot R1 | body','R9 board | templar_heater'):
            points,faces=fit.evaluated(o)
            if o.name.startswith('R9 board'):
                volume=sum(points[x].dot(points[y].cross(points[z])) for x,y,z in faces)/6
                assert volume>0,('Shield does not have outward closed winding',volume)
            o.collision.use_culling=o.collision.use_normal=True
        settings.append(dict(object=o.name,before_outer=outer,after_outer=o.collision.thickness_outer,
            before_friction=friction,after_friction=o.collision.cloth_friction,
            before_culling=culling,after_culling=o.collision.use_culling,
            before_normal=normal,after_normal=o.collision.use_normal))
        restore_collisions.append((o,outer,friction,culling,normal))
    seed_fit = None
    if a.fit_seed:
        obstacles = proxies[:] if a.closed_shield else proxies + [bpy.data.objects['R9 board | templar_heater']]
        if a.fit_no_neck:
            obstacles=[o for o in obstacles if not o.name.endswith('mixamorig:Neck')]
        seed_fit = fit_seed(obj, obstacles, fit, out=a.out/'seed_failed.json',protect_collar=a.protect_collar)
    cloth.collision_settings.collection = contacts
    cloth.settings.quality = a.quality
    cloth.collision_settings.collision_quality = a.collision_quality
    cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, cache_end
    cloth.point_cache.use_disk_cache = False
    cloth.point_cache.name = 'r23_mantle'
    for m in obj.modifiers:
        m.show_viewport = m == cloth
        m.show_render = m == cloth
    old.hide_render = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'inspection_native.blend'),compress=True)
    def progress(s,*args):
        if s.frame_current % 30 == 0:
            print('R23 NATIVE MANTLE',s.frame_current,flush=True)
    bpy.app.handlers.frame_change_post.append(progress)
    with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
        bpy.ops.ptcache.bake(bake=True)
    bpy.app.handlers.frame_change_post.remove(progress)
    assert cloth.point_cache.is_baked
    states=[]
    for f in range(1,report['end']+1):
        frame(f+a.warmup)
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ev.to_mesh()
        coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',coords)
        coords=coords.reshape(-1,3)
        ev.to_mesh_clear()
        assert len(coords)==len(obj.data.vertices) and np.isfinite(coords).all() and abs(coords).max()<12
        states.append(coords)
    states=np.array(states)
    np.savez_compressed(a.out/'native_cloth.npz',mantle=states)
    if warmup:
        bpy.data.objects['Templar'].animation_data.action = source_action
        bpy.data.actions.remove(warmup)
        frame(1)
    display=obj.copy()
    display.data=obj.data.copy()
    display.name='R23 | frozen native mantle'
    scene.collection.objects.link(display)
    for mod in list(display.modifiers):
        if mod.type in ('CLOTH','COLLISION'):
            display.modifiers.remove(mod)
        else:
            mod.show_viewport=mod.show_render=True
    for index,coords in enumerate([np.array([list(v.co) for v in display.data.vertices]),*states]):
        key=display.shape_key_add(name='Basis' if index==0 else f'Native {index:04d}')
        display.data.shape_keys.use_relative=False
        key.data.foreach_set('co',coords.ravel())
        key.interpolation='KEY_LINEAR'
    keys=display.data.shape_keys
    for i in range(1,report['end']+1):
        keys.eval_time=keys.key_blocks[f'Native {i:04d}'].frame
        keys.keyframe_insert(data_path='eval_time',frame=i)
    action=keys.animation_data.action
    action.name='Foot R23 | exact absolute mantle clock'
    action.use_fake_user=True
    for curve in prior.ac.channelbag(action,keys.animation_data.action_slot).fcurves:
        for key in curve.keyframe_points:
            key.interpolation='LINEAR'
    for o in scene.objects:
        for m in o.modifiers:
            if m.type in ('CLOTH','COLLISION'):
                m.show_viewport=m.show_render=False
    obj.hide_render=True
    obj.hide_set(True)
    for o,outer,friction,culling,normal in restore_collisions:
        o.collision.thickness_outer=outer
        o.collision.cloth_friction=friction
        o.collision.use_culling=culling
        o.collision.use_normal=normal
    report['garments'] = copy.deepcopy(report['garments'])
    garment=next(g for g in report['garments'] if g['role']=='mantle')
    garment.update(object=obj.name,display=display.name,raw_frames=len(states))
    report.update(scope='Mantle-only fresh native bake; body, gear, cloak, original fastening and headwind unchanged',
        rebaked=True,postfilter=False,postprojection=False,raw_samples_sha256=sha(a.out/'native_cloth.npz'),
        captured_native_cache_frames=[1+a.warmup,cache_end],
        mantle_correction=dict(quality=a.quality,collision_quality=a.collision_quality,colliders=settings,
                               original_fastening_preserved=True,initial_seed_unchanged=not a.fit_seed,
                               initial_seed_fit=seed_fit,closed_collision_inputs=proxy_report,
                               collision_exclusion=exclusion_report,
                               mantle_stage_colliders=a.mantle_stage_colliders,solid_normal_recovery=a.solid_normals,
                               isolated_effector_collection=cloth.settings.effector_weights.collection.name,
                               effector_objects=[o.name for o in cloth.settings.effector_weights.collection.objects]))
    save(a.out,report,before)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mode',choices=['alert','run'],required=True)
    p.add_argument('--raise-head',type=float,default=8)
    p.add_argument('--quality',type=int,default=16)
    p.add_argument('--collision-quality',type=int,default=24)
    p.add_argument('--body-margin',type=float,default=.035)
    p.add_argument('--shield-margin',type=float,default=.035)
    p.add_argument('--mantle-stage-colliders',action='store_true')
    p.add_argument('--solid-normals',action='store_true')
    p.add_argument('--closed-body',action='store_true')
    p.add_argument('--fit-seed',action='store_true')
    p.add_argument('--dominant-body',action='store_true')
    p.add_argument('--closed-shield',action='store_true')
    p.add_argument('--fit-no-neck',action='store_true')
    p.add_argument('--shoulder-margin',type=float,default=.035)
    p.add_argument('--protect-collar',action='store_true')
    p.add_argument('--only-hard-exclusion',action='store_true')
    p.add_argument('--warmup',type=int,default=0)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    report=json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source)==report['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    for action in bpy.data.actions:
        action.use_fake_user=True
    for material in bpy.data.materials:
        material.use_fake_user=True
    before=compact_assets()
    report.update(baseline=str(a.source),baseline_sha256=sha(a.source))
    if a.mode=='run':
        head_candidate(a,report,before)
    else:
        mantle_candidate(a,report,before)


if __name__=='__main__':
    import json
    main()
