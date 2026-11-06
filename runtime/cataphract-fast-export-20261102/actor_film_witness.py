"""Bounded passive same-film observations; never complete native-input proof."""
import hashlib
import json
import math
import re


def _need(ok, message):
    if not ok: raise RuntimeError(message)


def _identity(value):
    return None if value is None else [int(value.as_pointer()), int(getattr(value, "session_uid", 0))]


def _matrix(value):
    result = [[float(cell) for cell in row] for row in value]
    _need(len(result) == 4 and all(len(row) == 4 for row in result)
          and all(math.isfinite(x) for row in result for x in row), "Finite existing matrix required")
    return result


def coordinate_receipt(cap):
    """Observe existing snapshot RNA now; never reconstruct pre-assignment state."""
    def matrices(source, stored, clone):
        source, stored, clone = _matrix(source), _matrix(stored), _matrix(clone)
        return dict(source=source, stored=stored, clone=clone,
            stored_clone_max_abs=max(abs(stored[i][j]-clone[i][j]) for i in range(4) for j in range(4)),
            stored_min_scale=min(math.sqrt(sum(stored[i][j]**2 for i in range(3))) for j in range(3)))
    _need(len(cap.clones)+len(cap.coordinates) <= 8192, "Bounded existing snapshot matrices required")
    result = dict(schema="cat-actual-coordinate-observation/1", phase=getattr(cap, "phase", None),
        observation="Actual existing RNA at call time; not counterfactual original readback",
        full_native_input_identity_proven=False,
        source_matrices={name: matrices(cap.sources[name].matrix_world, cap.matrices[name], clone.matrix_world)
            for name, clone in sorted(cap.clones.items())},
        coordinate_matrices={key: matrices(source.matrix_world, cap.coordinate_matrices[key], clone.matrix_world)
            for key, (source, clone) in sorted(cap.coordinates.items())})
    _need(len(json.dumps(result, allow_nan=False).encode()) <= 2*2**20, "Coordinate observation exceeds2MiB")
    return result


def film_witness(cap, plan, boxes, *, np, fields_fn, shader_fn, max_bytes=2*2**20):
    """Read existing owned staging only; callers record intentional mode flags."""
    from catalogue_repeat_probe import StagedInputWitness, staged_input_witness
    StagedInputWitness.validate_max_bytes(max_bytes)
    if max_bytes == 4*2**20:
        # The larger scalar receipt is admitted only for the exact full third group.
        _need(getattr(cap, "full_source", None) is True
              and type(getattr(cap, "phase", None)) is int and cap.phase == 0
              and type(getattr(cap, "max_contexts", None)) is int and cap.max_contexts == 30
              and type(plan.width) is int and plan.width == 1536
              and type(plan.height) is int and plan.height == 326,
              "4MiB witness requires the exact full-source phase0/30-context film")
        keys = getattr(cap, "render_keys", None)
        _need(type(keys) in (tuple, list) and len(keys) == 74
              and all(type(key) is str and key for key in keys) and len(set(keys)) == 74,
              "4MiB witness requires all74 unique original render keys")
        placements = plan.placements
        _need(type(placements) in (tuple, list) and len(placements) == 30
              and all(type(row) in (tuple, list) and len(row) == 3 for row in placements)
              and tuple(row[0] for row in placements) == tuple(key+"__face_5" for key in keys[44:]),
              "4MiB witness requires the exact third30 render keys at facing5")
    from persistent_join import BUILTINS, LAYOUT, field_schema, fields as complete_fields, fetch, attribute

    need, identity, matrix = _need, _identity, _matrix
    options = {} if max_bytes == 2*2**20 else {"max_bytes": max_bytes}
    base = staged_input_witness(cap, **options)
    value, populations = json.loads(base.raw), dict(base.populations)
    for name in ("engine", "use_compositing", "use_sequencer", "use_persistent_data"):
        del value["render"][name]
    cam, render = cap.cam, cap.s.render
    value["film_camera"] = dict(matrix=matrix(cap.s.camera.matrix_world),
        pixel_aspect=[float(render.pixel_aspect_x), float(render.pixel_aspect_y)],
        python={name: float(getattr(cam, name)) for name in ("W", "H", "ppm", "px", "py")},
        basis={name: [float(x) for x in getattr(cam, name)] for name in ("right", "up", "d")})
    if hasattr(cap.s.cycles, "sampling_pattern"):
        value["cycles"]["sampling_pattern"] = cap.s.cycles.sampling_pattern
    placements = list(plan.placements)
    need(0 < len(placements) <= 32 and type(plan.width) is int and type(plan.height) is int
         and 0 < plan.width <= 8192 and 0 < plan.height <= 8192, "Bounded actual film plan required")
    value["film_plan"] = dict(width=plan.width, height=plan.height,
        placements=[list(p) for p in placements], boxes=[[p[0], list(boxes[p[0]])] for p in placements])
    active = [ob for slot in cap._slots for ob in slot["objects"] if not ob.hide_render]
    objects = {ob.as_pointer(): ob for ob in (*cap.s.objects, *cap.sources.values(), *cap.clones.values())}
    need(0 < len(objects) <= 8192, "Bounded actual object link observation required")
    links, collections, collection_rows, membership_count = [], [], [], 0
    for _, ob in sorted(objects.items()):
        users, linking = list(ob.users_collection), ob.light_linking
        need(len(users) <= 4096, "Bounded object collection memberships required")
        receiver, blocker = linking.receiver_collection, linking.blocker_collection
        links.append(dict(object=identity(ob), users_collection=sorted(map(identity, users)),
            receiver=identity(receiver), blocker=identity(blocker)))
        collections.extend([*users, *[item for item in (receiver, blocker) if item is not None]])
    seen_collections = set()
    while collections:
        collection = collections.pop(); pointer = collection.as_pointer()
        if pointer in seen_collections: continue
        seen_collections.add(pointer)
        need(len(seen_collections) <= 4096, "Bounded actual linked collection census required")
        members, children = list(collection.objects), list(collection.children)
        membership_count += len(members)+len(children)
        need(membership_count <= 65536, "Bounded actual linked collection memberships required")
        collection_rows.append(dict(identity=identity(collection), objects=sorted(map(identity, members)), children=sorted(map(identity, children))))
        collections.extend(children)
    value["film_light_linking"] = dict(objects=links, collections=sorted(collection_rows, key=lambda row: row["identity"]))
    owned = {item[0].as_pointer(): item[0] for item in cap.tile_geometry.values()}
    need(0 < len(active) <= 8192 and all(ob.data.as_pointer() in owned for ob in active),
         "Only active pooled mesh bindings may be observed")
    selected = {ob.data.as_pointer(): ob.data for ob in active}
    meshes = [selected[key] for key in sorted(selected)]
    need(len(meshes) <= 512, "Bounded active mesh census required")
    cap._preflight_meshes(meshes, allow_slots=True)
    streaming = fields_fn is complete_fields
    def prepare(mesh, cumulative):
        schema, expected, budget, peak = field_schema(mesh), {}, 0, 0
        counts = {name: len(getattr(mesh, field)) for name, field in
                  (("POINT", "vertices"), ("EDGE", "edges"), ("FACE", "polygons"), ("CORNER", "loops"))}
        detail = dict(mesh=identity(mesh), name=getattr(mesh,"name",""), domain_counts=counts)
        names = {layer.name for layer in mesh.uv_layers}
        descriptors = [("uv:"+layer.name, "CORNER", "FLOAT2", len(layer.data)) for layer in mesh.uv_layers]
        descriptors += [("attr:"+a.name, a.domain, a.data_type, len(a.data)) for a in mesh.attributes
                        if a.name not in BUILTINS and a.name not in names]
        need(len(descriptors) <= 256 and len({row[0] for row in descriptors}) == len(descriptors), "Bounded unique field schema required")
        for name, domain, kind, count in descriptors:
            need(domain in counts and count == counts[domain] and kind in LAYOUT, "Supported exact field domain/schema required")
            _, dtype, width = LAYOUT[kind]
            dtype = np.dtype("u1" if kind == "BYTE_COLOR" else dtype)
            # BYTE_COLOR's existing reader uses f32 decode, multiply/rint and u8 conversion.
            field_budget = count*width*(14 if kind == "BYTE_COLOR" else dtype.itemsize+1)
            budget += field_budget; peak = max(peak,field_budget)
            need(field_budget <= 8*2**20, "Field peak budget exceeded: "+json.dumps(dict(detail,
                field=name,field_peak_estimate_bytes=field_budget,mesh_work_estimate_bytes=budget,cumulative_work_estimate_bytes=cumulative+budget)))
            expected[name] = (domain, kind, dtype, (count, width))
        return schema, expected, budget, peak, detail
    # Original SourceRenderCatalog copies each source at most once/context;
    # coordinate baking adds at most one POINT/FLOAT_VECTOR per known frame.
    need(0 < len(cap.clones) <= 512, "Bounded original source schema census required")
    source_work = source_points = 0
    for clone in cap.clones.values():
        _, _, work, _, _ = prepare(clone.data,source_work)
        source_work += work; source_points += len(clone.data.vertices)
    coordinate_work_bound = len(placements)*source_points*3*5*len(cap.coordinate_matrices)
    work_limit = len(placements)*source_work+coordinate_work_bound
    prepared, estimate, peak_estimate = [], 0, 0
    for mesh in meshes:
        schema, expected, budget, peak, detail = prepare(mesh,estimate)
        estimate += budget
        need(estimate <= work_limit and (streaming or budget <= 32*2**20),
            "Field work/whole-mesh budget exceeded: "+json.dumps(dict(detail,mesh_work_estimate_bytes=budget,
            cumulative_work_estimate_bytes=estimate,work_limit_bytes=work_limit,field_peak_estimate_bytes=peak)))
        peak_estimate = max(peak_estimate,peak if streaming else budget)
        prepared.append((mesh, schema, expected))
    def fresh_fields(mesh, expected):
        if not streaming:
            fields = fields_fn(mesh)
            need(type(fields) is dict and fields.keys() == expected.keys(), "Exact fresh mesh fields required")
            for name, row in fields.items(): yield (name,*row)
            return
        names = {layer.name for layer in mesh.uv_layers}
        for layer in mesh.uv_layers:
            name = "uv:"+layer.name
            need(name in expected and len(layer.data) == expected[name][3][0], "Fresh UV schema changed before read")
            yield name,"CORNER","FLOAT2",fetch(layer.data,"uv","f4",2)
        for attr in mesh.attributes:
            if attr.name not in BUILTINS and attr.name not in names:
                name = "attr:"+attr.name
                need(name in expected and (attr.domain,attr.data_type,len(attr.data)) ==
                     (expected[name][0],expected[name][1],expected[name][3][0]), "Fresh attribute schema changed before read")
                yield name,attr.domain,attr.data_type,attribute(attr)
    records, material_ids, material_bindings = [], {}, []
    for ob in active:
        bindings = []
        for slot in ob.material_slots:
            bindings.append([slot.link, identity(slot.material)])
            if slot.material is not None: material_ids[slot.material.as_pointer()] = slot.material
        material_bindings.append(dict(object=identity(ob), mesh=identity(ob.data), slots=bindings))
    for mesh, schema, expected in prepared:
        rows = {}
        for name, observed_domain, observed_kind, array in fresh_fields(mesh,expected):
            need(name in expected and name not in rows,"Exact unique fresh field required")
            domain, kind, dtype, shape = expected[name]
            need(observed_domain == domain and observed_kind == kind and isinstance(array, np.ndarray)
                 and array.dtype == dtype and array.shape == shape and array.flags.c_contiguous
                 and array.nbytes == math.prod(shape)*dtype.itemsize, "Exact field array layout required")
            need(dtype.kind != "f" or np.isfinite(array).all(), "Finite fresh mesh fields required")
            rows[name] = dict(domain=domain, kind=kind, dtype=dtype.str, shape=list(shape), bytes=array.nbytes,
                sha256=hashlib.sha256(memoryview(array).cast("B") if array.nbytes else b"").hexdigest())
            del array  # Release the current field before the next native allocation.
        need(rows.keys() == expected.keys(), "Complete fresh mesh fields required")
        need(field_schema(mesh) == schema, "Mesh schema changed during field observation")
        records.append(dict(identity=identity(mesh), schema=schema, fields=rows))
    cap._preflight_meshes(meshes, allow_slots=True)
    value["film_meshes"], value["film_bindings"] = records, sorted(material_bindings, key=lambda row: row["object"])
    trees, seen, bindings, targets, node_count = [], set(), [], {}, 0
    for material in material_ids.values():
        if material.node_tree is not None: trees.append(material.node_tree)
    while trees:
        tree = trees.pop(); pointer = tree.as_pointer()
        if pointer in seen: continue
        seen.add(pointer); need(len(seen) <= 4096, "Bounded active shader trees required")
        for node in tree.nodes:
            node_count += 1; need(node_count <= 100000, "Bounded active shader nodes required")
            image, obj, nested = getattr(node, "image", None), getattr(node, "object", None), getattr(node, "node_tree", None)
            bindings.append([identity(tree), node.name, node.type, identity(image), identity(obj), identity(nested)])
            if nested is not None: trees.append(nested)
            if image is not None and "Original_Hoplite_Chi_Rho" in image.name:
                loaded = bool(image.has_data)  # Must precede interpretation getters; never read pixels/size/channels.
                targets[image.as_pointer()] = dict(identity=identity(image), name=image.name, has_data=loaded,
                    colorspace=image.colorspace_settings.name, alpha_mode=image.alpha_mode,
                    use_half_precision=image.use_half_precision, cache_key=cap.images.keys.get(image.as_pointer()))
    materials = []
    for pointer, material in sorted(material_ids.items()):
        digest = shader_fn(material)
        need(type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest), "Existing shader signature required")
        materials.append(dict(identity=identity(material), sha256=digest))
    value["film_materials"] = dict(hashes=materials, bindings=sorted(bindings, key=lambda row: (row[0], row[1])))
    value["film_target_images"] = [targets[key] for key in sorted(targets)]
    coordinates = coordinate_receipt(cap)
    value["film_source_matrices"] = coordinates.pop("source_matrices")
    value["film_coordinate_matrices"] = coordinates.pop("coordinate_matrices")
    value["film_coordinate_observation"] = coordinates
    populations.update(film_active_meshes=len(meshes), film_active_materials=len(materials),
        field_read_estimate_bytes=estimate,field_peak_estimate_bytes=peak_estimate,
        field_work_limit_bytes=work_limit,field_source_work_estimate_bytes=source_work,
        field_coordinate_work_bound_bytes=coordinate_work_bound,field_streaming=streaming)
    return StagedInputWitness(value, populations, **options)
