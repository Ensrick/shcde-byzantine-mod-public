"""Exact dependency keys for the compact snapshot's sealed, single cold pose.

Execution provenance and old immutable checkpoints remain separate. A future
pose-channel adapter must supply a new complete witness; this adapter refuses
to reuse its cold geometry after a pose transition. It never renders or caches
an alleged fresh-unit qualification.
"""
import copy
import hashlib
import importlib
import json
from pathlib import Path

SCHEMA = "cat-component-packet-key/1"
PREFIX = "CAT_Native_Coord_"
MAX_KEY_BYTES = 2*2**20
RECEIPT_SOURCES = {
    "frozen_pose": "a2d9b08fd205c25cc1efc581033217eee558f83e343068f8fe48b81772e318dc",
    "frozen_shader_fields": "fea06b8cf2291fff17a56f31faad6ebebdae8096ee2904db93910ae2852a3027",
    "variant_materials": "bdb6dcfe2c569bcbe680c04bc1a133f712b15a594fb7a0426b603d939bb5d416",
    "cycles_callback_probe": "b10d4b73b877c6120b3a14476cc182e0cd7c3ad22daf720fb993a5542600e219"}


def need(value, message):
    if not value: raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def valid_sha(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def sealed(value, field):
    value = copy.deepcopy(value)
    expected = value.pop(field)
    need(valid_sha(expected) and digest(value) == expected, "Compact cache input seal differs")
    value[field] = expected
    return value


def _plain_matrix(matrix):
    return [[float(value) for value in row] for row in matrix]


def complete_shape(value, template):
    """Require every native field at the actual-film adapter boundary."""
    if type(template) is dict:
        return type(value) is dict and set(value) == set(template) and all(
            complete_shape(value[key], child) for key, child in template.items())
    if type(template) in (list, tuple):
        return type(value) in (list, tuple) and len(value) == len(template) and all(
            complete_shape(a, b) for a, b in zip(value, template))
    return type(value) is type(template)


def compositor_shape(value, template):
    if complete_shape(value, template): return True
    # The maintained pool's _field_layout removes only unused raw Depth/z.
    # Admit that one explicit layout, still hashing the unmodified actual row.
    projected = copy.deepcopy(template)
    routes = [link for link in projected["links"] if link[1] == "Depth" and link[3] == "z"]
    if len(routes) != 1: return False
    route = routes[0]
    outputs = [node for node in projected["nodes"] if node["name"] == route[2]
        and node["type"] == "OUTPUT_FILE" and node["format"]["color_mode"] == "BW"]
    if len(outputs) != 1 or [slot["path"] for slot in outputs[0]["slots"]] != ["z", "zaid", "team", "weight"]:
        return False
    outputs[0]["slots"] = outputs[0]["slots"][1:]
    projected["links"].remove(route)
    return value["links"] == projected["links"] and complete_shape(value, projected)


def packet_key(kind, dependencies):
    need(kind in ("color", "shadow"), "Explicit native packet kind required")
    value = dict(schema=SCHEMA, kind=kind, dependencies=copy.deepcopy(dependencies))
    need(len(canonical(value)) <= MAX_KEY_BYTES, "Packet key exceeds2MiB")
    return dict(value, sha256=digest(value))


def receipt_source_pins():
    """Pin only the maintained receipt producers, not all project sources."""
    pins = {}
    for name, expected in RECEIPT_SOURCES.items():
        path = Path(__file__).resolve().with_name(name+".py")
        hashed = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(65536), b""): hashed.update(block)
        need(hashed.hexdigest() == expected, "Maintained native receipt source differs: "+name)
        pins[name] = dict(path=path, sha256=expected)
    return pins


def _receipt_runtime():
    pins = receipt_source_pins()
    modules = {name: importlib.import_module(name) for name in pins}
    need(all(Path(module.__file__).resolve() == pins[name]["path"] for name, module in modules.items()),
        "Native receipt module came from another source path")
    native = modules["frozen_pose"]
    need(all(callable(getattr(native, name, None)) and
        Path(getattr(native, name).__code__.co_filename).resolve() == pins["frozen_pose"]["path"]
        for name in ("_policy", "_object_state", "scalars", "_tree", "_data_state", "primitive"))
        and native.pointer is modules["cycles_callback_probe"].pointer,
        "Maintained native receipt callable binding changed")
    return native


def actual_render_state(snapshot):
    """Read full dynamic film inputs after START, without scanning mesh data.

    Reuses the pinned native receipt functions. No renderer, matrix, shading or
    projection math is implemented here; the returned fields are direct native
    observations at the caller's actual active-batch boundary.
    """
    need(snapshot.loaded and not snapshot.closed, "Loaded owned snapshot required for actual film fields")
    native = _receipt_runtime()
    s, np = snapshot.s, snapshot.np
    camera = s.camera
    # Pools clone the two source roots for every context. Observe ALL working
    # carriers, including currently hidden ones, in actual Scene order.
    lights = [ob for ob in s.objects if ob.type == "LIGHT"]
    need(camera is snapshot.cam.cam and len(snapshot.source_lights) == 2 and 2 <= len(lights) <= 66
        and len(set(map(native.pointer, lights))) == len(lights)
        and set(map(native.pointer, snapshot.source_lights)) <= set(map(native.pointer, lights)),
        "Complete bounded working Scene light carriers required")
    aliases = {native.pointer(ob): ob.name for ob in s.objects}
    unqualified_coordinates = set()
    for row in snapshot.bundle.bindings["coordinates"]:
        key = row["attribute_name"][len(PREFIX):]
        original, working = snapshot.coordinates[key]
        aliases[native.pointer(original)] = row["prototype"]
        if native.primitive(original.matrix_world) == native.primitive(working.matrix_world):
            aliases[native.pointer(working)] = row["prototype"]
        else:
            unqualified_coordinates.add(native.pointer(working))
    roots = [s.world.node_tree] + [light.data.node_tree for light in lights]
    for tree in roots:
        for node in tree.nodes if tree else ():
            need(native.pointer(getattr(node, "object", None)) not in unqualified_coordinates,
                "Actual shader uses an unqualified rotated coordinate-carrier equivalence")
            image = getattr(node, "image", None)
            if image is not None: aliases[native.pointer(image)] = image.name
    def object_fields(ob):
        row = native._object_state(ob, np)
        row.update(data=ob.data.name if ob.data else None,
            slots=[(slot.link, slot.material.name if slot.material else None) for slot in ob.material_slots])
        if ob.data is not None:
            row["data_policy"] = native.scalars(ob.data)
            if hasattr(ob.data, "cycles"): row["data_cycles"] = native.scalars(ob.data.cycles)
            if ob.type == "CAMERA": row["dof"] = native.scalars(ob.data.dof)
            if getattr(ob.data, "node_tree", None): row["tree"] = native._tree(ob.data.node_tree, aliases)
        return row
    compositor = []
    for node in s.node_tree.nodes:
        row = dict(name=node.name, type=node.type, settings=native.scalars(node))
        if node.type == "R_LAYERS":
            need(node.scene is s and node.layer == s.view_layers[0].name, "Actual film compositor is not self-bound")
            row["scene"] = "self"
        if node.type == "OUTPUT_FILE":
            row["format"] = native.scalars(node.format)
            row["slots"] = [native.scalars(slot) for slot in node.file_slots]
        compositor.append(row)
    return dict(policy=native._policy(s), camera=object_fields(camera),
        lights=[object_fields(light) for light in lights], world=native._data_state(s.world, aliases),
        compositor=dict(nodes=compositor, links=sorted((link.from_node.name, link.from_socket.identifier,
            link.to_node.name, link.to_socket.identifier) for link in s.node_tree.links)))


class CompactPacketKeys:
    """Project actual CatalogueSnapshot inputs, verifying the full union once.

    Public boundary: snapshot is a loaded CatalogueSnapshot, with its verified
    bundle, read-only pre-facing arrays and unchanged source matrices. No name
    is written back: pointer-looking attribute names normalize ONLY in keys.
    """
    def __init__(self, snapshot):
        need(snapshot.loaded and not snapshot.closed and snapshot.verify().get("complete") is True
            and snapshot.input_proof().get("complete") is True, "Verified loaded compact snapshot required")
        self.snapshot = snapshot
        self.manifest = sealed(snapshot.bundle.manifest, "catalogue_sha256")
        self.bindings = sealed(snapshot.bundle.bindings, "sha256")
        self.frame = sealed(snapshot.bundle.frame, "frame_sha256")
        need(self.manifest["schema"] == "cat-frozen-catalogue-input/2"
            and self.bindings["schema"] == "cat-capture-catalogue-bindings/1"
            and self.frame["schema"] == "cat-capture-frame-reference/1"
            and self.bindings["catalogue_sha256"] == self.manifest["catalogue_sha256"],
            "Known sealed compact cache input schemas required")
        self.fields = self.manifest["fields"]
        self.logical = dict(self.bindings["logical_objects"])
        need(len(set(self.logical.values())) == len(self.logical), "Unique compact logical aliases required")
        self.reverse = {alias: name for name, alias in self.logical.items()}
        self.coords = {row["prototype"]: row for row in self.bindings["coordinates"]}
        self.attr = {row["attribute_name"]: "coordinate:"+row["symbol"] for row in self.coords.values()}
        need(len(self.coords) == len(self.bindings["coordinates"]) and len(self.attr) == len(self.coords)
            and len(set(self.attr.values())) == len(self.attr),
            "Unique stable shader-coordinate identities required")
        self.arrays = {(kind, name): value for kind in ("points", "triangles")
            for name, value in getattr(snapshot.bundle, kind).items()}
        self._check_pose()
        self.image_keys = {name: digest(self._image(row)) for name, row in self.fields["images"].items()}
        self.material_keys, self.material_coords = {}, {}
        for name, material in self.fields["materials"].items():
            used = set()
            self.material_keys[name] = digest(self._normal(material, used))
            self.material_coords[name] = used
        policy = copy.deepcopy(self.fields["policy"])
        need(type(snapshot.working_threads) is int and snapshot.working_threads in (1, 2),
            "Explicit actual compact working thread role required")
        policy["render"].update(threads=snapshot.working_threads, threads_mode="FIXED")
        policy["cycles"]["device"] = "GPU"  # Explicit qualified working role, not producer RAM.
        actual_policy = copy.deepcopy(policy)
        policy["render"].pop("filepath", None)  # Output location is not a pixel dependency.
        self.sampler = {key: policy["cycles"][source] for key, source in (
            ("samples", "samples"), ("seed", "seed"), ("animated_seed", "use_animated_seed"),
            ("adaptive", "use_adaptive_sampling"), ("denoise", "use_denoising"),
            ("filter_width", "filter_width"), ("pixel_filter_type", "pixel_filter_type"))}
        camera = copy.deepcopy(self.fields["objects"][self.fields["camera"]]); camera["data"] = "camera"
        lights = []
        for name, row in sorted(self.fields["objects"].items()):
            if row["type"] == "LIGHT":
                row = copy.deepcopy(row); row["data"] = "light:"+str(len(lights)); lights.append(row)
        self.render_template = dict(policy=actual_policy, camera=camera, lights=lights,
            world=self.fields["world"], compositor=self.fields["compositor"])
        used = set()
        self.shared = digest(dict(native=self.manifest["native"], policy=policy,
            camera=self._normal(camera, used), projection_camera=self.frame["camera"],
            lights=self._normal(lights, used), world=self._normal(self.fields["world"], used),
            compositor=self._normal(self._compositor(self.fields["compositor"]), used)))
        self.shared_coords = used
        self.contexts = {case: self._context(case) for case in self.manifest["cases"]}

    @staticmethod
    def _image(row):
        # Every supported image is a verified static packed FILE. Ownership and
        # its external filename do not affect those packed bytes/interpretation.
        row = copy.deepcopy(row)
        row.pop("name", None); row.pop("filepath", None); row.pop("fake", None)
        if type(row.get("packed_entry")) is dict: row["packed_entry"].pop("filepath", None)
        return row

    @staticmethod
    def _compositor(value):
        if type(value) is dict:
            return {key: CompactPacketKeys._compositor(child) for key, child in value.items()
                if key not in ("base_path", "filepath", "path")}
        if type(value) in (list, tuple): return [CompactPacketKeys._compositor(child) for child in value]
        return value

    def _normal(self, value, used):
        if type(value) is dict:
            if "pointer" in value:
                need(set(value) == {"pointer", "name", "source", "filepath", "colorspace", "alpha_mode",
                    "use_view_as_render", "dirty", "packed_sha256"}, "Unknown native image reference schema")
                name = value["name"]
                need(name in self.image_keys and value["pointer"] == name
                    and value["packed_sha256"] == self.fields["images"][name]["sha256"],
                    "Shader references an undeclared or inconsistent packed image")
                inline = {key: child for key, child in value.items() if key not in ("pointer", "name", "filepath")}
                return dict(image=self.image_keys[name], reference=inline)
            result = {}
            for key, child in value.items():
                if key == "coordinate_object" and child is not None:
                    need(child in self.coords, "Shader references an undeclared coordinate frame")
                    row = self.coords[child]; used.add(row["attribute_name"])
                    child = self.attr[row["attribute_name"]]
                normalized = self._normal(key, used)
                need(normalized not in result, "Native reference normalization would merge distinct fields")
                result[normalized] = self._normal(child, used)
            return result
        if type(value) in (list, tuple): return [self._normal(child, used) for child in value]
        if type(value) is str:
            if value.startswith(PREFIX):
                need(value in self.attr, "Unknown native coordinate namespace cannot be cached")
                used.add(value)
                return self.attr[value]
        return value

    def _check_pose(self):
        s, frame = self.snapshot, self.frame
        need(s.loaded and not s.closed and s.phase == frame["phase"] and s.source_frame == frame["source_frame"]
            and s.points is s.bundle.points and s.triangles is s.bundle.triangles,
            "Cold cache witness cannot survive an unbridged pose transition")
        need(all(getattr(s, kind).get(name) is value and not value.flags.writeable
            for (kind, name), value in self.arrays.items()), "Cold cache numeric ownership changed")
        need({name: _plain_matrix(value) for name, value in s.matrices.items()} == frame["matrices"],
            "Cold pre-facing source matrices changed")
        actual = {PREFIX+str(key): _plain_matrix(value) for key, value in s.coordinate_matrices.items()}
        need(actual == frame["coordinate_matrices"], "Cold shader-coordinate matrices changed")

    def _context(self, case):
        objects, coordinates = [], set(self.shared_coords)
        for binding in self.manifest["cases"][case]:
            alias = binding["object"]; name = self.reverse[alias]
            row = copy.deepcopy(self.fields["objects"][alias])
            mats = [self.material_keys[m] if m is not None else None for m in binding["materials"]]
            for m in binding["materials"]:
                if m is not None: coordinates.update(self.material_coords[m])
            row["data"] = "owned-mesh"  # Native datablock names are not shader inputs.
            row["slots"] = [["DATA", m] for m in mats]; row["data_materials"] = mats
            row["flags"].update(hide_render=False, visible_camera=binding["visible_camera"])
            objects.append(dict(native=digest(self._normal(row, coordinates)),
                pre_facing_matrix=self.frame["matrices"][name],
                points={k:v for k,v in self.frame["point_arrays"][name].items() if k != "key"},
                triangles={k:v for k,v in self.frame["triangle_arrays"][name].items() if k != "key"}))
        # Preserve native binding order as well as multiplicity: coincident
        # surfaces must not acquire an unproved geometry-order equivalence.
        # Remove only declared aliases; never strip suffixes or digits.
        return dict(shared=self.shared, objects=objects,
            coordinates={self.attr[key]: dict(matrix=self.frame["coordinate_matrices"][key],
                native=self._normal(self.fields["objects"][self._coordinate_alias(key)], set()))
                for key in sorted(coordinates)})

    def _coordinate_alias(self, attribute):
        rows = [alias for alias, row in self.coords.items() if row["attribute_name"] == attribute]
        need(len(rows) == 1, "One declared native coordinate root required")
        return rows[0]

    def color_batch(self, entries, *, film, renderer_semantics, encoder_semantics):
        """Entries must be the COMPLETE active native batch, preserving its order.

        Cross-context secondary isolation is unqualified. Every key therefore
        includes its whole active batch, not only its own primary component.
        """
        self._check_pose()
        need(type(entries) in (tuple, list) and 0 < len(entries) <= 74*8
            and valid_sha(renderer_semantics) and valid_sha(encoder_semantics),
            "Bounded complete batch and scoped rendering/encoder authorities required")
        need(type(film) is dict and set(film) == {"extent", "camera", "crop", "sampler", "render_state"}
            and len(film["extent"]) == 2 and all(type(v) is int and v > 0 for v in film["extent"])
            and type(film["camera"]) is dict and film["camera"]
            and type(film["crop"]) is dict and film["crop"]
            and film["sampler"] == self.sampler and self.sampler["samples"] == 64,
            "Exact actual film/camera/crop/sampler required")
        state = film["render_state"]
        need(type(state) is dict and set(state) == set(self.render_template)
            and all(complete_shape(state[key], self.render_template[key])
                for key in self.render_template if key not in ("lights", "compositor"))
            and compositor_shape(state["compositor"], self.render_template["compositor"])
            and type(state["lights"]) in (list, tuple) and 2 <= len(state["lights"]) <= 66
            and all(any(complete_shape(light, template) for template in self.render_template["lights"])
                for light in state["lights"])
            and all(state["policy"]["cycles"][source] == self.sampler[key] for key, source in (
                ("samples", "samples"), ("seed", "seed"), ("animated_seed", "use_animated_seed"),
                ("adaptive", "use_adaptive_sampling"), ("denoise", "use_denoising"),
                ("filter_width", "filter_width"), ("pixel_filter_type", "pixel_filter_type"))),
            "Complete actual camera/light/policy/compositor film fields required")
        # The native adapter supplies full dynamic receipts here. Exclude only
        # output locations after requiring the complete field inventory.
        film = copy.deepcopy(film)
        film["render_state"]["policy"]["render"].pop("filepath", None)
        film["render_state"]["camera"]["data"] = "camera"
        for index, light in enumerate(film["render_state"]["lights"]): light["data"] = "light:"+str(index)
        film["render_state"]["compositor"] = self._compositor(state["compositor"])
        used = set()
        film["render_state"] = self._normal(film["render_state"], used)
        need(used <= self.shared_coords, "Actual film added an undeclared shader-coordinate dependency")
        records, identities, slots = [], [], set()
        for entry in entries:
            need(type(entry) is dict and set(entry) == {"case", "facing", "placement", "view_axis_offset", "depth_offset", "slot"}
                and entry["case"] in self.bindings["color_case_order"] and type(entry["facing"]) is int
                and 0 <= entry["facing"] < 8 and type(entry["slot"]) is int and entry["slot"] >= 0
                and len(entry["placement"]) == 4 and all(type(v) is int and v >= 0 for v in entry["placement"])
                and entry["placement"][2] > 0 and entry["placement"][3] > 0
                and entry["placement"][0]+entry["placement"][2] <= film["extent"][0]
                and entry["placement"][1]+entry["placement"][3] <= film["extent"][1]
                and all(type(entry[key]) in (int, float) for key in ("view_axis_offset", "depth_offset")),
                "Complete actual native view placement required")
            identity = (entry["case"], entry["facing"])
            need(identity not in identities, "Repeated active native view")
            need(entry["slot"] not in slots, "Repeated active native slot")
            slots.add(entry["slot"])
            identities.append(identity)
            records.append(dict(view=entry, context=self.contexts[entry["case"]]))
        batch = digest(dict(views=records, film=film, renderer_semantics=renderer_semantics))
        return {identity: packet_key("color", dict(batch=batch, view=records[index]["view"],
            encoder_semantics=encoder_semantics)) for index, identity in enumerate(identities)}

    def shadow_key(self, stream, facing, *, encoder_semantics):
        self._check_pose()
        routes = self.bindings["shadow_output_routes"]
        need(stream in routes and type(facing) is int and 0 <= facing < 8 and valid_sha(encoder_semantics),
            "Known native shadow route/facing and raster/encoder authority required")
        case = routes[stream]
        names = [self.reverse[row["object"]] for row in self.manifest["cases"][case]
            if "Cataphract_Lance" not in self.reverse[row["object"]] and "Blood" not in self.reverse[row["object"]]]
        geometry = sorted([{kind: {k:v for k,v in self.frame[field][name].items() if k != "key"}
            for kind, field in (("points", "point_arrays"), ("triangles", "triangle_arrays"))}
            for name in names], key=canonical)
        cfg = self.bindings["native_source_config"]
        return packet_key("shadow", dict(geometry=geometry, facing=facing, projection=self.frame["camera"],
            canvas=cfg["canvas"], ground_z=cfg["ground_z"], shadow=cfg["shadow"],
            projector=self.bindings["shadow_projection"]["sha256"], encoder_semantics=encoder_semantics))

    def bookend(self):
        self._check_pose()
        need(self.snapshot.verify().get("complete") is True
            and self.snapshot.bundle.verify_files().get("complete") is True,
            "Compact cache action/input bookend failed")
        return dict(complete=True, source_inputs_exact=True, fresh_unit_qualified=False)
