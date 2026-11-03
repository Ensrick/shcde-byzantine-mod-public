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


def _tree_walk(roots):
    """Conservative recursive shader image references; unknown means no sweep."""
    stack, seen, images, bindings, errors, nodes = list(roots), set(), set(), {}, [], 0
    while stack:
        tree = stack.pop()
        if tree is None:
            errors.append("Missing active shader tree")
            continue
        try:
            key = int(tree.as_pointer())
            if key in seen:
                continue
            if len(seen) >= MAX_TREES:
                raise RuntimeError("Shader tree inventory exceeds bounded capacity")
            seen.add(key)
            values = []
            for node in tree.nodes:
                nodes += 1
                if nodes > MAX_NODES:
                    raise RuntimeError("Shader node inventory exceeds bounded capacity")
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
            if nodes > MAX_NODES or len(seen) >= MAX_TREES:
                break
    return images, bindings, errors[:100]


class ImageResidency:
    def __init__(self, images_getter, cache_keys_getter, scene_getter, *, materials_getter=None,
                 main_identity=None):
        if not all(callable(value) for value in (images_getter, cache_keys_getter, scene_getter)):
            raise TypeError("Current image/cache/scene resolvers required")
        self.images, self.keys, self.scene = images_getter, cache_keys_getter, scene_getter
        self.materials = materials_getter
        self.main_identity = main_identity or (lambda: None)
        self.main = self.main_identity()
        self._bookend = None

    def _check_main(self):
        if self.main_identity() != self.main:
            raise RuntimeError("Image residency cannot cross a replaced Blender Main")

    def _roots(self, *, all_materials=False):
        roots, errors, root_ids = [], [], set()
        def append(tree):
            key = int(tree.as_pointer()) if tree is not None else None
            if key not in root_ids:
                if len(root_ids) >= MAX_TREES:
                    raise RuntimeError("Shader root inventory exceeds bounded capacity")
                root_ids.add(key)
                roots.append(tree)
        scene = self.scene()
        try:
            if len(scene.objects) > 50000:
                raise RuntimeError("Scene object inventory exceeds bounded capacity")
            if all_materials and self.materials is not None:
                materials = self.materials()
                if len(materials) > 20000:
                    raise RuntimeError("Material inventory exceeds bounded capacity")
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
        return roots, errors

    def _protected(self, *, all_materials=False):
        roots, errors = self._roots(all_materials=all_materials)
        images, bindings, unknown = _tree_walk(roots)
        return images, bindings, errors+unknown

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
        protected, bindings, unknown = self._protected()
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
        after_protected, after_bindings, after_unknown = self._protected()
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
        _, bindings, unknown = self._protected(all_materials=True)
        return dict(image_ids={row["pointer"] for row in rows}, packed=packed, bindings=bindings,
                    image_kinds={row["pointer"]: (row["source"], row["image_type"], row["packed"])
                                 for row in rows}, unknown=unknown, hashed_bytes=hashed_bytes)

    def begin_bookend(self):
        if self._bookend is not None:
            raise RuntimeError("Image QA bookend already started")
        began = time.monotonic()
        self._bookend = self._fingerprint()
        return dict(initial_image_count=len(self._bookend["image_ids"]), packed_image_count=len(self._bookend["packed"]),
                    node_binding_trees=len(self._bookend["bindings"]), unknown_graphs=self._bookend["unknown"],
                    packed_payload_bytes_hashed=self._bookend["hashed_bytes"], seconds=time.monotonic()-began,
                    scope="Once-per-experiment QA; not per-render policy timing")

    def finish_bookend(self):
        if self._bookend is None:
            raise RuntimeError("Image QA bookend was not started")
        began = time.monotonic()
        after, before = self._fingerprint(), self._bookend
        missing = before["image_ids"]-after["image_ids"]
        packed_equal = before["packed"] == after["packed"]
        bindings_equal = all(after["bindings"].get(key) == value for key, value in before["bindings"].items())
        complete = not before["unknown"] and not after["unknown"]
        added = after["image_ids"]-before["image_ids"]
        renderer = {key for key in added if after["image_kinds"][key] in
                    (("VIEWER", "RENDER_RESULT", False), ("VIEWER", "COMPOSITING", False))}
        unexpected = added-renderer
        return dict(preserved=not missing and not unexpected and packed_equal and bindings_equal and complete,
                    missing_initial_image_ids=sorted(missing), packed_images_and_bytes_equal=packed_equal,
                    initial_node_image_bindings_equal=bindings_equal, node_binding_inventory_complete=complete,
                    added_renderer_image_ids=sorted(renderer), unexpected_new_image_ids=sorted(unexpected),
                    packed_payload_bytes_hashed=after["hashed_bytes"], seconds=time.monotonic()-began,
                    scope="Once-per-experiment QA; new nonpacked renderer IDs allowed, initial image IDs preserved")
