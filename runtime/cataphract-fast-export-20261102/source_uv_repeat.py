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
RAW_COUNTS = (4838, 17632, 4406)  # Saved target: vertices, corners, faces.
MAX_RACE_OUTPUT_BYTES = 16 * 2**20
MAX_RACE_RECEIPT_BYTES = 512 * 1024
RACE_AUXILIARY_RESERVE_BYTES = 128 * 1024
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


def race_native_contract(bpy):
    """The grouping diagnostic is bound to the inspected official native build."""
    app = bpy.app
    if (app.background is not True or tuple(app.version) != (4, 4, 0)
            or app.build_hash != b'05377985c527'):
        raise RuntimeError('UV race diagnostic requires background Blender4.4.0 build05377985c527')
    return dict(background=True, version=list(app.version), build_hash=app.build_hash.decode('ascii'))


def uv_groups(uv, corner_vertices, face_offsets, vertex_count, np):
    """Reproduce Blender4.4 UV-map grouping, not a native FVar introspection API.

    mesh_mapping.cc:77-149 prepends corners, computes cross_poly_v2 winding,
    then groups against one representative (not a transitive union). The
    converter numbers the resulting groups in vertex/list order. All arithmetic
    here is explicit float32; zero-area winding is retained as false, as in C.
    """
    if (uv.dtype != np.dtype('<f4') or uv.ndim != 2 or uv.shape[1] != 2
            or corner_vertices.dtype != np.dtype('<i4') or corner_vertices.shape != (len(uv),)
            or face_offsets.dtype != np.dtype('<i4') or face_offsets.ndim != 1
            or len(face_offsets) < 2 or face_offsets[0] != 0 or face_offsets[-1] != len(uv)
            or np.any(np.diff(face_offsets) < 3) or not np.isfinite(uv).all()
            or type(vertex_count) is not int or not 0 < vertex_count <= RAW_COUNTS[0]
            or len(uv) > RAW_COUNTS[1] or np.any(corner_vertices < 0)
            or np.any(corner_vertices >= vertex_count)):
        raise RuntimeError('Bounded valid float32 UV/corner/face arrays required')
    winding = np.empty(len(face_offsets)-1, dtype=np.bool_)
    corner_faces = np.empty(len(uv), dtype='<i4')
    links = [[] for _ in range(vertex_count)]
    for face, (start, end) in enumerate(zip(face_offsets[:-1], face_offsets[1:])):
        start, end = int(start), int(end)
        cross = np.float32(0); previous = uv[end-1]
        for corner in range(start, end):
            current = uv[corner]
            product = np.float32(np.float32(previous[0]-current[0]) * np.float32(current[1]+previous[1]))
            cross = np.float32(cross + product); previous = current
            links[int(corner_vertices[corner])].append(corner)
        if not np.isfinite(cross):raise RuntimeError('Nonfinite source UV winding')
        winding[face] = cross < 0
        corner_faces[start:end] = face
    indices = np.full(len(uv), -1, dtype='<i4')
    limit = np.float32(.0001); group_count = ambiguous = 0; examples = []
    for vertex, corners in enumerate(links):
        remaining = list(reversed(corners)); groups = []
        while remaining:
            representative, *remaining = remaining
            group, rest = [representative], []
            for corner in remaining:
                delta = np.abs(uv[representative]-uv[corner])
                if (delta[0] < limit and delta[1] < limit
                        and winding[corner_faces[representative]] == winding[corner_faces[corner]]):
                    group.insert(0, corner)
                else:rest.append(corner)
            groups.insert(0, group); remaining = rest
        for group in groups:
            indices[group] = group_count
            bits = uv[group].view('<u4')
            if np.any(bits != bits[0]):
                ambiguous += 1
                if len(examples) < 32:
                    examples.append(dict(index=group_count, vertex=vertex, corners=len(group),
                        members=[dict(corner=corner, face=int(corner_faces[corner]),
                            winding=bool(winding[corner_faces[corner]]),
                            uv=[float(x) for x in uv[corner]], bits=[int(x) for x in uv[corner].view('<u4')])
                            for corner in group[:8]], members_truncated=len(group)>8))
            group_count += 1
    if np.any(indices < 0):raise RuntimeError('UV grouping omitted a source corner')
    return dict(winding=winding, corner_faces=corner_faces, group_indices=indices), dict(
        algorithm='Blender4.4 mesh_mapping.cc UV-map grouping; source-derived indices, not native introspection',
        component_limit=float(limit), comparison='strict less-than; same vertex and UV-face winding',
        group_count=group_count, ambiguous_groups=ambiguous, examples=examples,
        examples_truncated=ambiguous>len(examples),
        causal_applicability='Unequal input bits sharing a reproduced group; native scheduling effect not established')


def _raw_mapping(mesh, np):
    counts = len(mesh.vertices), len(mesh.loops), len(mesh.polygons)
    if counts != RAW_COUNTS:raise RuntimeError('Exact saved target raw topology required')
    layer = mesh.uv_layers.get(UV_NAME)
    if layer is None or len(layer.data) != counts[1]:raise RuntimeError('Exact saved target raw UV layer required')
    uv = np.empty((counts[1], 2), dtype='<f4')
    corners = np.empty(counts[1], dtype='<i4')
    starts = np.empty(counts[2], dtype='<i4'); totals = np.empty(counts[2], dtype='<i4')
    layer.data.foreach_get('uv', uv.ravel()); mesh.loops.foreach_get('vertex_index', corners)
    mesh.polygons.foreach_get('loop_start', starts); mesh.polygons.foreach_get('loop_total', totals)
    offsets = np.concatenate((starts, np.array([counts[1]], dtype='<i4')))
    if not np.array_equal(np.diff(offsets), totals):raise RuntimeError('Raw UV face offsets/totals disagree')
    fields, report = uv_groups(uv, corners, offsets, counts[0], np)
    return dict(uv=uv, corner_vertices=corners, face_offsets=offsets, **fields), report


def _save_race_array(out, name, values, np, artifacts):
    # Bound before opening the next owned evidence file; allow a conservative
    # NumPy header plus the final receipt. No compression/decompression copies.
    existing = sum(path.stat().st_size for path in Path(out).iterdir() if path.is_file())
    if existing + values.nbytes + 1024 + MAX_RACE_RECEIPT_BYTES + RACE_AUXILIARY_RESERVE_BYTES > MAX_RACE_OUTPUT_BYTES:
        raise RuntimeError('UV race numeric output would exceed16MiB before write')
    path = Path(out)/(name+'.npy')
    with path.open('xb') as stream:np.save(stream, values, allow_pickle=False)
    row = dict(file=path.name, bytes=path.stat().st_size,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(), shape=list(values.shape), dtype=values.dtype.str,
        payload_sha256=hashlib.sha256(values.tobytes()).hexdigest())
    artifacts.append(row); return row


def run_race_fixture(target, bpy, np, out, stages, *, appended_ids, modifier_reader, pair_stats):
    """Direct native evaluations only; no snapshot helper, Arena or rendering.

    The caller retains final source/owned Scene cleanup, exactly as run_fixture.
    Only new_from_object's owned zero-user meshes are removed here.
    """
    result = dict(schema='cat-source-uv-race/1', complete=False, errors=[], cleanup_errors=[],
        frames=list(FRAMES), poses=[], artifacts=[], created_ids=[], removed_meshes=[],
        render_attempts=0, native_bank_written=False, quality_equivalence_verified=False, promoted=False,
        scope='Saved target/rig only: evaluated.data, new_from_object twice, evaluated.data; no snapshot/geometry helper',
        maximum_retained_array_bytes=MAX_RETAINED_BYTES, maximum_output_bytes=MAX_RACE_OUTPUT_BYTES,
        grouping_native_api=False, scheduling_cause_verified=False)
    initial = _main(bpy); before = scene = None; owned = {}; pending = {}; first = None
    try:
        from variant_field_probe import mesh_receipt
        objects = [value for value in appended_ids if isinstance(value, bpy.types.Object)]
        if (target.name != TARGET or target.type != 'MESH' or target not in objects
                or not 1 <= len(objects) <= 16 or any(value.users_collection for value in objects)
                or any(initial.get(value.as_pointer()) is not value for value in appended_ids)):
            raise RuntimeError('Exact bounded unlinked saved target/rig closure required')
        # Preflight all twelve evaluated payloads, raw topology and receipt
        # BEFORE constructing the owned Scene or reading a large native field.
        estimated = (12*(UV_SHAPE[0]*UV_SHAPE[1]*4+1024) + RAW_COUNTS[1]*32 + RAW_COUNTS[2]*8
            + MAX_RACE_RECEIPT_BYTES + RACE_AUXILIARY_RESERVE_BYTES
            + sum(path.stat().st_size for path in Path(out).iterdir() if path.is_file()))
        if estimated > MAX_RACE_OUTPUT_BYTES:raise RuntimeError('UV race recipe exceeds16MiB output budget')
        before = _source_state(target, np, modifier_reader, mesh_receipt)
        result['source_before'] = before
        fields, result['grouping'] = _raw_mapping(target.data, np)
        raw_bytes = sum(value.nbytes for value in fields.values())
        if raw_bytes + 4*UV_SHAPE[0]*UV_SHAPE[1]*4 > MAX_RETAINED_BYTES:
            raise RuntimeError('UV race recipe exceeds8MiB retained numeric budget')
        result['raw_arrays'] = {name:_save_race_array(out, 'raw_'+name, value, np, result['artifacts'])
            for name, value in fields.items()}
        del fields
        scene = bpy.data.scenes.new('CAT_Source_UV_Race')
        for value in (scene, scene.collection):owned[value.as_pointer()] = _identity(value)
        for value in objects:
            scene.collection.objects.link(value); value.hide_render = True; value.hide_viewport = False
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            for ordinal, frame in enumerate(FRAMES):
                stages('before_uv_race_evaluation', ordinal=ordinal, frame=frame)
                scene.frame_set(frame); bpy.context.view_layer.update()
                graph = bpy.context.evaluated_depsgraph_get(); evaluated = target.evaluated_get(graph)
                row = dict(ordinal=ordinal, frame=frame, reads=[], comparisons={})
                result['poses'].append(row)
                a = _uv(evaluated.data, np, 0)
                row['reads'].append(_save_race_array(out, 'pose%d_eval_before'%ordinal, a, np, result['artifacts']))
                if first is None:first = a
                for copy_index in range(2):
                    mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=graph)
                    pointer = mesh.as_pointer()
                    if pointer in initial or pointer in owned or mesh.users != 0 or mesh.use_fake_user:
                        raise RuntimeError('Direct UV evaluation must own a new zero-user Mesh')
                    identity = _identity(mesh); owned[pointer] = identity; pending[pointer] = mesh
                    result['created_ids'].append(identity)
                    b = _uv(mesh, np, 2*a.nbytes)
                    row['reads'].append(_save_race_array(out, 'pose%d_copy%d'%(ordinal,copy_index+1), b, np, result['artifacts']))
                    row['comparisons']['eval_before_to_copy%d'%(copy_index+1)] = pair_stats(a,b,np)
                    row['comparisons']['first96_to_copy%d'%(copy_index+1)] = pair_stats(first,b,np)
                    # Every incoming native reference is checked before deletion.
                    if (mesh.users != 0 or mesh.use_fake_user or bpy.data.user_map().get(mesh, set())
                            or _main(bpy).get(pointer) is not mesh):
                        raise RuntimeError('Direct UV Mesh gained a native user; preserve it')
                    bpy.data.meshes.remove(mesh)
                    if pointer in _main(bpy):raise RuntimeError('Direct UV Mesh remains in native Main')
                    pending.pop(pointer); owned.pop(pointer); result['removed_meshes'].append(identity)
                    del b
                b = _uv(evaluated.data, np, 2*a.nbytes)
                row['reads'].append(_save_race_array(out, 'pose%d_eval_after'%ordinal, b, np, result['artifacts']))
                row['comparisons']['eval_before_to_eval_after'] = pair_stats(a,b,np)
                row['comparisons']['first96_to_eval_before'] = pair_stats(first,a,np)
                del a,b
                row['source_unchanged'] = _source_state(target,np,modifier_reader,mesh_receipt) == before
                if not row['source_unchanged']:raise RuntimeError('Saved source changed during direct UV evaluation')
                stages('after_uv_race_evaluation', ordinal=ordinal, frame=frame,
                    uv_sha256=[item['payload_sha256'] for item in row['reads']])
        result['complete'] = True
    except BaseException as error:result['errors'].append(repr(error))
    finally:
        result['pending_owned_meshes'] = [owned[pointer] for pointer in pending]
        if before is not None:
            try:
                result['source_after'] = _source_state(target,np,modifier_reader,mesh_receipt)
                if result['source_after'] != before:raise RuntimeError('Saved source differs at UV race bookend')
            except BaseException as error:result['cleanup_errors'].append(repr(error));result['complete']=False
        try:
            current = _main(bpy)
            unknown = [pointer for pointer in current if pointer not in initial
                and (pointer not in owned or not _same_identity(current[pointer],owned[pointer]))]
            if unknown:raise RuntimeError('Unclassified UV race native IDs: '+repr(unknown))
            result['remaining_known_ids'] = [row for pointer,row in owned.items()
                if _same_identity(current.get(pointer),row)]
        except BaseException as error:result['cleanup_errors'].append(repr(error));result['complete']=False
        if scene is not None:result['owned_scene'] = _identity(scene)
    return json.loads(json.dumps(result, allow_nan=False))
