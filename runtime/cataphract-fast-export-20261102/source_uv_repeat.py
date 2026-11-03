"""Append-only saved-source UV repeat diagnostic; no rendering or join arena.

The caller owns the appended closure and final Scene/snapshot cleanup.  This
module removes only the one proven previous snapshot between source evaluations.
"""
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace


TARGET = "Cataphract_R9_Joined_Poll_Face_Armor"
UV_NAME = "Fitted_armor_lamellae"
UV_SHAPE = (145456, 2)
MAX_RETAINED_BYTES = 8 * 2**20
FRAMES = (96, 97, 96)
NAMED_COLD = "67ef3a430d042c305dc8452a9ed7a04aa63cd6de797d5ef7467f4cec34414f8e"
NAMED_WARM = "22cc01bf1539d9b6b7121276f2a14bad33a29cc14e27639b19bbda34ae60334f"


def _identity(value):
    return dict(pointer=int(value.as_pointer()), name=str(value.name),
        python_type=type(value).__name__, session_uid=getattr(value, "session_uid", None))


def _main(bpy):
    return {value.as_pointer(): value for value in bpy.data.user_map()}


def _same_identity(value, row):
    return value is not None and _identity(value) == row


def _world(obj):
    return dict(matrix_world=[[float(x) for x in row] for row in obj.matrix_world],
        location=[float(x) for x in obj.location], rotation_mode=str(obj.rotation_mode),
        rotation_euler=[float(x) for x in obj.rotation_euler],
        rotation_quaternion=[float(x) for x in obj.rotation_quaternion],
        scale=[float(x) for x in obj.scale])


def _source_state(target, np, modifier_reader, mesh_receipt):
    return copy.deepcopy(dict(object=_identity(target), mesh=_identity(target.data),
        raw_mesh=mesh_receipt(target.data, np), modifiers=modifier_reader(target, identities=True),
        data_materials=[_identity(value) if value else None for value in target.data.materials],
        effective_slots=[dict(link=str(slot.link), material=_identity(slot.material) if slot.material else None)
            for slot in target.material_slots]))


def _remove_previous(cap, bpy, protected):
    """All ownership/user checks precede either destructive native operation."""
    if set(cap.clones) != {TARGET}:
        raise RuntimeError("UV fixture requires exactly one known previous snapshot")
    clone = cap.clones[TARGET]; mesh = clone.data
    main = _main(bpy); cp, mp = clone.as_pointer(), mesh.as_pointer()
    users = bpy.data.user_map()
    if (cp in protected or mp in protected or cp == mp
            or main.get(cp) is not clone or main.get(mp) is not mesh
            or clone.use_fake_user or mesh.use_fake_user or clone.users != 1 or mesh.users != 1
            or tuple(clone.users_collection) != (cap.s.collection,)
            or {value.as_pointer() for value in users.get(mesh, ())} != {cp}
            or any(value.as_pointer() not in {cap.s.as_pointer(), cap.s.collection.as_pointer()}
                for value in users.get(clone, ()))):
        raise RuntimeError("Unsafe UV snapshot ownership/users/native incoming references; preserve IDs")
    receipt = dict(object=_identity(clone), mesh=_identity(mesh))
    bpy.data.objects.remove(clone, do_unlink=True)
    if mesh.users != 0:
        raise RuntimeError("UV snapshot Mesh retained a user after known Object removal")
    bpy.data.meshes.remove(mesh)
    if {cp, mp}.intersection(_main(bpy)):
        raise RuntimeError("Known UV snapshot IDs remain in native Main after removal")
    cap.clones = {}; cap.matrices = {}; cap.points = {}; cap.triangles = {}
    receipt["native_absence_verified"] = True
    return receipt


def _uv(mesh, np, retained):
    """Preflight all retained raw arrays before allocating/copying the next one."""
    layer = mesh.uv_layers.get(UV_NAME)
    if layer is None or (len(layer.data), 2) != UV_SHAPE:
        raise RuntimeError("Exact native target UV float32[145456,2] required")
    required = UV_SHAPE[0] * UV_SHAPE[1] * np.dtype("<f4").itemsize
    if retained + required > MAX_RETAINED_BYTES:
        raise RuntimeError("UV repeat retained-array budget exceeds8MiB before copy")
    values = np.empty(UV_SHAPE, dtype="<f4")
    layer.data.foreach_get("uv", values.ravel())
    if not np.isfinite(values).all():
        raise RuntimeError("Native source UV field contains nonfinite values")
    # Immutable bytes backing prevents accidental edits, including setflags.
    frozen = np.frombuffer(values.tobytes(), dtype="<f4").reshape(UV_SHAPE)
    return frozen


def run_fixture(target, bpy, np, out, stages, *, appended_ids, modifier_reader, pair_stats):
    """Return primitive evidence; a nonidentical repeat is an expected result."""
    result = dict(schema="cat-source-uv-repeat/1", complete=False, errors=[], cleanup_errors=[],
        frames=list(FRAMES), poses=[], removed_previous=[], created_ids=[],
        render_attempts=0, native_bank_written=False, quality_equivalence_verified=False,
        promoted=False, scope="Appended saved source only; no production Session, arena, join, HeadCopy or refresh",
        cleanup_owner="Caller removes final snapshot, owned Scene and appended closure")
    cap = scene = None; arrays = []; initial = _main(bpy); created = {}
    before = None
    try:
        # Native modules remain behind the caller's START/source pin gate.
        from variant_field_probe import mesh_receipt
        objects = [value for value in appended_ids if isinstance(value, bpy.types.Object)]
        if (target.name != TARGET or target.type != "MESH" or target not in objects
                or not 1 <= len(objects) <= 16 or len({value.as_pointer() for value in objects}) != len(objects)
                or any(value.users_collection for value in objects)
                or any(initial.get(value.as_pointer()) is not value for value in appended_ids)):
            raise RuntimeError("One exact bounded unlinked appended target/rig closure required")
        before = _source_state(target, np, modifier_reader, mesh_receipt)
        result["source_before"] = before
        result["source_guard_scope"] = "Raw source Mesh fields, modifier properties/identities and DATA/effective material slots; shader graphs are not hashed here; caller pins the frozen blend"
        scene = bpy.data.scenes.new("CAT_Source_UV_Repeat")
        created[scene.as_pointer()] = _identity(scene)
        created[scene.collection.as_pointer()] = _identity(scene.collection)
        for value in objects:
            scene.collection.objects.link(value); value.hide_render = True; value.hide_viewport = False
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            import snapshot as staged
            cap = SimpleNamespace(s=scene, sources={TARGET:target}, clones={}, tiles={}, tile_geometry={}, cases={},
                coordinates={}, maximum=0., session=SimpleNamespace(update=scene.frame_set),
                world_geometry=staged._world_geometry)
            for ordinal, frame in enumerate(FRAMES):
                if cap.clones:
                    result["removed_previous"].append(_remove_previous(cap, bpy, set(initial)))
                stages("before_source_uv_snapshot", ordinal=ordinal, frame=frame)
                staged.StagedNativeCapture.snapshot(cap, frame)
                if set(cap.clones) != {TARGET}:
                    raise RuntimeError("UV staged snapshot returned unexpected source coverage")
                clone = cap.clones[TARGET]; mesh = clone.data
                for value in (clone, mesh):
                    pointer = value.as_pointer()
                    if pointer in initial:
                        raise RuntimeError("UV staged snapshot aliases original appended/native ID")
                    created[(pointer, len(result["poses"]))] = _identity(value)
                values = _uv(mesh, np, sum(value.nbytes for value in arrays)); arrays.append(values)
                current_source = _source_state(target, np, modifier_reader, mesh_receipt)
                row = dict(ordinal=ordinal, frame=frame, snapshot_object=_identity(clone), snapshot_mesh=_identity(mesh),
                    source_world=_world(target), snapshot_world=_world(clone),
                    uv=dict(name=UV_NAME, shape=list(values.shape), dtype=values.dtype.str,
                        bytes=int(values.nbytes), sha256=hashlib.sha256(values.tobytes()).hexdigest()),
                    mesh=copy.deepcopy(mesh_receipt(mesh, np)), source_unchanged=current_source == before)
                result["poses"].append(row)
                stages("after_source_uv_snapshot", ordinal=ordinal, frame=frame, uv_sha256=row["uv"]["sha256"])
                if current_source != before:
                    raise RuntimeError("Original saved source mesh/modifier/material state changed during UV evaluation")
            result["comparisons"] = dict(first96_to97=pair_stats(arrays[0], arrays[1], np),
                first96_to_last96=pair_stats(arrays[0], arrays[2], np))
            result["repeat_uv_bit_exact"] = arrays[0].tobytes() == arrays[2].tobytes()
            hashes = [row["uv"]["sha256"] for row in result["poses"]]
            result["named_actor_pattern"] = dict(cold_sha256=NAMED_COLD, warm_sha256=NAMED_WARM,
                first96_matches_cold=hashes[0] == NAMED_COLD, last96_matches_warm=hashes[2] == NAMED_WARM,
                diagnostic_only=True)
            result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error))
    finally:
        if before is not None:
            try:
                result["source_after"] = _source_state(target, np, modifier_reader, mesh_receipt)
                if result["source_after"] != before:
                    raise RuntimeError("Original saved source state differs at UV fixture bookend")
            except BaseException as error:
                result["cleanup_errors"].append(repr(error)); result["complete"] = False
        if arrays:
            try:
                path = Path(out) / "SOURCE_UV_RAW.npz"
                fields = dict(zip(("first96", "middle97", "last96"), arrays))
                with path.open("xb") as stream:np.savez(stream, **fields)
                result["raw_uv"] = dict(file=path.name, bytes=path.stat().st_size,
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    retained_array_bytes=sum(value.nbytes for value in arrays),
                    fields=list(fields), partial=len(arrays) != len(FRAMES),
                    storage="Unmodified little-endian float32 UV bits; independent immutable copies")
            except BaseException as error:
                result["cleanup_errors"].append("raw_uv_archive: " + repr(error)); result["complete"] = False
        result["created_ids"] = list(created.values())
        try:
            current = _main(bpy)
            result["remaining_known_ids"] = [row for row in result["created_ids"]
                if _same_identity(current.get(row["pointer"]), row)]
            unknown = {pointer for pointer, value in current.items() if pointer not in initial
                and not any(_same_identity(value, row) for row in result["created_ids"])}
            if unknown:raise RuntimeError("Unclassified new native IDs during UV fixture: " + repr(sorted(unknown)))
        except BaseException as error:
            result["cleanup_errors"].append(repr(error)); result["complete"] = False
        if cap is not None:result["maximum_native_snapshot_error"] = float(cap.maximum)
        if scene is not None:result["owned_scene"] = _identity(scene)
    # Ensure no native wrappers, mutable source receipts or numpy arrays escape.
    return json.loads(json.dumps(result, allow_nan=False))
