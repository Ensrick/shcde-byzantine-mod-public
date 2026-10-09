"""Fit a separate static mantle around the approved rest's actual posed skin."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import SOURCE, HASH, ROOT, fit, audit


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def contacts(obj):
    points, faces = fit.evaluated(obj)
    body = bpy.data.objects['Foot R1 | body']
    records = {}
    for side in ('Right', 'Left'):
        p, f, region = audit.selection(body, [side+'Arm', side+'ForeArm'], .35)
        records[side] = dict(region=region, crossings=len(fit.crossings(points, faces, p, f)))
    for name in ('Foot R1 | body', 'Helmet', 'R6 shield | templar_heater | Shield_Main'):
        records[name] = len(fit.crossings(points, faces, *fit.evaluated(bpy.data.objects[name])))
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--clearance', type=float, default=.055)
    parser.add_argument('--surface-fit', action='store_true')
    parser.add_argument('--body-fit', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    assert sha(SOURCE) == HASH
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    old = bpy.data.objects['R6 | fitted static mantle']
    baseline = contacts(old)
    new = old.copy()
    new.data = old.data.copy()
    new.name = 'R9 | posed static mantle'
    scene.collection.objects.link(new)
    new.animation_data_clear()
    new.hide_render = False
    new.hide_viewport = False
    new.hide_set(False)
    old.hide_render = True
    original = [new.matrix_world @ v.co for v in new.data.vertices]
    if args.surface_fit:
        thickness = next(m for m in new.modifiers if m.type == 'SOLIDIFY')
        thickness.show_viewport = False
        thickness.show_render = False
        fit.update()
        surface = bpy.data.meshes.new_from_object(new.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        new.data = surface
        for modifier in list(new.modifiers):
            if modifier != thickness:
                new.modifiers.remove(modifier)
        thickness.show_viewport = True
        thickness.show_render = True
        original = [new.matrix_world @ v.co for v in new.data.vertices]
    points, faces = fit.evaluated(bpy.data.objects['Foot R1 | body'])
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
    inv = new.matrix_world.inverted()
    # Outermost skin along each horizontal drape ray, not a nearest-point push
    # that can send cloth through the opposite arm or into the chest.
    center = Vector((-.05, .26, 0))
    for iteration in range(5):
        for vertex in new.data.vertices:
            p = new.matrix_world @ vertex.co
            origin = Vector((center.x, center.y, p.z))
            radial = p-origin
            if radial.length < .05:
                continue
            direction = radial.normalized()
            hit, normal, _, _ = tree.ray_cast(origin+direction*4, -direction, 4)
            if hit is not None:
                required = (hit-origin).dot(direction)+args.clearance+iteration*.006
                if radial.length < required:
                    vertex.co = inv @ (origin+direction*required)
        new.data.update()
        fit.update()
    result = contacts(new)
    if args.surface_fit:
        adjacency = [set() for _ in new.data.vertices]
        for edge in new.data.edges:
            a, b = edge.vertices
            adjacency[a].add(b)
            adjacency[b].add(a)
        arm_shapes = [audit.selection(bpy.data.objects['Foot R1 | body'], [side+'Arm', side+'ForeArm'], .35)[:2]
                      for side in ('Right', 'Left')]
        if args.body_fit:
            arm_shapes = [fit.evaluated(bpy.data.objects[n]) for n in ('Foot R1 | body', 'Helmet')]
        history = []
        for iteration in range(120):
            ep, ef = fit.evaluated(new)
            pairs = [pair for shape in arm_shapes for pair in fit.crossings(ep, ef, *shape)]
            history.append(len(pairs))
            if not pairs:
                break
            n = len(new.data.vertices)
            affected = {i % n: 1.0 for face, _ in pairs for i in ef[face]}
            for falloff in (.7, .4, .2):
                for i in list(affected):
                    for j in adjacency[i]:
                        affected.setdefault(j, falloff)
            for i, weight in affected.items():
                p = new.matrix_world @ new.data.vertices[i].co
                d = Vector((p.x-center.x, p.y-center.y, .2*max(p.z-3.3, 0))).normalized()
                new.data.vertices[i].co = inv @ (p+d*.006*weight)
            new.data.update()
            fit.update()
        result = contacts(new)
    displacement = [(new.matrix_world @ v.co-original[i]).length for i,v in enumerate(new.data.vertices)]
    receipt = dict(source=str(SOURCE), source_sha256=HASH, baseline=baseline, candidate=result,
        clearance=args.clearance, maximum_base_displacement=max(displacement),
        changed_base_vertices=sum(d>1e-6 for d in displacement), base_vertices=len(original),
        original_retained=old.name, derived_mantle=new.name, live_simulation=False,
        body_pose_changed=False, sword_changed=False, pending_author_review=True)
    if args.surface_fit:
        receipt['actual_arm_contact_iterations'] = history
    for action in bpy.data.actions:
        action.use_fake_user = True
    scene['r9_mantle_fit'] = json.dumps(receipt)
    bpy.context.preferences.filepaths.save_version = 0
    saved = args.out/'rest_mantle_r9.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
    receipt['candidate_sha256'] = sha(saved)
    (args.out/'fit.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print('MANTLE', json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
