"""Short native static garment settle; freeze only the final pose, no live physics."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('native_fit', HERE.parent / 'mounted_posture_r14/fit.py')
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frames', type=int, default=90)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    receipt = json.loads((args.source.parent / 'fit.json').read_text())
    assert sha(args.source) == receipt['candidate_sha256']
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(1)
    for obj in scene.objects:
        for modifier in obj.modifiers:
            if modifier.type in ('CLOTH', 'COLLISION'):
                modifier.show_viewport = modifier.show_render = False
    contacts = bpy.data.collections.new('R6 | isolated static contacts')
    scene.collection.children.link(contacts)
    effectors = bpy.data.collections.new('R6 | empty rest effectors')
    scene.collection.children.link(effectors)
    colliders = []
    for old in [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]:
        new = bpy.data.objects.new('R6 contact | ' + old.name,
            bpy.data.meshes.new_from_object(old.evaluated_get(bpy.context.evaluated_depsgraph_get())))
        contacts.objects.link(new)
        new.matrix_world = old.matrix_world.copy()
        new.hide_render = True
        new.modifiers.new('R6 static surface', 'COLLISION')
        new.collision.thickness_outer = .014
        new.collision.cloth_friction = .8
        colliders.append(new)
    records = []
    for role in ('mantle', 'cloak'):
        old = bpy.data.objects['Foot R1 | ' + role]
        new = old.copy()
        new.data = old.data.copy()
        new.name = 'R6 | static settle live ' + role
        scene.collection.objects.link(new)
        matrix = old.matrix_world.copy()
        new.parent = None
        new.animation_data_clear()
        new.matrix_world = matrix
        new.hide_render = new.hide_viewport = False
        new.hide_set(False)
        cloth = next(m for m in new.modifiers if m.type == 'CLOTH')
        after = [m for m in new.modifiers if m.type in ('SMOOTH', 'SUBSURF', 'SOLIDIFY')]
        for modifier in after:
            modifier.show_viewport = False
        group = new.vertex_groups[cloth.settings.vertex_group_mass].index
        selected = [v for v in new.data.vertices if any(g.group == group and g.weight > .75 for g in v.groups)]
        assert len(selected) >= 3, 'Empty neckline selection'
        points = [matrix @ v.co for v in selected]
        center = sum(points, Vector()) / len(points)
        array = np.array([tuple(p) for p in points])
        _, _, axes = np.linalg.svd(array - array.mean(0), full_matrices=False)
        source_axis = Vector(axes[0])
        if source_axis.x < 0:
            source_axis.negate()
        source_axis.z = 0
        source_axis.normalize()
        left, right = [fit.position(rig, rig.pose.bones['mixamorig:' + s + 'Arm']) for s in ('Left', 'Right')]
        target_axis = left-right
        target_axis.z = 0
        target_axis.normalize()
        target = fit.position(rig, rig.pose.bones['mixamorig:Neck']) + Vector((0, .12 if role == 'cloak' else .015, -.09 if role == 'cloak' else -.045))
        delta = Matrix.Translation(target) @ source_axis.rotation_difference(target_axis).to_matrix().to_4x4() @ Matrix.Translation(-center)
        new.matrix_world = delta @ matrix
        fit.update()
        cloth.show_viewport = cloth.show_render = True
        cloth.settings.quality = max(12, cloth.settings.quality)
        cloth.settings.effector_weights.collection = effectors
        cloth.collision_settings.collection = contacts
        cloth.collision_settings.use_collision = True
        cloth.collision_settings.collision_quality = max(8, cloth.collision_settings.collision_quality)
        cloth.collision_settings.distance_min = .012
        cloth.point_cache.frame_start = 1
        cloth.point_cache.frame_end = args.frames
        cloth.point_cache.use_disk_cache = False
        states = []
        scene.frame_set(1)
        for frame in range(1, args.frames+1):
            scene.frame_set(frame)
            evaluated = new.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            coords = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float32)
            evaluated.to_mesh_clear()
            assert len(coords) == len(new.data.vertices) and np.isfinite(coords).all()
            if frame >= args.frames-5:
                states.append(coords)
            if frame % 15 == 0:
                print('STATIC CLOTH', role, frame, flush=True)
        frozen = new.copy()
        frozen.data = new.data.copy()
        frozen.name = 'R6 | settled ' + role
        frozen.data.vertices.foreach_set('co', coords.ravel())
        frozen.data.update()
        scene.collection.objects.link(frozen)
        frozen.animation_data_clear()
        for modifier in list(frozen.modifiers):
            if modifier.type in ('CLOTH', 'COLLISION'):
                frozen.modifiers.remove(modifier)
            else:
                modifier.show_viewport = modifier.show_render = True
        bpy.data.objects.remove(new, do_unlink=True)
        fit.update()
        step = max(float(np.linalg.norm(b-a, axis=1).max()) for a,b in zip(states, states[1:]))
        records.append(dict(role=role, vertices=len(coords), pin_vertices=len(selected), frames=args.frames,
                            initial_pin_center=list(center), fitted_pin_center=list(target), final_max_local_step=step,
                            final_mesh=frozen.name, native_solver=True, live_physics=False, wind=False))
        if role == 'mantle':
            contact = bpy.data.objects.new('R6 contact | settled mantle',
                bpy.data.meshes.new_from_object(frozen.evaluated_get(bpy.context.evaluated_depsgraph_get())))
            contacts.objects.link(contact)
            contact.matrix_world = frozen.matrix_world.copy()
            contact.hide_render = True
            contact.modifiers.new('R6 mantle contact', 'COLLISION')
            contact.collision.thickness_outer = .01
            colliders.append(contact)
    for obj in colliders:
        bpy.data.objects.remove(obj, do_unlink=True)
    scene.frame_set(270)
    bpy.context.preferences.filepaths.save_version = 0
    output = args.out / 'rest_frozen_r6.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    receipt.update(candidate_sha256=sha(output), prepared_sha256=sha(args.source), static_cloth=records,
                   cloth_status='new static native settle, final coordinate mesh frozen; not an animated idle bake')
    (args.out / 'fit.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(records), flush=True)


if __name__ == '__main__':
    main()
