"""Tiny no-asset Blender ownership/API probe; no rendering or source fixes.

Official Blender4.4.0 rna_Object_data_set ignores None for non-EMPTY objects.
Root runs this finite probe before changing the pool. It records actual users,
all object owners, explicit slot membership, parking and fresh-copy cleanup.
"""
import argparse
import json
from itertools import islice
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
API_SOURCE = "https://github.com/blender/blender/blob/v4.4.0/source/blender/makesrna/intern/rna_object.cc#L483-L516"


def ownership(meshes, objects, slots, *, protected_objects=(), protected_meshes=()):
    """Read-only, primitive actual owners; never infer foreign ownership by users."""
    meshes, objects = tuple(islice(meshes, 4097)), tuple(islice(objects, 50001))
    if len(meshes) > 4096 or len(objects) > 50000 or len(slots) > 8192:
        raise RuntimeError("Finite ownership inventory bounds exceeded")
    pointers = {int(mesh.as_pointer()) for mesh in meshes}
    by_mesh = {key: [] for key in pointers}
    for obj in objects:
        data = getattr(obj, "data", None)
        key = int(data.as_pointer()) if data is not None else None
        if key in by_mesh:
            pointer = int(obj.as_pointer())
            by_mesh[key].append(dict(pointer=pointer, name=obj.name, type=obj.type, data_pointer=key,
                slot=slots.get(pointer), protected_object=pointer in protected_objects,
                classification="pool_slot" if pointer in slots else
                    "protected_object" if pointer in protected_objects else "nonpool_object"))
    return [dict(pointer=int(mesh.as_pointer()), name=mesh.name, users=int(mesh.users),
                 use_fake_user=bool(mesh.use_fake_user), protected_mesh=int(mesh.as_pointer()) in protected_meshes,
                 object_owner_count=len(by_mesh[int(mesh.as_pointer())]),
                 users_minus_object_owners=int(mesh.users)-len(by_mesh[int(mesh.as_pointer())]),
                 owners=by_mesh[int(mesh.as_pointer())]) for mesh in meshes]


def run_probe(bpy, *, record=None):
    original_objects = {int(ob.as_pointer()): int(ob.data.as_pointer()) if ob.data is not None else None
                        for ob in bpy.data.objects}
    original_meshes = {int(mesh.as_pointer()) for mesh in bpy.data.meshes}
    live_objects, live_meshes, snapshots = {}, {}, {}
    def add_mesh(mesh):
        live_meshes[int(mesh.as_pointer())] = mesh
        return mesh
    def add_object(obj):
        live_objects[int(obj.as_pointer())] = obj
        bpy.context.scene.collection.objects.link(obj)
        obj.hide_render = True
        return obj
    def remove_object(obj):
        pointer = int(obj.as_pointer())
        if pointer not in live_objects or pointer in original_objects:
            raise RuntimeError("Refuse deletion of a non-fixture object")
        bpy.data.objects.remove(obj, do_unlink=True)
        del live_objects[pointer]
    def remove_mesh(mesh):
        pointer = int(mesh.as_pointer())
        if pointer not in live_meshes or pointer in original_meshes or mesh.users != 0:
            raise RuntimeError("Refuse deletion of a used/non-fixture mesh")
        bpy.data.meshes.remove(mesh)
        del live_meshes[pointer]
    try:
        source = add_mesh(bpy.data.meshes.new("CAT_Probe_Protected_Source"))
        source.from_pydata([(0., 0., 0.), (1., 0., 0.), (0., 1., 0.)], [], [(0, 1, 2)])
        source_obj = add_object(bpy.data.objects.new("CAT_Probe_Source_Object", source))
        source_id, source_object_id = int(source.as_pointer()), int(source_obj.as_pointer())
        cached = add_mesh(source.copy())
        cached.name = "CAT_Probe_Owned_Cached_Mesh"
        pooled = [add_object(source_obj.copy()) for _ in range(2)]
        for obj in pooled:
            obj.data = cached
        slots = {int(obj.as_pointer()): dict(slot=index, ordinal=0) for index, obj in enumerate(pooled)}
        protected_objects = set(original_objects) | {source_object_id}
        protected_meshes = original_meshes | {source_id}
        def take(label, selected):
            snapshots[label] = ownership(selected, bpy.data.objects, slots,
                protected_objects=protected_objects, protected_meshes=protected_meshes)
            if record is not None:
                record(dict(snapshots=snapshots, owned_slot_object_ids=sorted(slots),
                    protected_source_object_ids=sorted(protected_objects), protected_source_mesh_ids=sorted(protected_meshes)))
        take("before_none", [cached, source])
        before_source_users = int(source.users)
        fresh = add_object(source_obj.copy())
        take("fresh_copy_live", [cached, source])
        remove_object(fresh)
        after_fresh_users = int(source.users)
        take("fresh_copy_removed", [cached, source])
        for obj in pooled:
            obj.data = None
        take("after_none", [cached, source])
        none_ignored = all(obj.data == cached and obj.type == "MESH" for obj in pooled)
        parked = add_mesh(bpy.data.meshes.new("CAT_Probe_Owned_Empty_Mesh_Sentinel"))
        for obj in pooled:
            obj.data = parked
        take("after_parking", [cached, source, parked])
        cached_released = cached.users == 0 and all(obj.data == parked for obj in pooled)
        fixture_nonpool = add_object(bpy.data.objects.new("CAT_Probe_Nonpool_Holder", cached))
        take("nonpool_holder_guard", [cached])
        would_refuse = cached.users != 0
        remove_object(fixture_nonpool)  # Explicitly fixture-owned, not a pool cleanup action.
        take("nonpool_holder_removed", [cached])
        remove_mesh(cached)
        before_close = int(parked.users)
        pooled_ids = list(slots)
        for obj in pooled:
            remove_object(obj)
        take("sentinel_before_free", [parked, source])
        sentinel_zero = parked.users == 0
        remove_mesh(parked)
        source_preserved = (source_obj.data == source and int(source.as_pointer()) == source_id
                            and int(source.users) == before_source_users == after_fresh_users == 1)
        current_objects = {int(ob.as_pointer()): int(ob.data.as_pointer()) if ob.data is not None else None
                           for ob in bpy.data.objects}
        original_preserved = all(current_objects.get(key) == value for key, value in original_objects.items())
        assessment = dict(none_assignment_ignored=none_ignored, cached_users_zero_after_valid_parking=cached_released,
            fresh_copy_cleanup_restored_source_users=before_source_users == after_fresh_users,
            nonpool_holder_would_refuse_deletion=would_refuse, sentinel_users_before_close=before_close,
            sentinel_zero_after_slot_removal=sentinel_zero, simulated_source_preserved=source_preserved,
            original_factory_objects_preserved=original_preserved)
        return dict(assessment=assessment, snapshots=snapshots, owned_slot_object_ids=pooled_ids,
                    protected_source_object_ids=sorted(protected_objects), protected_source_mesh_ids=sorted(protected_meshes),
                    complete=(none_ignored and cached_released and would_refuse and sentinel_zero
                              and source_preserved and original_preserved))
    finally:
        for obj in tuple(live_objects.values()):
            remove_object(obj)
        for mesh in tuple(live_meshes.values()):
            remove_mesh(mesh)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-token", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    if type(budget) is not int or not 0 < budget <= 2*2**30:
        raise RuntimeError("Ownership API probe requires hard Job cap at most2GiB")
    out, work = args.out.resolve(), (ROOT/"_work").resolve()
    if out == work or not out.is_relative_to(work) or (out.exists() and any(out.iterdir())):
        raise ValueError("Fresh owned numeric output required")
    out.mkdir(parents=True, exist_ok=True)
    import bpy
    def partial(value):
        (out/"OWNERSHIP_PARTIAL.json").write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")
    result = run_probe(bpy, record=partial)
    result.update(schema="cat-noasset-mesh-ownership-probe/1", blender_version=bpy.app.version_string,
        api_source=API_SOURCE, source_assets_loaded=False, rendered=False, scene_saved=False,
        source_adapter_changed=False, whole_actor_phase_cleanup_qualified=False)
    (out/"OWNERSHIP.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    if not result["complete"]:
        raise RuntimeError("Actual ownership API differs; preserve evidence before any correction")
    print(json.dumps(dict(probe=str(out/"OWNERSHIP.json"), assessment=result["assessment"])), flush=True)


if __name__ == "__main__":
    main()
