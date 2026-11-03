"""Asset-free native frozen-pose writer/append API gate; never a renderer.

The source owner, builder and loader have separate lifetimes. All source IDs
must close back to factory Main before the library is appended in stage two.
Root launches the committed fixture; importing this file does not import bpy.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES = 2 * 1024**3
MAX_FILE_BYTES = 16 * 1024**2
MAX_DIFF_BYTES = 64 * 1024
MAX_TRACE_BYTES = 16 * 1024
MAX_RECEIPT_BYTES = 2 * 1024**2
MAX_TEXTURE_BYTES = 64 * 1024
SYNTHETIC_PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000004000000040806000000a9f19e7e"
    "0000002849444154789c63b8a32cf49f7fd5b3ff51776cfe3fdb27f99f019903926440e6802419903920490034"
    "35276dd2112b570000000049454e44ae426082")
SYNTHETIC_PNG_SHA = "42e251bcba536231929da33c90e8943e266d3be7c42dc37eacacb35cbd177b52"


def texture_file_state(path):
    need(path.is_file() and 0 < path.stat().st_size <= MAX_TEXTURE_BYTES, "Bounded synthetic PNG required")
    raw = path.read_bytes()
    need(len(raw) == len(SYNTHETIC_PNG) and hashlib.sha256(raw).hexdigest() == SYNTHETIC_PNG_SHA,
        "Synthetic PNG source bytes changed")
    return dict(file=path.name, bytes=len(raw), sha256=SYNTHETIC_PNG_SHA)


def create_source_texture(owner):
    """One fixed owned PNG and native packed FILE; never acquire decoded pixels."""
    from frozen_shader_fields import image_state
    path = owner.out / "SYNTHETIC_TEXTURE.png"
    with path.open("xb") as stream: stream.write(SYNTHETIC_PNG)
    owner.texture_path = path
    before = texture_file_state(path)
    image = owner.own("images", owner.bpy.data.images.load(str(path), check_existing=False))
    owner.texture_image = image
    image.name = "CAT_Frozen_Synthetic_Texture"
    need(image.source == "FILE" and image.type == "IMAGE" and image.library is None
         and not image.use_fake_user, "Native synthetic texture must be an owned FILE/typeIMAGE")
    image.pack()
    packed = image_state(image, bpy=owner.bpy)
    need(packed["bytes"] == before["bytes"] and packed["sha256"] == before["sha256"],
        "Native packed synthetic texture differs from original PNG bytes")
    need(texture_file_state(path) == before, "Packing changed synthetic PNG")
    return dict(file=before, image=packed)


def configure_source_image_metadata(source):
    """Opt-in metadata on the sole new fixture image, preserving packed bytes."""
    from frozen_shader_fields import image_state
    image = source.texture_image
    expected = primitive(source.synthetic_texture["image"])
    need(not source.image_metadata_enabled and not image.use_fake_user, "Synthetic metadata mode already enabled")
    source.image_metadata_enabled = True
    image.filepath_raw = "//SYNTHETIC_TEXTURE.png"
    image.use_fake_user = True
    expected.update(filepath="//SYNTHETIC_TEXTURE.png", fake=True)
    actual = image_state(image, bpy=source.bpy)
    need(actual == expected, "Synthetic image metadata configuration changed other fields")
    source.synthetic_texture["image"] = primitive(actual)
    return primitive(dict(complete=True, image=actual))


def release_source_image_metadata(source):
    """Release only the qualified new image fake user before old cleanup gates."""
    from frozen_shader_fields import image_state
    image = source.texture_image; p = image.as_pointer(); uid = int(image.session_uid)
    owned = [item for item in source.owned["images"] if item.as_pointer() == p]
    current = [item for item in source.bpy.data.images if item.as_pointer() == p]
    need(source.image_metadata_enabled and p not in source.before["images"]
        and len(owned) == len(current) == 1
        and int(owned[0].session_uid) == int(current[0].session_uid) == uid,
        "Synthetic metadata image is not the exact new owned Main image")
    borrow = image_borrow_state(source)
    before = image_state(image, bpy=source.bpy)
    need(before == source.synthetic_texture["image"] and before["fake"] is True
        and before["filepath"] == "//SYNTHETIC_TEXTURE.png"
        and before["bytes"] == len(SYNTHETIC_PNG) and before["sha256"] == SYNTHETIC_PNG_SHA,
        "Synthetic image metadata/payload changed before fake-user release")
    image.use_fake_user = False
    need(not image.use_fake_user and image.users == 2, "Synthetic fake-user release did not reach exact two users")
    expected = primitive(before); expected["fake"] = False
    after = image_state(image, bpy=source.bpy)
    need(after == expected, "Synthetic fake-user release changed image metadata/payload")
    return primitive(dict(complete=True, pointer=p, session_uid=uid, source_only_borrow=borrow,
        before=before, after=after, after_users=int(image.users)))


def source_color_sentinels(meshes, np):
    from frozen_shader_fields import color_attribute_bindings
    for mesh in meshes:
        colors = mesh.color_attributes
        need(len(colors) == 0, "Tiny source mesh must begin without color layers")
        for name, rgba in (("CAT_Fixture_Default", (.8, .12, .04, 1.)),
                           ("CAT_Fixture_Active", (.04, .2, .8, 1.))):
            layer = colors.new(name=name, type="FLOAT_COLOR", domain="CORNER")
            layer.data.foreach_set("color", np.tile(np.asarray(rgba, np.float32), (len(mesh.loops), 1)).ravel())
        colors.active_color_index = 1; colors.render_color_index = 0
        state = color_attribute_bindings(mesh)
        need(state["active_color_name"] == "CAT_Fixture_Active"
             and state["default_color_name"] == "CAT_Fixture_Default"
             and state["active_color_index"] == 1 and state["render_color_index"] == 0,
             "Tiny color layers must distinguish active from default render selector")


def source_shader_sentinels(tree, image, coordinate_mix):
    from frozen_shader_fields import node_fields
    vertex = tree.nodes.new("ShaderNodeVertexColor"); vertex.layer_name = ""
    ramp = tree.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = .125; ramp.color_ramp.elements[0].color = (.12, .3, .66, 1.)
    ramp.color_ramp.elements[1].position = .875; ramp.color_ramp.elements[1].color = (.9, .22, .05, 1.)
    ramp.color_ramp.elements.new(.625).color = (.2, .8, .35, 1.)
    texture = tree.nodes.new("ShaderNodeTexImage"); texture.image = image
    texture.interpolation = "Closest"
    texture.image_user.frame_duration = 9; texture.image_user.frame_start = 4
    texture.image_user.frame_offset = 3; texture.image_user.use_cyclic = True
    texture.image_user.tile = 1001
    need(node_fields(texture, tree=tree)["image_user"]["scalars"]["tile"] == 1001,
        "Typed synthetic ImageUser tile sentinel differs")
    paint = tree.nodes.new("ShaderNodeMixRGB"); paint.inputs[0].default_value = .375
    combine = tree.nodes.new("ShaderNodeMixRGB"); combine.blend_type = "MULTIPLY"
    combine.inputs[0].default_value = .5
    tree.links.new(vertex.outputs["Color"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], paint.inputs[1])
    tree.links.new(texture.outputs["Color"], paint.inputs[2])
    tree.links.new(coordinate_mix.outputs[0], combine.inputs[1])
    tree.links.new(paint.outputs[0], combine.inputs[2])
    tree.links.new(combine.outputs[0], tree.nodes.get("Principled BSDF").inputs["Base Color"])


def response_link_diagnostic(node, layer, expected):
    """Bound actual public socket identities before changing any link policy."""
    need(len(node.inputs) <= 32 and len(node.file_slots) <= 32 and len(layer.outputs) <= 64,
        "Tiny response socket diagnostic population exceeds bound")
    def identity(value):
        if value is None: return None
        native = getattr(value, "as_pointer", None)
        return dict(pointer=int(native()) if callable(native) else None,
            **{key:getattr(value, key, None) for key in ("name", "identifier", "bl_idname", "type")})
    result = dict(stage="tiny_response_link_guard", output=identity(node), layer=identity(layer),
        expected=[dict(lookup=key, socket=identity(layer.outputs.get(key))) for key in expected],
        inputs=[dict(socket=identity(socket), links=[dict(from_node=identity(link.from_node),
            from_socket=identity(link.from_socket)) for link in list(socket.links)[:4]],
            link_count=len(socket.links)) for socket in node.inputs],
        file_slots=[dict(path=slot.path, use_node_format=bool(slot.use_node_format)) for slot in node.file_slots],
        layer_outputs=[identity(socket) for socket in layer.outputs])
    raw = json.dumps(result, allow_nan=False).encode("utf-8")
    need(len(raw) <= MAX_DIFF_BYTES, "Tiny response socket diagnostic exceeds64KiB")
    return primitive(result)


def install_response_passes(source):
    """Optional native13-output recipe on solely fixture-owned synthetic data."""
    from types import SimpleNamespace
    from aov_probe import install_observations, PASSES, ALBEDO
    scene, bpy = source.scene, source.bpy
    render = scene.render
    need((render.resolution_x, render.resolution_y, render.resolution_percentage) == (32, 32, 100),
        "Tiny response film must remain exactly32x32")
    tree, view = scene.node_tree, scene.view_layers[0]
    layers = [node for node in tree.nodes if node.type == "R_LAYERS"]
    need(len(layers) == 1 and layers[0].scene is scene
        and not any(node.type == "OUTPUT_FILE" for node in tree.nodes), "One unmodified tiny render layer required")
    names = {"CAT_API_Z":"CAT_NATIVE_Z", "CAT_API_TEAM":"CAT_NATIVE_TEAM", "CAT_API_WEIGHT":"CAT_NATIVE_WEIGHT"}
    with bpy.context.temp_override(scene=scene, view_layer=view):
        for old, new in names.items():
            aov = view.aovs.get(old)
            need(aov is not None and view.aovs.get(new) is None, "Tiny native AOV aliases differ")
            aov.name = new
        for material in source.material_pair:
            writers = [node for node in material.node_tree.nodes if node.type == "OUTPUT_AOV"]
            need(len(writers) == 3 and {node.aov_name for node in writers} == set(names), "Tiny native AOV writers differ")
            for node in writers: node.aov_name = names[node.aov_name]
        view.use_pass_z = True
        view.update_render_passes(); bpy.context.view_layer.update()
        def output(mode, slots):
            node = tree.nodes.new("CompositorNodeOutputFile"); node.base_path = str(source.out)
            node.format.file_format, node.format.color_mode = "OPEN_EXR", mode
            node.format.color_depth, node.format.exr_codec = "32", "ZIP"
            node.file_slots.clear(); node.mute = False
            for name, socket in slots:
                need(layers[0].outputs.get(socket) is not None, "Tiny native output socket absent: " + socket)
                slot = node.file_slots.new(name)
                tree.links.new(layers[0].outputs[socket], node.inputs[slot.name])
            return node
        beauty = output("RGBA", (("rgba", "Image"),))
        native = output("BW", (("z", "Depth"), ("zaid", "CAT_NATIVE_Z"),
            ("team", "CAT_NATIVE_TEAM"), ("weight", "CAT_NATIVE_WEIGHT")))
        cap = SimpleNamespace(s=scene, scratch=source.out,
            materials={material.as_pointer():material for material in source.material_pair})
        observations, materials = install_observations(cap, bpy)
        need(set(materials) == {material.name for material in source.material_pair}
            and all(row["base_color_aov_supported"] is True for row in materials.values()),
            "Tiny response requires both actual Base Color AOV writers")
        expected = (("Image",), ("Depth", *names.values()),
            (*[value[1] for value in PASSES.values()], ALBEDO, "CAT_NATIVE_WEIGHT"))
        rows = []
        for node, mode, sockets in zip((beauty, native, observations), ("RGBA", "BW", "RGBA"), expected):
            need(not node.mute and (node.format.file_format, node.format.color_mode,
                node.format.color_depth, node.format.exr_codec) == ("OPEN_EXR", mode, "32", "ZIP"),
                "Tiny13-output native format differs")
            for slot in node.file_slots: slot.use_node_format = True
            valid = len(node.inputs) == len(sockets) and all(len(socket.links) == 1
                and socket.links[0].from_node.as_pointer() == layers[0].as_pointer()
                and socket.links[0].from_socket.as_pointer() == layers[0].outputs[key].as_pointer()
                for socket, key in zip(node.inputs, sockets))
            if not valid:
                error = RuntimeError("Tiny13-output link order differs")
                try: error.diagnostic = response_link_diagnostic(node, layers[0], sockets)
                except BaseException as observation:
                    error.diagnostic = dict(stage="tiny_response_link_guard", diagnostic_error=repr(observation)[:512])
                raise error
            actual = tuple(socket.links[0].from_socket.identifier for socket in node.inputs)
            rows.append(dict(name=node.name, color_mode=node.format.color_mode, sockets=list(actual)))
    render.use_border = render.use_crop_to_border = True
    render.border_min_x = render.border_min_y = 0.; render.border_max_x = render.border_max_y = 1.
    border = {name:getattr(render, name) for name in ("use_border", "use_crop_to_border", "border_min_x",
        "border_max_x", "border_min_y", "border_max_y")}
    return primitive(dict(complete=True, output_count=sum(len(row["sockets"]) for row in rows), outputs=rows,
        installer="aov_probe.install_observations", materials=materials,
        crop=dict(width=render.resolution_x, height=render.resolution_y,
            canvas=[render.resolution_x, render.resolution_y], origin=[0, 0], actual_native_border=border)))


def image_borrow_state(source, builder=None):
    """Qualify the fixture's exact source/copy texture references in native Main."""
    image = source.texture_image
    original = {int(mat.as_pointer()): mat for mat in source.material_pair}
    copied = {} if builder is None else builder.materials
    need(len(original) == 2, "Exact two source texture materials required")
    if builder is not None:
        need(set(copied) == set(original), "Copied texture material map differs")
        need(len({mat.as_pointer() for mat in copied.values()}) == 2, "Copied texture materials alias")
        need(all(builder.owner.owned["materials"].get(mat.as_pointer()) is mat
            and mat.as_pointer() not in original for mat in copied.values()), "Unknown copied texture material owner")
    def references(materials):
        rows = []
        for mat in materials:
            tree = mat.node_tree
            nodes = [node for node in tree.nodes if getattr(node, "image", None) is image]
            need(len(nodes) == 1 and nodes[0].type == "TEX_IMAGE"
                and nodes[0].id_data.as_pointer() == tree.as_pointer(), "Exact fixture texture node reference required")
            rows.append(dict(material=mat.as_pointer(), tree=tree.as_pointer(), node=nodes[0].as_pointer()))
        return sorted(rows, key=lambda row: row["material"])
    source_refs, copy_refs = references(original.values()), references(copied.values())
    need(all(len({row[key] for row in (*source_refs, *copy_refs)}) == len(source_refs) + len(copy_refs)
        for key in ("material", "tree", "node")), "Source/copied texture graph identities alias")
    incoming = source.bpy.data.user_map(subset={image}).get(image, set())
    need(len(incoming) <= 16, "Synthetic texture incoming-owner bound exceeded")
    owners = sorted((dict(pointer=item.as_pointer(), session_uid=int(item.session_uid),
        name=item.name, type=type(item).__name__) for item in incoming), key=lambda row: row["pointer"])
    result = dict(image=dict(pointer=image.as_pointer(), session_uid=int(image.session_uid), users=int(image.users),
        fake=bool(image.use_fake_user), extra=bool(image.use_extra_user), library=0 if image.library is None else image.library.as_pointer()),
        source_refs=source_refs, copy_refs=copy_refs, incoming=owners)
    expected_owners = {row["material"] for row in (*source_refs, *copy_refs)}
    mode = getattr(source, "image_metadata_enabled", False)
    need(type(mode) is bool, "Explicit synthetic image metadata mode required")
    if not (len(original) == len(source_refs) == 2 and len(copy_refs) == (0 if builder is None else 2)
            and {row["pointer"] for row in owners} == expected_owners
            and image.users == len(source_refs) + len(copy_refs) + int(mode)
            and bool(image.use_fake_user) == mode and not image.use_extra_user and image.library is None):
        error = RuntimeError("Synthetic image references do not match exact declared borrowers")
        error.diagnostic = primitive(dict(stage="synthetic_image_borrow", observed=result,
            expected_owner_pointers=sorted(expected_owners)))
        raise error
    return primitive(result)


def require_active_source(before, current, before_borrow, current_borrow):
    """Retain raw witnesses, accepting only the precisely accounted live lease."""
    need(not before_borrow["copy_refs"] and current_borrow["source_refs"] == before_borrow["source_refs"],
        "Original source texture references changed")
    initial_image, active_image = before_borrow["image"], current_borrow["image"]
    need({k:v for k,v in initial_image.items() if k != "users"}
        == {k:v for k,v in active_image.items() if k != "users"}, "Source texture identity/flags changed")
    base_owners = {row["pointer"]: row for row in before_borrow["incoming"]}
    active_owners = {row["pointer"]: row for row in current_borrow["incoming"]}
    need(all(active_owners.get(p) == row for p,row in base_owners.items()), "Original texture incoming owner changed")
    count = len(current_borrow["copy_refs"])
    need(active_image["users"] == initial_image["users"] + count, "Unexplained active texture user delta")
    expected = primitive(before)
    rows = expected["fields"]["images"]
    matches = [row for row in rows if row["pointer"] == initial_image["pointer"]]
    need(len(matches) == 1 and matches[0]["users"] == initial_image["users"], "Original texture witness identity differs")
    matches[0]["users"] += count
    need(current == expected, "Frozen build changed source fields beyond declared image borrowers")
    return dict(complete=True, raw_user_delta_retained=True, source_users=initial_image["users"],
        active_users=active_image["users"], exact_owned_texture_references=count,
        all_other_source_fields_exact=True)


def need(value, message):
    if not value:
        raise RuntimeError(message)


def primitive(value):
    raw = json.dumps(value, allow_nan=False)
    need(len(raw.encode("utf-8")) <= MAX_RECEIPT_BYTES, "Bounded frozen API receipt required")
    return json.loads(raw)


def publish(path, result):
    raw = json.dumps(primitive(result), indent=2) + "\n"
    need(len(raw.encode("utf-8")) <= MAX_RECEIPT_BYTES, "Bounded published frozen API receipt required")
    pending = path.with_suffix(".pending")
    pending.write_bytes(raw.encode("utf-8"))
    pending.replace(path)


def source_difference(before, after):
    """Shared bounded primitive comparator; no acceptance normalization."""
    from frozen_pose import source_difference as compare
    return compare(before, after)


def custom_group_state(source):
    """Read stored ID properties; NEVER access lazy .cycles RNA getters."""
    from frozen_pose import _custom_value
    targets = [(ob.data, "cycles") for ob in source.lights]
    targets += [(source.scene.world, "cycles"), (source.scene.world, "cycles_visibility")]
    need(len(targets) <= 10, "Bounded observer property population exceeded")
    incoming = source.bpy.data.user_map(subset={item for item, _ in targets})
    result = {}
    for item, name in targets:
        keys = tuple(item.keys())
        present = name in keys
        result[item.name + "." + name] = dict(pointer=item.as_pointer(), session_uid=int(item.session_uid),
            users=int(item.users), fake=bool(item.use_fake_user), extra=bool(item.use_extra_user),
            incoming=sorted((type(user).__name__, user.name, user.as_pointer())
                for user in incoming.get(item, ())), property_name=name, present=present,
            value=_custom_value(item[name], 0) if present else None)
    need(len(json.dumps(result, allow_nan=False).encode("utf-8")) <= MAX_DIFF_BYTES,
        "Bounded source property observation overflow")
    return primitive(result)


def bounded_traceback():
    raw = traceback.format_exc().encode("utf-8")
    return dict(text=raw[-MAX_TRACE_BYTES:].decode("utf-8", errors="ignore"),
        truncated=len(raw) > MAX_TRACE_BYTES, original_bytes=len(raw), maximum_bytes=MAX_TRACE_BYTES)


def cycles_registration(bpy, cycles):
    if cycles is None: return None  # Explicit source-only harness boundary.
    from cycles_callback_probe import registered_engine
    current = registered_engine(bpy, "CYCLES")
    return dict(registered=current is not None, official=current is cycles.CyclesRender,
        registry_class_id=id(current) if current is not None else 0,
        stock_class_id=id(cycles.CyclesRender), context_engine=bpy.context.scene.render.engine)


def native_state(bpy):
    from cycles_callback_probe import main_ids, source_state, context_state
    incoming = bpy.data.user_map()
    need(len(incoming) <= 4096, "Tiny fixture Main bound exceeded")
    return primitive(dict(fields=source_state(main_ids(bpy.data)), context=context_state(bpy),
        incoming={str(item.as_pointer()): dict(type=type(item).__name__, name=item.name,
            users=item.users, fake=bool(item.use_fake_user), extra=bool(getattr(item, "use_extra_user", False)),
            owners=sorted((type(user).__name__, user.as_pointer()) for user in users))
            for item, users in incoming.items()}))


def source_state(owner):
    from cycles_callback_probe import source_state as original
    from frozen_pose import _mesh, _policy, _data_state, _object_state, sequencer_contract
    from frozen_shader_fields import node_fields, color_attribute_bindings, image_state
    ids = {kind: {item.as_pointer(): item for item in values} for kind, values in owner.owned.items()}
    hidden = owner.hidden_material
    incoming = owner.bpy.data.user_map(subset={hidden}).get(hidden, set())
    return primitive(dict(fields=original(ids),
        raw_meshes={obj.name: _mesh(obj.data, owner.np) for obj in owner.mesh_objects},
        color_bindings={obj.name: color_attribute_bindings(obj.data) for obj in owner.mesh_objects},
        shader_storage={mat.name: {node.name: node_fields(node, tree=mat.node_tree)
            for node in mat.node_tree.nodes} for mat in owner.material_pair},
        texture=image_state(owner.texture_image), texture_file=texture_file_state(owner.texture_path),
        policy=_policy(owner.scene), sequencer=sequencer_contract(owner.scene),
        object_states={obj.name: _object_state(obj, owner.np)
            for obj in (*owner.mesh_objects, *owner.coordinates, owner.camera, *owner.lights)},
        camera=_data_state(owner.camera.data), world=_data_state(owner.scene.world),
        lights={obj.name: _data_state(obj.data) for obj in owner.lights},
        dormant_object_material=dict(construction=owner.hidden_construction,
            name=hidden.name, pointer=hidden.as_pointer(), users=hidden.users,
            incoming=sorted((type(item).__name__, item.name, item.as_pointer()) for item in incoming)),
        slots={obj.name: dict(data=[m.as_pointer() if m else 0 for m in obj.data.materials],
            effective=[(slot.link, slot.material.as_pointer() if slot.material else 0) for slot in obj.material_slots],
            auto_texspace=bool(obj.data.use_auto_texspace), texspace_location=list(obj.data.texspace_location),
            texspace_size=list(obj.data.texspace_size)) for obj in owner.mesh_objects},
        coordinates=[dict(material=mat.as_pointer(), tree=mat.node_tree.as_pointer(), node=node.as_pointer(),
            object=node.object.as_pointer() if node.object else 0) for mat, node in owner.coordinate_nodes]))


def bindings(scene):
    rows = {}
    for obj in scene.objects:
        if obj.type == "MESH":
            rows[obj.name] = dict(object=obj.as_pointer(), mesh=obj.data.as_pointer(),
                slots=[(slot.link, slot.material.as_pointer() if slot.material else 0) for slot in obj.material_slots],
                visible_camera=bool(obj.visible_camera), hide_render=bool(obj.hide_render))
    need(len(rows) == 2, "Exact two-mesh frozen API coverage required")
    return primitive(rows)


def require_disjoint_visibility(state_a, state_b, cases):
    """Validate the declared native case masks independently of slot history."""
    membership = {key:{row["object"] for row in cases[key]} for key in ("A", "B")}
    union = membership["A"] | membership["B"]
    need(len(membership["A"]) == len(membership["B"]) == 1 and len(union) == 2,
        "Exact one-object disjoint native cases required")
    for key, state in (("A", state_a), ("B", state_b)):
        need(set(state) == union and {name for name,row in state.items() if not row["hide_render"]} == membership[key]
            and all(row["visible_camera"] == (name in membership[key]) for name,row in state.items()),
            "Disjoint native visibility/camera bindings differ from declared case")
    return dict(complete=True, visible_objects={key:sorted(names) for key,names in membership.items()})


def self_layer(scene):
    nodes = [node for node in scene.node_tree.nodes if node.type == "R_LAYERS"]
    need(len(scene.view_layers) == len(nodes) == 1 and scene.node_tree.is_embedded_data
         and nodes[0].scene is scene and nodes[0].layer == scene.view_layers[0].name,
         "Owned frozen compositor must reference its own exact scene/view layer")
    return dict(scene=scene.as_pointer(), collection=scene.collection.as_pointer(),
        tree=scene.node_tree.as_pointer(), render_layer=nodes[0].as_pointer(), source_scene=nodes[0].scene.as_pointer())


def create_source_sequencer(scene):
    """Construct the observed saved-source condition on the sole fixture Scene."""
    from frozen_pose import sequencer_contract
    need(scene.sequence_editor is None, "Tiny source editor must begin absent")
    scene.render.use_sequencer = False
    editor = scene.sequence_editor_create()
    state = sequencer_contract(scene)
    need(editor is not None and int(editor.as_pointer()) == state["pointer"] and state["present"] and state["strip_count"] == 0
         and not state["use_sequencer"] and state["admissible"], "Tiny source editor must be empty and disabled")
    return state


def source_owner(bpy, np, cycles, out, *, response_passes=False, image_metadata=False):
    from eevee_api_probe import EeveeAPIFixture
    from cycles_callback_probe import Fixture
    from cycles_readback_probe import ReadbackFixture

    class Source(EeveeAPIFixture):
        def __init__(self):
            super().__init__(bpy, np, cycles, out)
            self.coordinate_nodes = []
            self.image_metadata_enabled = False

        def build(self):
            Fixture.build(self)  # Actual existing tiny source builder, no render/run.
            self.sequencer_construction = create_source_sequencer(self.scene)
            self.camera.location = (1.25, 0., 3.)
            self.camera.data.ortho_scale = 6.
            self.mesh_objects = [obj for obj in self.owned["objects"] if obj.type == "MESH"]
            first = self.mesh_objects[0]
            first.name = "CAT_Frozen_Source_DATA"
            first.data.use_auto_texspace = False
            first.data.texspace_location = (.125, .25, .5)
            first.data.texspace_size = (.75, 1.25, 2.)
            coord = self.own("objects", bpy.data.objects.new("CAT_Frozen_Source_Coord", None))
            self.scene.collection.objects.link(coord)
            coord.location = (.13, .27, .41)
            coord.rotation_euler = (.1, .2, .3)
            self.coordinates = (coord,)
            mesh = self.own("meshes", first.data.copy())
            mesh.name = "CAT_Frozen_Source_OBJECT_Mesh"
            mesh.use_auto_texspace = True
            second = self.own("objects", bpy.data.objects.new("CAT_Frozen_Source_OBJECT", mesh))
            self.scene.collection.objects.link(second)
            second.location.x = 2.5
            material = self.own("materials", self.material.copy())
            material.name = "CAT_Frozen_Source_Override"
            second.material_slots[0].link = "OBJECT"
            second.material_slots[0].material = material
            self.material_pair = (self.material, material)
            # Construct the exact inactive pointer deliberately, before either
            # active material acquires coordinate references. Source witnesses
            # never flip this protected slot merely to inspect dormant data.
            hidden = self.own("materials", self.material.copy())
            hidden.name = "CAT_Frozen_Source_Dormant"
            first.material_slots[0].link = "OBJECT"
            first.material_slots[0].material = hidden
            first.material_slots[0].link = "DATA"
            need(first.data.materials[0] is self.material and first.material_slots[0].material is self.material,
                 "Deliberate dormant source slot changed its DATA/effective binding")
            self.hidden_material = hidden
            self.hidden_construction = dict(object=first.name, object_pointer=first.as_pointer(), slot=0,
                hidden_material=hidden.name, hidden_pointer=hidden.as_pointer(), link="DATA",
                data_material=self.material.name, effective_material=self.material.name)
            self.synthetic_texture = create_source_texture(self)
            if image_metadata: self.image_metadata_construction = configure_source_image_metadata(self)
            source_color_sentinels((first.data, second.data), self.np)
            for index, mat in enumerate(self.material_pair):
                tree = mat.node_tree
                coordinate = tree.nodes.new("ShaderNodeTexCoord")
                self.coordinate_nodes.append((mat, coordinate))
                coordinate.object = coord
                mix = tree.nodes.new("ShaderNodeMixRGB")
                mix.blend_type = "MIX"; mix.inputs[0].default_value = .25 + index * .5
                tree.links.new(coordinate.outputs["Generated"], mix.inputs[1])
                tree.links.new(coordinate.outputs["Object"], mix.inputs[2])
                tree.links.new(mix.outputs[0], tree.nodes.get("Principled BSDF").inputs["Base Color"])
                source_shader_sentinels(tree, self.texture_image, mix)
            self.mesh_objects = (first, second)
            self.scene.use_nodes = True; self.scene.render.use_compositing = True
            self.scene.node_tree.nodes.clear()
            with bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
                self.render_layer = self.scene.node_tree.nodes.new("CompositorNodeRLayers")
                self.render_layer.scene = self.scene
                self.render_layer.layer = self.scene.view_layers[0].name
                bpy.context.view_layer.update()
            self_layer(self.scene)
            if response_passes: self.response_contract = install_response_passes(self)

        def close(self):
            metadata_release = release_source_image_metadata(self) if self.image_metadata_enabled else None
            if self.coordinate_nodes:
                # Native owner policy is unchanged. Only fixture-owned shader
                # references are released, after complete source/Main preflight.
                ReadbackFixture.pre_close_guard(self)
                owned = {mat.as_pointer() for mat in self.owned["materials"]}
                for mat, node in self.coordinate_nodes:
                    need(mat.as_pointer() in owned and node.id_data is mat.node_tree
                         and node.object is self.coordinates[0], "Unknown fixture coordinate reference")
                released = []
                for mat, node in self.coordinate_nodes:
                    released.append(dict(material=mat.as_pointer(), node=node.as_pointer(), object=node.object.as_pointer()))
                    node.object = None
                    need(node.object is None, "Fixture coordinate reference release failed")
                self.result["owned_coordinate_references_released"] = released
                self.coordinate_nodes.clear()
            super().close()  # Existing owned self-RLayers and extra-user policy.
            if metadata_release is not None:
                self.result["cleanup"]["synthetic_image_fake_user_release"] = metadata_release

    return Source()


def run_fixture(bpy, np, cycles, out, stage, *, api=None, make_source=None,
                factory_snapshot=None, input_snapshot=None, read_bindings=None, check_layer=None,
                response_passes=False, disjoint_cases=False, image_metadata=False):
    if api is None:
        import frozen_pose as api
    make_source = make_source or source_owner
    factory_snapshot = factory_snapshot or native_state
    input_snapshot = input_snapshot or source_state
    read_bindings = read_bindings or bindings
    check_layer = check_layer or self_layer
    out = Path(out)
    before = factory_snapshot(bpy)
    source = builder = loader = None
    texture_path = out / "SYNTHETIC_TEXTURE.png"
    result = dict(schema="cat-frozen-pose-api/1", complete=False, errors=[], cleanup_errors=[],
        source_assets_loaded=False, synthetic_fixture_image=True, render_attempts=0, quality_equivalence_verified=False, promoted=False,
        phase_order=[], disjoint_cases=disjoint_cases, image_metadata=image_metadata,
        source_version=dict(background=bpy.app.background, version=list(bpy.app.version),
            build_hash=bpy.app.build_hash.decode("ascii")))
    result["factory_before"] = primitive(before)
    result["cycles_registration_before_source"] = cycles_registration(bpy, cycles)

    def closed(value, name):
        receipt = value.close()
        # Existing source fixture reports its cleanup in result; new helper
        # scopes return explicit cleanup receipts.
        if receipt is None: receipt = value.result.get("cleanup", {})
        need(receipt.get("complete") is True and receipt.get("remaining_owned_ids", 0) == 0,
             name + " cleanup incomplete")
        result[name] = primitive(receipt)

    def milestone(label):
        # Keep lifecycle facts independently of the final full receipt. Do not
        # stringify native IDs or repair a contaminated producer receipt.
        keys = ("complete", "errors", "cleanup_errors", "phase_order", "render_attempts",
            "disjoint_cases", "declared_case_membership", "image_metadata",
            "source_main_before_own_cleanup_exact", "source_inputs_exact", "source_factory_exact",
            "loader_factory_exact", "final_factory_exact", "builder_cleanup", "source_cleanup", "loader_cleanup",
            "library", "failure_diagnostic", "factory_difference", "failure_traceback",
            "cycles_registration_before_source", "cycles_registration_before_loader", "cycles_registration_after_fixture")
        row = {key: result[key] for key in keys if key in result}
        names = result.get("write", {}).get("material_names", ())
        need(len(names) <= 512, "Bounded material-name diagnostic exceeded")
        row.update(schema="cat-frozen-api-milestone/1", label=label,
            receipt_material_name_types=[type(value).__name__ for value in names],
            receipt_material_names_are_strings=all(type(value) is str for value in names),
            quality_equivalence_verified=False, promoted=False)
        publish(out / "API_MILESTONE.json", row)

    try:
        stage("frozen_api.before_source")
        source_options = {}
        if response_passes: source_options["response_passes"] = True
        if image_metadata: source_options["image_metadata"] = True
        source = make_source(bpy, np, cycles, out, **source_options)
        source.build(); result["phase_order"].append("source_built")
        if response_passes:
            result["response_passes"] = primitive(source.response_contract)
            need(result["response_passes"]["complete"] and result["response_passes"]["output_count"] == 13,
                "Tiny response output preparation incomplete")
            result["crop"] = primitive(result["response_passes"]["crop"])
        result["synthetic_texture_file_before"] = texture_file_state(texture_path)
        result["source_sequencer_before"] = primitive(api.sequencer_contract(source.scene))
        result["source_image_borrow_before"] = image_borrow_state(source)
        source_sequencer = result["source_sequencer_before"]
        need(source_sequencer["present"] and source_sequencer["strip_count"] == 0
             and not source_sequencer["use_sequencer"] and source_sequencer["admissible"],
             "Tiny frozen source must exercise an empty disabled editor")
        source_main = factory_snapshot(bpy)
        observation = dict(groups=dict(before_first=custom_group_state(source)))
        result["source_observation"] = observation
        original = input_snapshot(source)
        result["source_inputs_before"] = primitive(original)
        observation["groups"]["after_first"] = custom_group_state(source)
        repeat = input_snapshot(source)
        observation["repeat_difference"] = source_difference(original, repeat)
        observation["repeat_witness_sha256"] = hashlib.sha256(
            json.dumps(repeat, sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()
        observation["groups"]["after_repeat"] = custom_group_state(source)
        repeat = None
        a, b = source.material_pair
        first, second = source.mesh_objects
        if disjoint_cases:
            cases = (api.FrozenCase("A", (api.FrozenBinding(first, (a,)),)),
                     api.FrozenCase("B", (api.FrozenBinding(second, (b,)),)))
            result["declared_case_membership"] = dict(A=[first.name], B=[second.name])
        else:
            cases = (api.FrozenCase("A", (api.FrozenBinding(first, (a,)), api.FrozenBinding(second, (b,)))),
                     api.FrozenCase("B", (api.FrozenBinding(first, (b,)), api.FrozenBinding(second, (a,)))))
            result["declared_case_membership"] = dict(A=[first.name, second.name], B=[first.name, second.name])
        spec = api.FrozenPoseSpec(source.scene, tuple(source.mesh_objects), cases,
            coordinates=tuple(source.coordinates), lights=tuple(source.lights), name="CAT_FrozenPose_API")
        builder = api.FrozenPoseBuilder(bpy, np, spec)
        result["build"] = primitive(builder.build())
        need(result["build"].get("complete") is True, "Frozen API build incomplete")
        dormant = [row for row in result["build"].get("canonicalization", ())
            if row.get("original_hidden_object_material") == source.hidden_material.name]
        need(len(dormant) == 1 and dormant[0].get("slot") == 0 and dormant[0].get("original_link") == "DATA"
             and dormant[0].get("original_data_material") == a.name
             and dormant[0].get("original_effective_material") == a.name
             and dormant[0].get("canonical_effective_material") == a.name,
             "Frozen copied-slot observation did not prove the known dormant source material")
        result["dormant_object_material_witness"] = dict(source=source.hidden_construction, copied_observation=dormant[0])
        result["scene_copy_identity"] = dict(source=check_layer(source.scene), frozen=check_layer(builder.scene))
        need(builder.scene is not source.scene and builder.scene.collection is not source.scene.collection
             and builder.scene.node_tree is not source.scene.node_tree, "Scene.copy embedded IDs alias source")
        result["sequencer_canonicalization"] = primitive(result["build"]["sequencer_canonicalization"])
        sequencer = result["sequencer_canonicalization"]
        result["source_sequencer_after_build"] = primitive(api.sequencer_contract(source.scene))
        result["copied_sequencer_after_build"] = primitive(api.sequencer_contract(builder.scene))
        need(sequencer["source_before"] == source_sequencer == sequencer["source_after"]
             == result["source_sequencer_after_build"] and sequencer["source_unchanged"] is True
             and sequencer["copied_before"]["present"] and sequencer["copied_before"]["strip_count"] == 0
             and not sequencer["copied_before"]["use_sequencer"]
             and sequencer["copied_before"]["pointer"] != source_sequencer["pointer"]
             and sequencer["copied_after"] == result["copied_sequencer_after_build"]
             and not result["copied_sequencer_after_build"]["present"],
             "Frozen editor copy/clear failed original-source identity or empty-copy contract")
        result["source_inputs_after_build"] = primitive(input_snapshot(source))
        result["source_image_borrow_after_build"] = image_borrow_state(source, builder)
        observation["groups"]["after_build"] = custom_group_state(source)
        observation["build_difference"] = source_difference(original, result["source_inputs_after_build"])
        result["source_active_build"] = require_active_source(original, result["source_inputs_after_build"],
            result["source_image_borrow_before"], result["source_image_borrow_after_build"])
        builder.activate("A"); state_a = read_bindings(builder.scene)
        result["builder_first_A_bindings"] = primitive(state_a)
        if not disjoint_cases:
            builder.activate("B"); state_b = read_bindings(builder.scene)
            builder.activate("A")
            need(state_a != state_b and read_bindings(builder.scene) == state_a, "Builder actual A/B/A binding transition failed")
        path = out / "FROZEN_API.blend"
        need(not path.exists(), "Preserve previous frozen API file")
        expected = primitive(builder.write(path)); result["write"] = expected
        need(path.is_file() and 0 < path.stat().st_size <= MAX_FILE_BYTES,
             "Bounded frozen API library was not written")
        result["library"] = dict(file=path.name, bytes=path.stat().st_size,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        need(expected.get("schema") == "cat-frozen-pose-input/1"
             and expected.get("file") == {key: result["library"][key] for key in ("bytes", "sha256")}
             and expected.get("scene_name") == builder.scene.name and expected.get("active_case") == "A"
             and set(expected.get("cases", {})) == set(expected.get("case_fields", {})) == {"A", "B"},
             "Frozen API native library receipt does not bind exact file/cases")
        result["source_inputs_after_write"] = primitive(input_snapshot(source))
        result["source_image_borrow_after_write"] = image_borrow_state(source, builder)
        result["source_active_write"] = require_active_source(original, result["source_inputs_after_write"],
            result["source_image_borrow_before"], result["source_image_borrow_after_write"])
        state_a = read_bindings(builder.scene)
        builder.activate("B"); state_b = read_bindings(builder.scene)
        need(api.scene_fields(bpy, np, builder.scene) == expected["case_fields"]["B"], "Builder B fields changed after write")
        result["builder_B_fields_exact"] = True
        builder.activate("A")
        if disjoint_cases:
            result["builder_postwrite_A_bindings"] = primitive(state_a)
            result["builder_postwrite_B_bindings"] = primitive(state_b)
            result["disjoint_visibility"] = require_disjoint_visibility(state_a, state_b, expected["cases"])
            need(state_a != state_b and read_bindings(builder.scene) == state_a,
                "Builder postwrite disjoint A/B/A binding transition failed")
        closed(builder, "builder_cleanup"); builder = None
        result["source_inputs_after_builder_cleanup"] = primitive(input_snapshot(source))
        result["source_image_borrow_after_cleanup"] = image_borrow_state(source)
        need(result["source_image_borrow_after_cleanup"] == result["source_image_borrow_before"],
            "Builder cleanup changed original image users or incoming references")
        need(result["source_inputs_after_builder_cleanup"] == original, "Builder cleanup changed source IDs/fields/users")
        need(factory_snapshot(bpy) == source_main, "Builder cleanup changed source Main/users/incoming/context")
        result["source_main_before_own_cleanup_exact"] = True
        result["source_inputs_exact"] = True
        closed(source, "source_cleanup"); source = None
        need(factory_snapshot(bpy) == before, "Source stage did not restore factory Main/users/context")
        result["source_factory_exact"] = True; result["phase_order"].append("source_closed_before_load")
        milestone("source_closed_before_load")
        result["cycles_registration_before_loader"] = cycles_registration(bpy, cycles)
        stage("frozen_api.before_clean_load")
        loader = api.FrozenPoseLoader(bpy, np, path, expected)
        scene = loader.load(); result["phase_order"].append("loaded_in_clean_factory")
        result["loaded_sequencer"] = primitive(api.sequencer_contract(scene))
        need(not result["loaded_sequencer"]["present"], "Frozen loaded Scene unexpectedly retains a sequencer editor")
        milestone("loader_loaded")
        result["loaded_self_layer"] = check_layer(scene)
        result["load_verification"] = primitive(loader.verify())
        need(result["load_verification"].get("complete") is True, "Frozen API loaded fields differ")
        loader.activate("A"); loaded_a = read_bindings(scene)
        loader.activate("B"); loaded_b = read_bindings(scene)
        result["B_load_verification"] = primitive(loader.verify())
        need(result["B_load_verification"].get("complete") is True, "Loaded B fields differ")
        loader.activate("A")
        need(loaded_a != loaded_b and read_bindings(scene) == loaded_a, "Loader actual A/B/A binding transition failed")
        result["final_load_verification"] = primitive(loader.verify())
        need(result["final_load_verification"].get("complete") is True, "Loaded final A fields differ")
        closed(loader, "loader_cleanup"); loader = None
        need(factory_snapshot(bpy) == before, "Loader stage did not restore factory Main/users/context")
        result["loader_factory_exact"] = True
        result["phase_order"].append("loader_closed")
    except BaseException as error:
        result["errors"].append(repr(error))
        result["failure_traceback"] = bounded_traceback()
        try: result["failure_diagnostic"] = primitive(getattr(error, "diagnostic", None))
        except BaseException as diagnostic: result["failure_observation_error"] = repr(diagnostic)
        try:
            if hasattr(error, "witness"):
                result["roundtrip_witness"] = primitive(error.witness)
        except BaseException as diagnostic:
            result["witness_observation_error"] = repr(diagnostic)
    finally:
        for name, value in (("loader_cleanup", loader), ("builder_cleanup", builder), ("source_cleanup", source)):
            if value is not None:
                try: closed(value, name)
                except BaseException as error: result["cleanup_errors"].append(name + ": " + repr(error))
        try:
            final_factory = factory_snapshot(bpy)
            result["factory_after"] = primitive(final_factory)
            result["factory_difference"] = source_difference(before, final_factory)
            result["cycles_registration_after_fixture"] = cycles_registration(bpy, cycles)
            result["final_factory_exact"] = final_factory == before
            need(result["final_factory_exact"], "Final factory Main/users/incoming/context differs")
        except BaseException as error:
            result["cleanup_errors"].append("factory: " + repr(error))
        created = getattr(source, "synthetic_texture", None) if source is not None else None
        creation_baseline = created.get("file") if isinstance(created, dict) else None
        if "synthetic_texture_file_before" in result or creation_baseline is not None or texture_path.exists():
            try:
                result["synthetic_texture_file_after"] = texture_file_state(texture_path)
                baseline = result.get("synthetic_texture_file_before")
                if baseline is None:
                    baseline = creation_baseline
                    if baseline is not None: result["synthetic_texture_creation_baseline"] = primitive(baseline)
                if baseline is not None:
                    need(result["synthetic_texture_file_after"] == baseline, "Synthetic PNG file bookend differs")
                result["synthetic_texture_bookend"] = dict(baseline_observed=baseline is not None,
                    unchanged_from_baseline=True if baseline is not None else None, declared_bytes_exact=True)
            except BaseException as error:
                result["cleanup_errors"].append("synthetic PNG: " + repr(error))
    result["complete"] = not result["errors"] and not result["cleanup_errors"] and result.get("loader_factory_exact") is True
    try: milestone("fixture_closed_before_serialization")
    except BaseException as error:
        result["errors"].append("milestone: " + repr(error)); result["complete"] = False
    return primitive(result)


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out"): parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--response-passes", action="store_true")
    parser.add_argument("--disjoint-cases", action="store_true")
    parser.add_argument("--image-metadata", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from material_probe import await_start
    from execution_inputs import ExecutionInputs
    extra = [HERE / name for name in ("frozen_pose_probe.py", "frozen_pose.py", "eevee_api_probe.py",
        "cycles_readback_probe.py", "cycles_callback_probe.py", "cycles_readback.py", "execution_inputs.py",
        "variant_field_probe.py", "variant_materials.py", "native_node_groups.py", "frozen_shader_fields.py")]
    if args.response_passes: extra += [HERE / name for name in ("aov_probe.py", "transfer.py")]
    pins = pin_sources(args.source_ref, paths=source_paths() + extra)
    execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Frozen API requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual frozen API Job differs from START")
    out = args.out.resolve(); work = (ROOT / "_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Owned frozen API output directory required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve previous frozen API evidence")
    import bpy
    import numpy as np
    import cycles
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
         "Pinned background Blender4.4.0/05377985c527 required")
    from cycles_readback import official_signature
    official = primitive(official_signature(bpy, cycles))
    stages = StageLog(out / "stages.jsonl", sample)
    try:
        result = run_fixture(bpy, np, cycles, out, stages, response_passes=args.response_passes,
            disjoint_cases=args.disjoint_cases, image_metadata=args.image_metadata)
    except BaseException as error:
        result = dict(complete=False, errors=["fixture entry: " + repr(error)], cleanup_errors=[],
            source_ownership_unverified=True, render_attempts=0, quality_equivalence_verified=False, promoted=False,
            failure_traceback=bounded_traceback(), durable_milestone="API_MILESTONE.json")
    try:
        execution.verify("frozen_api_final_close")
        loaded = [Path(module.__file__) for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str)
            and Path(module.__file__).is_relative_to(ROOT) and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT / name for name in pins]) == pins,
             "Frozen API executed source bookend changed")
    except BaseException as error:
        result["errors"].append("source bookend: " + repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, execution_inputs=execution.receipt(),
        hard_job_bytes=budget, memory_startup=startup, official_cycles=official, stage_memory=stages.summary())
    stages.close(); publish(out / "API_PROBE.json", result)
    need(result["complete"], "Frozen API incomplete; inspect API_PROBE.json")


if __name__ == "__main__": main()
