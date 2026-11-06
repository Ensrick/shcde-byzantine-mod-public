"""Opt-in inactive clean packed-image residency, with non-loading inventory.

No Blender import. Never read Image.size/channels/is_float/pixels: their RNA
getters may acquire/decode an unloaded buffer. Dimensions come only from the
existing native Images.keys metadata. buffers_free also frees Blender GPU
textures; native pixel/resource/time A/B qualification is mandatory.
"""
import hashlib
import json
import time

MAX_IMAGES, MAX_NODES, MAX_TREES = 8192, 100000, 2000
HARD_MAX_TREES = 4096
MAX_BOOKEND_CHANGES, MAX_BOOKEND_DETAIL_BYTES = 32, 65536


def _small(value):
    """Bound copied fingerprint strings; never access an RNA object."""
    if isinstance(value, str) and len(value) > 192:
        return dict(prefix=value[:192], characters=len(value),
            sha256=hashlib.sha256(value.encode('utf-8')).hexdigest(), truncated=True)
    return value


def _bookend_changes(before, after, *, missing, unexpected, binding_missing, binding_changed):
    """Differences in already-observed fingerprints only; no extra getters."""
    changes, counts, used = [], {}, 0
    def emit(kind, **fields):
        nonlocal used
        counts[kind] = counts.get(kind, 0) + 1
        if len(changes) >= MAX_BOOKEND_CHANGES: return
        row = dict(kind=kind, **fields)
        size = len(json.dumps(row, separators=(',', ':'), allow_nan=False).encode('utf-8'))
        if used + size > MAX_BOOKEND_DETAIL_BYTES - 4096: return
        changes.append(row); used += size
    def metadata(row):
        if row is None: return None
        return {key: _small(value) for key, value in row.items() if key != 'packed_payloads'}
    def fields(left, right):
        left, right = left or {}, right or {}
        return [key for key in sorted(set(left) | set(right))
            if key not in left or key not in right or left[key] != right[key]]
    for key in sorted(missing):
        emit('initial_image_missing', image_id=key,
            expected=list(before['image_kinds'][key]), observed=None)
    for key in sorted(unexpected):
        emit('unexpected_image_added', image_id=key,
            expected=None, observed=list(after['image_kinds'][key]))
    for key in sorted(set(before['packed']) | set(after['packed'])):
        first, last = before['packed'].get(key), after['packed'].get(key)
        old, new = metadata(first), metadata(last)
        changed = fields(old, new)
        if changed or (first is None) != (last is None):
            emit('packed_metadata_changed', image_id=key, changed_fields=changed,
                expected=old, observed=new)
        old_payloads, new_payloads = (first or {}).get('packed_payloads', []), (last or {}).get('packed_payloads', [])
        for index in range(max(len(old_payloads), len(new_payloads))):
            old = old_payloads[index] if index < len(old_payloads) else None
            new = new_payloads[index] if index < len(new_payloads) else None
            if old != new:
                emit('packed_payload_changed', image_id=key, payload_index=index,
                    changed_fields=fields(old, new), expected=metadata(old), observed=metadata(new))
    for key in sorted(binding_missing):
        emit('initial_node_tree_missing', tree_id=key,
            expected_binding_count=len(before['bindings'][key]), observed=None)
    for key in sorted(binding_changed):
        first, last = before['bindings'][key], after['bindings'][key]
        old, new = {row[0]: row[1:] for row in first}, {row[0]: row[1:] for row in last}
        if len(old) != len(first) or len(new) != len(last):
            # Native node names are unique, but diagnostics must not merge an
            # unexpected duplicate-name observation or affect the old Boolean.
            emit('ambiguous_node_names', tree_id=key, expected_binding_count=len(first),
                observed_binding_count=len(last))
            continue
        for name in sorted(set(old) | set(new)):
            if old.get(name) == new.get(name): continue
            names = ('node_type', 'image_id', 'child_tree_id')
            old_row = dict(zip(names, old[name])) if name in old else None
            new_row = dict(zip(names, new[name])) if name in new else None
            emit('node_binding_changed', tree_id=key, node_name=_small(name),
                changed_fields=fields(old_row, new_row), expected=old_row, observed=new_row)
    for phase, fingerprint in (('before', before), ('after', after)):
        for error in fingerprint['unknown']:
            emit('unknown_graph', phase=phase, tree_id=None, reason=_small(error))
    total = sum(counts.values())
    return dict(complete=True, max_changes=MAX_BOOKEND_CHANGES,
        max_detail_bytes=MAX_BOOKEND_DETAIL_BYTES, total_change_count=total,
        reported_change_count=len(changes), truncated=total != len(changes),
        change_counts=counts, changes=changes,
        unknown_graph_ids_available=False,
        scope='Existing fingerprint values only; unknown graph messages do not identify every root')


def _tree_budget(value):
    if type(value) is not int or not 1 <= value <= HARD_MAX_TREES:
        raise ValueError("Shader tree budget must be an integer from1 through4096")
    return value


class _InventoryLimit(RuntimeError):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


def _tree_walk(roots, *, max_trees=MAX_TREES):
    """Conservative recursive shader image references; unknown means no sweep."""
    max_trees = _tree_budget(max_trees)
    stack, seen, images, bindings, errors, nodes = list(roots), set(), set(), {}, [], 0
    overflow = []
    while stack:
        tree = stack.pop()
        if tree is None:
            errors.append("Missing active shader tree")
            continue
        try:
            key = int(tree.as_pointer())
            if key in seen:
                continue
            if len(seen) >= max_trees:
                raise _InventoryLimit("recursive_trees", "Shader tree inventory exceeds bounded capacity: "
                    f"observed_at_least={len(seen)+1}, max_trees={max_trees}")
            seen.add(key)
            values = []
            for node in tree.nodes:
                nodes += 1
                if nodes > MAX_NODES:
                    raise _InventoryLimit("nodes", "Shader node inventory exceeds bounded capacity: "
                        f"observed_at_least={nodes}, max_nodes={MAX_NODES}")
                kind, name = node.type, node.name
                image = getattr(node, "image", None)
                pointer = int(image.as_pointer()) if image is not None else None
                if pointer is not None:
                    images.add(pointer)
                child = getattr(node, "node_tree", None)
                child_pointer = int(child.as_pointer()) if child is not None else None
                values.append((name, kind, pointer, child_pointer))
                if child is not None:
                    stack.append(child)
                elif kind in ("GROUP", "CUSTOM", "SCRIPT"):
                    errors.append("Unknown/missing shader subtree: " + name[:160])
            bindings[key] = tuple(sorted(values))
        except Exception as error:
            errors.append(repr(error)[:240])
            if isinstance(error, _InventoryLimit):
                overflow.append(error.kind)
            if isinstance(error, _InventoryLimit) or nodes > MAX_NODES or len(seen) >= max_trees:
                break
    return images, bindings, errors[:100], dict(trees_visited=len(seen), nodes_visited=nodes,
        binding_trees=len(bindings), overflow_kinds=overflow)


class ImageResidency:
    def __init__(self, images_getter, cache_keys_getter, scene_getter, *, materials_getter=None,
                 main_identity=None, max_trees=MAX_TREES):
        self._max_trees = _tree_budget(max_trees)
        if not all(callable(value) for value in (images_getter, cache_keys_getter, scene_getter)):
            raise TypeError("Current image/cache/scene resolvers required")
        self.images, self.keys, self.scene = images_getter, cache_keys_getter, scene_getter
        self.materials = materials_getter
        self.main_identity = main_identity or (lambda: None)
        self.main = self.main_identity()
        self._bookend = None
        self.last_report = None

    @property
    def max_trees(self):
        return self._max_trees

    def _check_main(self):
        if self.main_identity() != self.main:
            raise RuntimeError("Image residency cannot cross a replaced Blender Main")

    def _roots(self, *, all_materials=False):
        roots, errors, root_ids = [], [], set()
        overflow, observed = [], 0
        def append(tree):
            nonlocal observed
            key = int(tree.as_pointer()) if tree is not None else None
            if key not in root_ids:
                observed = len(root_ids)+1
                if len(root_ids) >= self.max_trees:
                    raise _InventoryLimit("root_trees", "Shader root inventory exceeds bounded capacity: "
                        f"observed_at_least={observed}, max_trees={self.max_trees}")
                root_ids.add(key)
                roots.append(tree)
        scene = self.scene()
        try:
            if len(scene.objects) > 50000:
                raise _InventoryLimit("scene_objects", "Scene object inventory exceeds bounded capacity50000")
            if all_materials and self.materials is not None:
                materials = self.materials()
                if len(materials) > 20000:
                    raise _InventoryLimit("materials", "Material inventory exceeds bounded capacity20000")
                for material in materials:
                    if material.use_nodes:
                        append(material.node_tree)
            world = scene.world
            if world is not None and world.use_nodes:
                append(world.node_tree)
            for obj in scene.objects:
                if not all_materials and obj.hide_render:
                    continue
                if obj.type == "LIGHT" and obj.data.use_nodes:
                    append(obj.data.node_tree)
                if not all_materials or self.materials is None:
                    for slot in getattr(obj, "material_slots", ()):
                        material = slot.material
                        if material is not None and material.use_nodes:
                            append(material.node_tree)
        except Exception as error:
            errors.append(repr(error)[:240])
            if isinstance(error, _InventoryLimit):
                overflow.append(error.kind)
        return roots, errors, dict(root_trees_collected=len(roots),
            root_trees_observed_at_least=observed, overflow_kinds=overflow)

    def _protected(self, *, all_materials=False):
        roots, errors, root_counts = self._roots(all_materials=all_materials)
        images, bindings, unknown, walk_counts = _tree_walk(roots, max_trees=self.max_trees)
        combined = (errors+unknown)[:100]
        counts = dict(all_materials=all_materials, max_trees=self.max_trees, max_nodes=MAX_NODES,
            root_trees_collected=root_counts["root_trees_collected"],
            root_trees_observed_at_least=root_counts["root_trees_observed_at_least"],
            trees_visited=walk_counts["trees_visited"], nodes_visited=walk_counts["nodes_visited"],
            binding_trees=walk_counts["binding_trees"],
            overflow_kinds=root_counts["overflow_kinds"]+walk_counts["overflow_kinds"],
            inventory_complete=not combined)
        return images, bindings, combined, counts

    @staticmethod
    def _metadata(image, cache):
        # has_data FIRST. No buffer-acquiring image getters, even when loaded.
        loaded = bool(image.has_data)
        pointer = int(image.as_pointer())
        source, packed = image.source, image.packed_file
        dirty = bool(image.is_dirty)
        multiple = bool(getattr(image, "is_multiview", True) or getattr(image, "is_stereo_3d", True))
        packed_count = len(image.packed_files)
        static = source == "FILE" and packed is not None and packed_count == 1 and not multiple
        entry = cache.get(pointer)
        metadata, estimated = None, None
        if entry is not None:
            if (not isinstance(entry, (tuple, list)) or len(entry) != 7 or len(entry[1]) != 2
                    or any(type(value) is not int or value < 0 for value in entry[1])
                    or type(entry[2]) is not int or not 1 <= entry[2] <= 4 or type(entry[3]) is not bool):
                raise RuntimeError("Existing native image-cache metadata has unsupported shape")
            metadata = dict(packed_sha256=entry[0], dimensions=list(entry[1]), channels=entry[2],
                            is_float=entry[3], colorspace=entry[4], alpha_mode=entry[5], use_view_as_render=entry[6])
            estimated = entry[1][0]*entry[1][1]*entry[2]*(4 if entry[3] else 1)
        identity = dict(pointer=pointer, name=image.name, source=source, image_type=image.type, filepath=image.filepath,
                        colorspace=image.colorspace_settings.name, alpha_mode=image.alpha_mode,
                        use_view_as_render=bool(image.use_view_as_render), packed=packed is not None,
                        packed_count=packed_count, packed_bytes=int(packed.size) if packed is not None else 0,
                        dirty=dirty, multiple_views=multiple)
        return dict(identity, has_data=loaded, eligible_static=static and not dirty,
                    cache_metadata=metadata, estimated_cached_buffer_bytes=estimated)

    def _inventory(self):
        self._check_main()
        images, cache = self.images(), self.keys()
        if len(images) > MAX_IMAGES or not isinstance(cache, dict):
            raise RuntimeError("Bounded image collection and native cache dictionary required")
        rows = [self._metadata(image, cache) for image in images]
        if len({row["pointer"] for row in rows}) != len(rows):
            raise RuntimeError("Duplicate image RNA identity")
        return rows

    def capture(self, label, *, evict=False):
        if type(evict) is not bool or not isinstance(label, str) or len(label) > 160:
            raise ValueError("Explicit bounded inventory label and eviction policy required")
        began = time.monotonic()
        rows = self._inventory()
        inventoried = time.monotonic()
        protected, bindings, unknown, graph_inventory = self._protected()
        eligible = [row for row in rows if row["has_data"] and row["eligible_static"]
                    and row["pointer"] not in protected]
        selected = time.monotonic()
        released = []
        if evict and not unknown:
            by_pointer = {int(image.as_pointer()): image for image in self.images()}
            for row in eligible:
                image = by_pointer[row["pointer"]]
                current = self._metadata(image, self.keys())
                if not current["has_data"] or not current["eligible_static"]:
                    raise RuntimeError("Image eligibility changed before buffer release")
                image.buffers_free()
                after = self._metadata(image, self.keys())
                protected_fields = set(row)-{"has_data", "estimated_cached_buffer_bytes", "cache_metadata"}
                if any(row[key] != after[key] for key in protected_fields):
                    raise RuntimeError("Buffer release changed source image identity/interpretation")
                if not after["has_data"]:
                    released.append(row["pointer"])
        released_at = time.monotonic()
        after_rows = self._inventory() if evict and not unknown else rows
        after_protected, after_bindings, after_unknown, _ = self._protected()
        if protected != after_protected or bindings != after_bindings or unknown != after_unknown:
            raise RuntimeError("Buffer release changed active shader image bindings")
        self._check_main()
        sizes = [row["estimated_cached_buffer_bytes"] for row in eligible
                 if row["estimated_cached_buffer_bytes"] is not None]
        loaded = [row for row in rows if row["has_data"]]
        return dict(schema="cat-inactive-image-residency/1", label=label, policy="inactive" if evict else "observe",
            summary=dict(image_count=len(rows), loaded_count=len(loaded),
                loaded_known_cached_bytes=sum(row["estimated_cached_buffer_bytes"] or 0 for row in loaded),
                loaded_unknown_size_count=sum(row["estimated_cached_buffer_bytes"] is None for row in loaded),
                eligible_count=len(eligible), eligible_known_cached_bytes=sum(sizes),
                eligible_known_min_image_bytes=min(sizes) if sizes else None,
                eligible_known_max_image_bytes=max(sizes) if sizes else None,
                protected_count=len(protected), released_count=len(released),
                remaining_loaded_count=sum(row["has_data"] for row in after_rows),
                skipped_unknown_graph=bool(unknown)),
            timings=dict(inventory_seconds=inventoried-began, eligibility_seconds=selected-inventoried,
                         release_seconds=released_at-selected, total_seconds=time.monotonic()-began),
            images=rows, protected_image_ids=sorted(protected), released_image_ids=released, unknown_graphs=unknown,
            graph_inventory=graph_inventory,
            limits=["Cached dimensions/storage are estimates, not actual allocator/GPU byte accounting",
                    "buffers_free releases Blender GPU textures too; pixel/time/resource proof remains required"])

    def _fingerprint(self):
        rows = self._inventory()
        packed, hashed_bytes = {}, 0
        # QA only: once before/after the complete experiment, never in capture().
        by_pointer = {int(image.as_pointer()): image for image in self.images()}
        for row in rows:
            if row["packed_count"]:
                image = by_pointer[row["pointer"]]
                payloads = []
                for index, packed_entry in enumerate(image.packed_files):
                    value = packed_entry.packed_file
                    if value is None or value.size > 256*1024*1024:
                        raise RuntimeError("One QA packed payload exceeds bounded hashing allocation or is absent")
                    data = value.data
                    hashed_bytes += len(data)
                    if hashed_bytes > 8*1024**3:
                        raise RuntimeError("QA packed payload inventory exceeds finite byte bound")
                    payloads.append(dict(index=index, filepath=packed_entry.filepath, view=packed_entry.view,
                                         tile_number=packed_entry.tile_number, bytes=len(data),
                                         sha256=hashlib.sha256(data).hexdigest()))
                    del data
                identity = {key: row[key] for key in ("pointer", "name", "source", "image_type", "filepath", "colorspace",
                    "alpha_mode", "use_view_as_render", "packed_count", "packed_bytes", "dirty", "multiple_views")}
                identity["packed_payloads"] = payloads
                packed[row["pointer"]] = identity
        _, bindings, unknown, graph_inventory = self._protected(all_materials=True)
        return dict(image_ids={row["pointer"] for row in rows}, packed=packed, bindings=bindings,
                    image_kinds={row["pointer"]: (row["source"], row["image_type"], row["packed"])
                                 for row in rows}, unknown=unknown, hashed_bytes=hashed_bytes,
                    graph_inventory=graph_inventory)

    def begin_bookend(self):
        if self._bookend is not None:
            raise RuntimeError("Image QA bookend already started")
        began = time.monotonic()
        self._bookend = self._fingerprint()
        return dict(initial_image_count=len(self._bookend["image_ids"]), packed_image_count=len(self._bookend["packed"]),
                    node_binding_trees=len(self._bookend["bindings"]), unknown_graphs=self._bookend["unknown"],
                    graph_inventory=self._bookend["graph_inventory"],
                    packed_payload_bytes_hashed=self._bookend["hashed_bytes"], seconds=time.monotonic()-began,
                    scope="Once-per-experiment QA; not per-render policy timing")

    def finish_bookend(self):
        if self._bookend is None:
            raise RuntimeError("Image QA bookend was not started")
        began = time.monotonic()
        self.last_report = None
        try:
            after, before = self._fingerprint(), self._bookend
        except BaseException as error:
            self.last_report = dict(preserved=False, fingerprint_complete=False,
                diagnostics=dict(complete=False, exception_type=type(error).__name__,
                    error=_small(repr(error))),
                scope='Fingerprint incomplete; original exception re-raised, preservation not established')
            raise
        missing = before["image_ids"]-after["image_ids"]
        packed_equal = before["packed"] == after["packed"]
        binding_missing = [key for key in before["bindings"] if key not in after["bindings"]]
        binding_changed = [key for key, value in before["bindings"].items()
                           if key in after["bindings"] and after["bindings"][key] != value]
        bindings_equal = not binding_missing and not binding_changed
        complete = not before["unknown"] and not after["unknown"]
        added = after["image_ids"]-before["image_ids"]
        renderer = {key for key in added if after["image_kinds"][key] in
                    (("VIEWER", "RENDER_RESULT", False), ("VIEWER", "COMPOSITING", False))}
        unexpected = added-renderer
        report = dict(preserved=not missing and not unexpected and packed_equal and bindings_equal and complete,
                    missing_initial_image_ids=sorted(missing), packed_images_and_bytes_equal=packed_equal,
                    initial_node_image_bindings_equal=bindings_equal, node_binding_inventory_complete=complete,
                    node_binding_trees_before=len(before["bindings"]), node_binding_trees_after=len(after["bindings"]),
                    unknown_graphs_before=before["unknown"], unknown_graphs_after=after["unknown"],
                    graph_inventory_before=before["graph_inventory"], graph_inventory_after=after["graph_inventory"],
                    initial_node_binding_missing_count=len(binding_missing),
                    initial_node_binding_changed_count=len(binding_changed),
                    initial_node_binding_missing_tree_ids=sorted(binding_missing)[:16],
                    initial_node_binding_changed_tree_ids=sorted(binding_changed)[:16],
                    added_renderer_image_ids=sorted(renderer), unexpected_new_image_ids=sorted(unexpected),
                    packed_payload_bytes_hashed=after["hashed_bytes"], seconds=None,
                    scope="Once-per-experiment QA; new nonpacked renderer IDs allowed, initial image IDs preserved")
        try:
            report['diagnostics'] = _bookend_changes(before, after, missing=missing, unexpected=unexpected,
                binding_missing=binding_missing, binding_changed=binding_changed)
        except Exception as error:
            report['diagnostics'] = dict(complete=False, exception_type=type(error).__name__, error=_small(repr(error)))
        report['seconds'] = time.monotonic()-began
        report['fingerprint_complete'] = True
        self.last_report = report
        return report
