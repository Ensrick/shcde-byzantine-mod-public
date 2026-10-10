"""Fresh native bake with an initial edge drape, not per-frame projection."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sword_inspection_idle_r12'))
from common import GARMENTS, P, fit, sha
from bake_cloth import copy_settings
from build_idle import smooth


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--edge-offset', type=float, default=.42)
    p.add_argument('--wind-strength', type=float, default=3)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True, exist_ok=False)
    r = json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source) == r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(1)
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    contacts = bpy.data.collections.new('R14 | equipped native contacts')
    scene.collection.children.link(contacts)
    effects = bpy.data.collections.new('R14 | smooth headwind')
    scene.collection.children.link(effects)
    bpy.ops.object.effector_add(type='WIND', location=(0,-6,2))
    wind = bpy.context.object
    wind.name = 'R14 | gentle headwind without noise'
    for c in list(wind.users_collection):
        c.objects.unlink(wind)
    effects.objects.link(wind)
    wind.rotation_euler = Vector((0,1,.02)).normalized().to_track_quat('Z','Y').to_euler()
    wind.field.strength, wind.field.noise, wind.field.flow = a.wind_strength, 0, 1
    wind.hide_render = True
    colliders = [o for o in scene.objects if o.type == 'MESH' and
        (o.name.startswith('Foot R1 | closed skin ') or (not o.hide_render and o.name not in GARMENTS))]
    for obj in colliders:
        contacts.objects.link(obj)
        obj.hide_viewport = False
        obj.hide_set(False)
        mod = next((m for m in obj.modifiers if m.type == 'COLLISION'), None)
        if mod is None:
            mod = obj.modifiers.new('R14 | actual equipped surface', 'COLLISION')
        mod.show_viewport = mod.show_render = True
        obj.collision.thickness_outer = .014
        obj.collision.thickness_inner = .006
        obj.collision.cloth_friction = .3
        obj.collision.use_culling = False
    arrays, records, lives = {}, [], []
    scene.frame_end = r['end']
    for role, name in zip(('mantle','cloak'), GARMENTS):
        old = bpy.data.objects[name]
        obj = old.copy()
        obj.data = old.data.copy()
        obj.name = 'R12 | native '+role
        scene.collection.objects.link(obj)
        obj.hide_render = obj.hide_viewport = False
        obj.hide_set(False)
        old.hide_render = True
        obj.animation_data_clear()
        inverse = obj.matrix_world.inverted()
        shifts = []
        if role == 'cloak':
            # Locate the free right-side panel from world position, preserving the
            # sewn upper seam. Adjust its initial/rest shape once before simulation.
            for vertex in obj.data.vertices:
                point = obj.matrix_world @ vertex.co
                weight = smooth((-point.x-.60)/.55) * (1-smooth((point.z-2.9)/.50))
                shift = a.edge_offset * weight
                vertex.co = inverse @ (point+Vector((0,shift,0)))
                shifts.append(shift)
        attachment = obj.constraints.new('CHILD_OF')
        attachment.name = 'R14 | sewn torso frame'
        attachment.target, attachment.subtarget = rig, P+'Spine2'
        attachment.inverse_matrix = fit.world(rig, rig.pose.bones[P+'Spine2']).inverted()
        cloth = obj.modifiers.new('R14 | fresh native '+role, 'CLOTH')
        while list(obj.modifiers).index(cloth) > 0:
            with bpy.context.temp_override(object=obj, active_object=obj):
                bpy.ops.object.modifier_move_up(modifier=cloth.name)
        original = next(m for m in bpy.data.objects['Foot R1 | '+role].modifiers if m.type == 'CLOTH')
        copied = copy_settings(original.settings, cloth.settings)
        copied_collision = copy_settings(original.collision_settings, cloth.collision_settings)
        old_group = obj.vertex_groups[cloth.settings.vertex_group_mass].index
        group = obj.vertex_groups.new(name='R14 | graded sewn rest support')
        seam = max((obj.matrix_world @ v.co).z for v in obj.data.vertices
            if any(g.group == old_group and g.weight > .9 for g in v.groups))
        weights = []
        for vertex in obj.data.vertices:
            point = obj.matrix_world @ vertex.co
            old_weight = next((g.weight for g in vertex.groups if g.group == old_group), 0)
            level = max(0, min(1, (point.z-.9)/2.8))
            weight = (.45+.22*level) if role == 'mantle' else (.35+.30*level)
            if old_weight > .9 and point.z >= seam-.20:
                weight = 1
            else:
                weight = max(weight, min(.7, old_weight))
            group.add([vertex.index], weight, 'REPLACE')
            weights.append(weight)
        cloth.settings.vertex_group_mass = group.name
        cloth.settings.quality, cloth.settings.pin_stiffness = 10, 3
        cloth.settings.goal_friction, cloth.settings.air_damping = 40, 20
        cloth.settings.effector_weights.collection = effects
        cloth.settings.effector_weights.wind = 1
        cloth.settings.effector_weights.turbulence = 0
        c = cloth.collision_settings
        c.collection, c.use_collision, c.use_self_collision = contacts, True, True
        c.collision_quality, c.distance_min, c.self_distance_min = 8, .012, .01
        cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, r['end']
        cloth.point_cache.use_disk_cache = True
        cloth.point_cache.name = 'r14_'+role
        after = [m for m in obj.modifiers if m != cloth]
        for m in after:
            m.show_viewport = False
        scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'inspection_native.blend'), compress=True)
        print('NATIVE BAKE START', role, len(obj.data.vertices), r['end'], flush=True)
        with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):
            bpy.ops.ptcache.free_bake()
            bpy.ops.ptcache.bake(bake=True)
        assert cloth.point_cache.is_baked
        states = []
        for frame in range(1, r['end']+1):
            scene.frame_set(frame)
            ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = ev.to_mesh()
            coords = np.array([list(v.co) for v in mesh.vertices], dtype=np.float32)
            ev.to_mesh_clear()
            assert coords.shape == (len(obj.data.vertices),3) and np.isfinite(coords).all() and np.abs(coords).max() < 12
            states.append(coords)
        states = np.array(states)
        arrays[role] = states
        display = obj.copy()
        display.data = obj.data.copy()
        display.name = 'R12 | frozen native '+role
        scene.collection.objects.link(display)
        for m in list(display.modifiers):
            if m.type == 'CLOTH':
                display.modifiers.remove(m)
            else:
                m.show_viewport = m.show_render = True
        for index, coords in enumerate([np.array([list(v.co) for v in display.data.vertices]), *states]):
            key = display.shape_key_add(name='Basis' if index == 0 else f'Native {index:04d}')
            display.data.shape_keys.use_relative = False
            key.data.foreach_set('co', coords.ravel())
            key.interpolation = 'KEY_LINEAR'
        display.data.shape_keys.driver_add('eval_time').driver.expression = f'min(max(frame,1),{r["end"]})*10'
        cloth.show_viewport = cloth.show_render = False
        obj.hide_render = True
        obj.hide_set(True)
        for m in after:
            m.show_viewport = m.show_render = True
        if role == 'mantle':
            contacts.objects.link(display)
            display.modifiers.new('R14 | mantle layer contact', 'COLLISION')
            display.collision.thickness_outer, display.collision.thickness_inner = .012, .006
            display.collision.cloth_friction, display.collision.use_culling = .3, False
        records.append(dict(role=role, object=obj.name, display=display.name,
            vertices=len(obj.data.vertices), raw_frames=len(states), native_settings=copied,
            collision_settings=copied_collision, seam_z=seam, hard_pins=sum(w>.99 for w in weights),
            rest_edge_offset_max=max(shifts,default=0), rest_edge_vertices=sum(x>1e-6 for x in shifts),
            maximum_step=float(np.linalg.norm(np.diff(states,axis=0),axis=2).max()),
            end_start_max_delta=float(np.linalg.norm(states[-1]-states[r['start']-1],axis=1).max())))
        lives.append(obj)
        print('NATIVE BAKE DONE', role, records[-1]['maximum_step'], flush=True)
    np.savez_compressed(a.out/'native_cloth.npz', **arrays)
    for obj in scene.objects:
        for m in obj.modifiers:
            if m.type in ('CLOTH','COLLISION'):
                m.show_viewport = m.show_render = False
    for obj in lives:
        obj.hide_render = True
        obj.hide_set(True)
    scene.frame_start, scene.frame_end = r['start'], r['end']
    scene.frame_set(r['start'])
    target = a.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    report = dict(candidate=str(target), candidate_sha256=sha(target), precloth_sha256=sha(a.source),
        body_build=str(a.source.with_name('build.json')), action=r['action'], start=r['start'], end=r['end'], fps=r['fps'],
        garments=records, colliders=[o.name for o in colliders],
        wind=dict(direction=[0,1,.02], strength=a.wind_strength, noise=0),
        contact_override=dict(outer=.014, inner=.006, culling=False, friction=.3),
        raw_samples_sha256=sha(a.out/'native_cloth.npz'), final_live_physics=0,
        postfilter=False, postprojection=False, deterministic=True, author_status='PROPOSED')
    (a.out/'bake.json').write_text(json.dumps(report,indent=2)+'\n')
    print('FROZEN COMPLETE', target, flush=True)


if __name__ == '__main__':
    main()
