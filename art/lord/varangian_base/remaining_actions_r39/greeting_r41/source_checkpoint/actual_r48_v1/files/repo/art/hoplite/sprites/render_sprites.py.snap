"""Render the Hoplite's B2 actions as raw sprite frames for the Pikeman carrier's slots (headless Blender 4.4).

Reads the action builders' saved phase poses (../actions/b2/<state>.json) and poses the same base the
builders use (b2_common.BASE) with their own code (b1_common.apply_pose, b2_common.attach_spear_to_palm),
so every sprite shows exactly the pose the builder saved. The actions folder is only read.

For every frame (block, phase, facing) it writes, under --out/<block>/:
  <key>.png            beauty: Cycles CPU, straight alpha, Standard view, Look None
  <key>_raw_m.png      mask pass (Raw view, one emission override material): R = team region,
                       G = shield, B = spear. finish_sprites.py builds the game's _m image from R and uses
                       G and B only for the facing check.
  <key>.shadow.npz     the posed mesh (spear excluded) sheared onto the ground and projected to pixels
  frames.json          camera, canvas, pivot and per-frame measurements for the validator

Camera and scale are fixed for the whole unit (sprite_config.json): orthographic, 30 deg above the ground,
looking from -Y, 57.37 px/m, one canvas, the ground origin on one whole pixel. Facings turn the rig's
turntable by (3 - native) x 45 deg; camera and lights never move.

Run through run_sprites.ps1 (hidden, 2 threads, BelowNormal priority), or directly:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python art/hoplite/sprites/render_sprites.py -- --blocks idle walk walk_x melee_level
  ... -- --lighting-test            (the lighting test frames, every preset in the config)
"""

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ACTIONS = HERE.parent / "actions"
sys.path.insert(0, str(ACTIONS))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "gear"))
import sleeve_colour  # noqa: E402
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import carrier  # noqa: E402

SHIELD_PARTS = ("Byzantine_Left_Forearm_Shield", "Shield_Leather_Forearm_Band", "Shield_Band_upper_Rivet",
                "Shield_Band_lower_Rivet")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, default=HERE / "sprite_config.json")
    p.add_argument("--out", type=Path, default=HERE / "out" / "raw")
    p.add_argument("--blocks", nargs="*", default=[])
    p.add_argument("--lighting-test", action="store_true")
    p.add_argument("--shaft-test", action="store_true", help="the config's shaft_test frames at each of its shaft scales")
    p.add_argument("--shaft-scale", type=float, help="override the config's readability.shaft_scale")
    p.add_argument("--test-presets", nargs="*", help="lighting-test presets (default: the config's list)")
    p.add_argument("--preset", help="lighting preset (default: the config's)")
    p.add_argument("--keys", nargs="*", help="render only these frame keys")
    p.add_argument("--samples", type=int, help="override for smoke tests; recorded in the manifest")
    p.add_argument("--resume", action="store_true", help="skip frames already rendered with the same fingerprint")
    p.add_argument("--geometry-only", action="store_true",
                   help="pass A only (bounds, shadow, checks) for every requested frame; no rendering")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = p.parse_args(argv)
    for k, v in vars(args).items():
        if isinstance(v, Path):
            setattr(args, k, v.resolve())
    return args


# --------------------------------------------------------------------------- scene set-up

def setup_render(cfg, samples):
    scene = bpy.context.scene
    r, c = cfg["render"], scene.cycles
    scene.render.engine = "CYCLES"
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = r["adaptive_sampling"]
    c.use_denoising = r["denoise"]
    c.filter_width = r["filter_width"]
    c.seed = r["seed"]
    c.use_animated_seed = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = r["threads"]
    scene.render.use_persistent_data = r["persistent_data"]
    scene.render.film_transparent = True
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0
    s = scene.render.image_settings
    s.file_format, s.color_mode, s.color_depth, s.compression = "PNG", "RGBA", "8", 15
    scene.display_settings.display_device = "sRGB"
    set_view(scene, r["view_transform"], r["look"])


def set_view(scene, transform, look="None"):
    vs = scene.view_settings
    vs.view_transform = transform
    vs.look = look
    vs.exposure, vs.gamma = 0.0, 1.0
    vs.use_curve_mapping = False


def setup_lights(cfg, preset_name):
    """The sprite rig's own key and fill (disk area lights) and world; the base's review lights are hidden."""
    scene = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == "LIGHT" and not o.name.startswith("Sprite_"):
            o.hide_render = True
    lcfg = cfg["lighting"]
    preset = lcfg["presets"][preset_name]
    target = Vector(lcfg["target_m"])
    made = {}
    for role in ("key", "fill"):
        spec = preset[role]
        name = f"Sprite_{role.capitalize()}"
        obj = bpy.data.objects.get(name)
        if obj is None:
            obj = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
            scene.collection.objects.link(obj)
        light = obj.data
        light.shape, light.size = "DISK", spec["size_m"]
        light.energy = spec["energy_w"]
        light.color = (1.0, 1.0, 1.0)
        obj.location = target + Vector(spec["offset_m"])
        if spec["aim"]:
            obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
        else:
            obj.rotation_euler = spec["rotation_euler"]
        obj.hide_render = False
        made[role] = {"location_m": [round(v, 4) for v in obj.location], "energy_w": light.energy,
                      "size_m": light.size, "aimed_at_target": spec["aim"],
                      "rotation_euler": [round(v, 6) for v in obj.rotation_euler]}
    world = bpy.data.worlds.get("Sprite_World") or bpy.data.worlds.new("Sprite_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*preset["world"]["color"], 1.0)
    bg.inputs["Strength"].default_value = preset["world"]["strength"]
    scene.world = world
    made["world"] = preset["world"]
    made["preset"] = preset_name
    return made


class Camera:
    """Orthographic sprite camera: 30 deg down from -Y, fixed scale, the ground origin on a whole pixel."""

    def __init__(self, cfg):
        scene = bpy.context.scene
        cc, canvas = cfg["camera"], cfg["canvas"]
        self.W, self.H = canvas["width"], canvas["height"]
        self.px, self.py = canvas["pivot_px"]
        self.ppm = cfg["px_per_m"]
        e = math.radians(cc["elevation_deg"])
        self.d = Vector((0.0, math.cos(e), -math.sin(e)))          # view direction
        self.up = Vector((0.0, math.sin(e), math.cos(e)))
        self.right = Vector((1.0, 0.0, 0.0))
        self.ground = Vector((0.0, 0.0, cfg["ground_z"]))
        self.loc = (self.ground - self.right * ((self.px - self.W / 2) / self.ppm)
                    - self.up * ((self.py - self.H / 2) / self.ppm) - self.d * cc["distance_m"])
        cam = bpy.data.objects.get("Sprite_Camera")
        if cam is None:
            cam = bpy.data.objects.new("Sprite_Camera", bpy.data.cameras.new("Sprite_Camera"))
            scene.collection.objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.sensor_fit = "AUTO"
        cam.data.ortho_scale = max(self.W, self.H) / self.ppm
        cam.data.shift_x = cam.data.shift_y = 0.0
        cam.data.clip_start, cam.data.clip_end = 0.1, 2.0 * cc["distance_m"]
        cam.location = self.loc
        cam.rotation_euler = self.d.to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = self.W, self.H
        bpy.context.view_layer.update()
        self.cam = cam
        m = cam.matrix_world.to_3x3()
        assert (m.col[0] - self.right).length < 1e-6 and (m.col[1] - self.up).length < 1e-6, "camera axes"
        x, y, _z = world_to_camera_view(scene, cam, self.ground)
        self.pivot_check = [x * self.W, y * self.H]
        assert abs(self.pivot_check[0] - self.px) < 1e-3 and abs(self.pivot_check[1] - self.py) < 1e-3, \
            ("pivot does not land on its pixel", self.pivot_check)
        self.R = np.array(self.right)
        self.U = np.array(self.up)
        self.D = np.array(self.d)
        self.C = np.array(self.loc)

    def to_px(self, pts):
        """World points (N, 3) -> pixel coords (N, 2), x from the left, y from the TOP (image rows)."""
        rel = pts - self.C
        x = self.W / 2 + (rel @ self.R) * self.ppm
        y = self.H - (self.H / 2 + (rel @ self.U) * self.ppm)
        return np.stack([x, y], axis=1)

    def info(self):
        return {"type": "ORTHO", "elevation_deg": 30.0, "looks_from": "-Y", "px_per_m": self.ppm,
                "ortho_scale_m": round(self.cam.data.ortho_scale, 9), "canvas": [self.W, self.H],
                "pivot_px_bottom_left": [self.px, self.py], "pivot_px_top_left": [self.px, self.H - self.py],
                "pivot_projected_check": [round(v, 6) for v in self.pivot_check],
                "location_m": [round(v, 6) for v in self.loc], "view_dir": [round(v, 6) for v in self.d],
                "ground_point_m": list(self.ground)}


# --------------------------------------------------------------------------- team region and mask pass

def _linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def image_mean_luminance(img):
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    rgb = px.reshape(-1, 4)[:, :3].astype(np.float64)
    if not img.is_float and img.colorspace_settings.name == "sRGB":
        rgb = _linear(rgb)
    return float((rgb @ np.array([0.2126, 0.7152, 0.0722])).mean())


def select_region_faces(obj, reg):
    """Intersect optional material, skin-group and polygon-size selectors on a render-copy mesh."""
    mesh = obj.data
    sel = np.ones(len(mesh.polygons), dtype=bool)
    assert any(k in reg for k in ("material", "vertex_group", "polygon_vertex_count")), reg
    if "material" in reg:
        idx = [i for i, m in enumerate(mesh.materials) if m and m.name == reg["material"]]
        assert idx, f"{obj.name} has no material {reg['material']}"
        mats = np.zeros(len(mesh.polygons), dtype=np.int32)
        mesh.polygons.foreach_get("material_index", mats)
        sel &= np.isin(mats, idx)
    if "vertex_group" in reg:
        g = obj.vertex_groups[reg["vertex_group"]].index
        w = np.zeros(len(mesh.vertices))
        for v in mesh.vertices:
            for e in v.groups:
                if e.group == g:
                    w[v.index] = e.weight
        sel &= np.array([all(w[i] >= reg.get("min_weight", 0.5) for i in p.vertices) for p in mesh.polygons])
    if "polygon_vertex_count" in reg:
        sel &= np.array([len(p.vertices) == reg["polygon_vertex_count"] for p in mesh.polygons])
    return sel


def mark_team_region(ctx, tcfg):
    """Face attribute sprite_team = 1 on the configured team faces; returns {material: faces} touched."""
    touched, report = {}, []
    for reg in tcfg["regions"]:
        obj = bpy.data.objects[reg["object"]]
        mesh = obj.data
        attr = mesh.attributes.get("sprite_team") or mesh.attributes.new("sprite_team", "FLOAT", "FACE")
        vals = np.zeros(len(mesh.polygons), dtype=np.float32)
        attr.data.foreach_get("value", vals)
        sel = select_region_faces(obj, reg)
        assert sel.any(), f"empty team-colour region: {reg}"
        if "expected_faces" in reg:
            assert int(sel.sum()) == reg["expected_faces"], f"team-colour topology changed: {reg}"
        vals[sel] = 1.0
        attr.data.foreach_set("value", vals)
        mesh.update()
        for p in np.nonzero(sel)[0]:
            mat = obj.material_slots[mesh.polygons[int(p)].material_index].material
            touched.setdefault(mat.name, 0)
            touched[mat.name] += 1
        report.append({**reg, "faces": int(sel.sum()), "of": len(mesh.polygons)})
    return touched, report


def remap_render_materials(specs):
    """Reassign selected faces only in Blender's unsaved render copy, after team faces are marked."""
    report = []
    for reg in specs:
        obj = bpy.data.objects[reg["object"]]
        mesh = obj.data
        target = mesh.materials.find(reg["to_material"])
        assert target >= 0, f"{obj.name} has no target material {reg['to_material']}"
        selected = select_region_faces(obj, reg)
        assert selected.any(), f"empty render material override: {reg}"
        if "expected_faces" in reg:
            assert int(selected.sum()) == reg["expected_faces"], f"material-override topology changed: {reg}"
        for index in np.nonzero(selected)[0]:
            mesh.polygons[int(index)].material_index = target
        mesh.update()
        report.append({**reg, "faces": int(selected.sum()), "of": len(mesh.polygons)})
    return report


def helmet_material_override(spec):
    """Tune only the iron material on the unsaved render-copy helmet.

    This is an opt-in art candidate. Object-level slot binding matters: the
    original mesh/material is left intact, including the separate mail slot.
    Every state renderer consumes the same base config, so a promoted finish
    cannot change appearance only for one action track.
    """
    if not spec:
        return None
    helmet = bpy.data.objects[spec["object"]]
    slot = helmet.material_slots[spec["slot"]]
    original = slot.material
    assert helmet.type == "MESH" and slot.link == "DATA"
    assert original.name == spec["source_material"], (original.name, spec)
    bsdf = original.node_tree.nodes.get("Principled BSDF")
    assert bsdf and not bsdf.inputs["Metallic"].is_linked
    assert not bsdf.inputs["Roughness"].is_linked
    assert len(helmet.material_slots) > 1
    mail_name = helmet.material_slots[1].material.name
    assert mail_name.startswith("mail"), mail_name
    before = {key: float(bsdf.inputs[key].default_value) for key in ("Metallic", "Roughness")}
    replacement = original.copy()
    replacement.name = "Candidate_Hoplite_Helmet_Iron"
    new_bsdf = replacement.node_tree.nodes.get("Principled BSDF")
    metallic, roughness = float(spec["metallic"]), float(spec["roughness"])
    assert 0.0 <= metallic <= 1.0 and 0.0 < roughness <= 1.0
    new_bsdf.inputs["Metallic"].default_value = metallic
    new_bsdf.inputs["Roughness"].default_value = roughness
    albedo_gain = float(spec.get("albedo_gain", 1.0))
    assert 1.0 <= albedo_gain <= 6.0, albedo_gain
    base_socket = new_bsdf.inputs["Base Color"]
    if albedo_gain != 1.0:
        assert base_socket.is_linked, "helmet albedo gain expects the approved iron texture"
        source = base_socket.links[0].from_socket
        lift = replacement.node_tree.nodes.new("ShaderNodeVectorMath")
        lift.operation = "MULTIPLY"
        lift.inputs[1].default_value = (albedo_gain,) * 3
        replacement.node_tree.links.new(source, lift.inputs[0])
        replacement.node_tree.links.new(lift.outputs[0], base_socket)
    slot.link = "OBJECT"
    slot.material = replacement
    assert helmet.data.materials[spec["slot"]] is original
    assert helmet.material_slots[1].material.name == mail_name
    return {"kind": "helmet_material_only", "object": helmet.name,
            "slot": spec["slot"], "before": before,
            "after": {"metallic": metallic, "roughness": roughness,
                      "albedo_gain": albedo_gain},
            "source_material_unchanged": original.name}


def neutralize_team(material, albedo):
    """Beauty pass: on faces with sprite_team = 1 the base colour becomes a bright neutral grey that keeps
    the texture's own light/dark variation (the game multiplies it by the player colour)."""
    nt = material.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    sock = bsdf.inputs["Base Color"]
    if sock.is_linked:
        src = sock.links[0].from_socket
        node = sock.links[0].from_node
        ref = image_mean_luminance(node.image) if node.type == "TEX_IMAGE" and node.image else None
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = sock.default_value
        src, ref = rgb.outputs[0], None
    if ref is None:
        c = np.array(sock.default_value[:3])
        ref = float(c @ np.array([0.2126, 0.7152, 0.0722]))
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type, attr.attribute_name = "GEOMETRY", "sprite_team"
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(src, bw.inputs["Color"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation, mul.use_clamp = "MULTIPLY", True
    mul.inputs[1].default_value = albedo / max(ref, 1e-6)
    nt.links.new(bw.outputs[0], mul.inputs[0])
    grey = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        nt.links.new(mul.outputs[0], grey.inputs[ch])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    nt.links.new(attr.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(src, mix.inputs["Color1"])
    nt.links.new(grey.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], sock)
    return {"material": material.name, "texture_mean_linear_luminance": round(ref, 5),
            "gain": round(albedo / max(ref, 1e-6), 4), "neutral_albedo": albedo}


def mask_material():
    """One emission material for the whole mask pass: R team face attribute, G shield parts, B spear."""
    mat = bpy.data.materials.get("Sprite_Mask_Override") or bpy.data.materials.new("Sprite_Mask_Override")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    team = nt.nodes.new("ShaderNodeAttribute")
    team.attribute_type, team.attribute_name = "GEOMETRY", "sprite_team"
    shield = nt.nodes.new("ShaderNodeAttribute")
    shield.attribute_type, shield.attribute_name = "OBJECT", "sprite_shield"
    spear = nt.nodes.new("ShaderNodeAttribute")
    spear.attribute_type, spear.attribute_name = "OBJECT", "sprite_spear"
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(team.outputs["Fac"], comb.inputs["Red"])
    nt.links.new(shield.outputs["Fac"], comb.inputs["Green"])
    nt.links.new(spear.outputs["Fac"], comb.inputs["Blue"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(comb.outputs["Color"], em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# --------------------------------------------------------------------------- shaft readability (render copy)

class Shafts:
    """Render-copy thickening of wooden shafts (playbook 5.9 "Props at sprite size"): the faces of one
    material are scaled about the object's local Z axis (the shaft axis), by `factor` from the ORIGINAL
    coordinates, so it can be re-applied at another factor. Other materials (spearhead, butt ferrule,
    shovel collar and blade) are untouched and must not share vertices with the shaft. The approved model
    is never saved."""

    def __init__(self, ppm):
        self.ppm, self.orig, self.report = ppm, {}, {}

    def apply(self, obj, material, factor):
        me = obj.data
        mi = me.materials.find(material)
        assert mi >= 0, f"{obj.name} has no material {material}"
        mats = np.zeros(len(me.polygons), dtype=np.int32)
        me.polygons.foreach_get("material_index", mats)
        shaft = {v for p in me.polygons if p.material_index == mi for v in p.vertices}
        other = {v for p in me.polygons if p.material_index != mi for v in p.vertices}
        assert shaft and not shaft & other, f"{obj.name}: shaft vertices shared with other materials"
        if obj.name not in self.orig:
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            self.orig[obj.name] = co.reshape(-1, 3)
        co = self.orig[obj.name].copy()
        idx = np.array(sorted(shaft))
        r0 = np.hypot(co[idx, 0], co[idx, 1])
        co[idx, :2] *= factor
        me.vertices.foreach_set("co", co.ravel())
        me.update()
        z0, z1 = co[idx, 2].min(), co[idx, 2].max()        # the fittings at the shaft's ends (socket, ferrule, collar)
        fittings = sorted({round(float(np.hypot(co[v, 0], co[v, 1])), 4) for v in other
                           if (z0 - 0.10 <= co[v, 2] <= z0 + 0.01 or z1 - 0.01 <= co[v, 2] <= z1 + 0.10)
                           and 0.5 * r0.min() < np.hypot(co[v, 0], co[v, 1]) < 0.03})
        self.report[obj.name] = {
            "unchanged_fittings_radius_m": fittings,
            "material": material, "factor": factor,
            "radius_m_before": [round(float(r0.min()), 4), round(float(r0.max()), 4)],
            "radius_m_after": [round(float(r0.min() * factor), 4), round(float(r0.max() * factor), 4)],
            "width_px_before": [round(float(2 * r0.min() * self.ppm), 2), round(float(2 * r0.max() * self.ppm), 2)],
            "width_px_after": [round(float(2 * r0.min() * factor * self.ppm), 2),
                               round(float(2 * r0.max() * factor * self.ppm), 2)],
            "shaft_z_m": [round(float(co[idx, 2].min()), 4), round(float(co[idx, 2].max()), 4)]}
        return self.report[obj.name]


SHAFTS = None          # set in main(); DigExtras thickens the shovel it builds at the current factor
SHAFT_SCALE = 1.0


# --------------------------------------------------------------------------- poses

def load_block(cfg, block):
    spec = cfg["blocks"][block]
    path = ACTIONS / spec["source"]
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["base"] == b2.BASE.name, f"{path.name} was built on {data['base']}, the renderer opens {b2.BASE.name}"
    act = data["actions"][spec["action"]]
    rot, loc = act["rotation_quaternion"], act["location"]
    frames = [int(round(f)) for f in act["frames"]]
    poses = {}
    for i, f in enumerate(frames):
        pose = {}
        for n in b1.BODY:
            q = Quaternion(rot[n][i])
            q.normalize()
            pose[n] = (q, Vector(loc[n][i]) if n in loc else Vector((0.0, 0.0, 0.0)))
        poses[f] = pose
    # the right hand's power grip: the state file carries the digit pose it was built with, and the height
    # on the shaft where the fist holds the spear (checks.grip_height_m; else the grip file's default)
    for n, q in (data.get("digit_pose_wxyz") or {}).items():
        assert n in b2.DIGITS, f"{path.name}: digit {n} is not in the grip file"
        q = Quaternion(q)
        assert min((q - b2.DIGITS[n]).magnitude, (q + b2.DIGITS[n]).magnitude) < 1e-6, \
            f"{path.name}: digit pose {n} differs from the grip file"
    grip_height = data["meta"].get("checks", {}).get("grip_height_m", b2.GRIP_HEIGHT)
    meta = {"source": spec["source"], "action": spec["action"], "sha256": sha256(path),
            "base": data["base"], "px_per_m_builder": data["meta"]["checks"].get("game_px_per_m"),
            "grip_height_m": grip_height, "grip_file": data.get("grip_file")}
    return poses, meta, data["meta"]


# --------------------------------------------------------------------------- per-frame geometry

class Geometry:
    """World vertices of every rendered mesh, for bounds, the ground shadow and the checks."""

    def __init__(self, ctx, cfg, cam):
        self.ctx, self.cam = ctx, cam
        self.excl = cfg["shadow"]["exclude_objects"]
        self.shear = cfg["shadow"]["shear"]
        self.ground_z = cfg["ground_z"]
        self.topology = None
        # the spear's bare shaft in its own frame: from the wood's lowest ring to the head socket's start
        spear = ctx.props[b2.SPEAR]
        me = spear.data
        wood, iron = me.materials.find("spear_wood"), me.materials.find("spear_iron")
        zs = {i: [me.vertices[v].co.z for p in me.polygons if p.material_index == i for v in p.vertices]
              for i in (wood, iron)}
        half = max(zs[wood]) / 2
        self.spear_axis_z = (min(zs[wood]), min(z for z in zs[iron] if z > half))

    def visible(self):
        """Meshes rendered in the current frame, and those that cast the ground shadow (exclusions by name,
        including Blender's .001 copies). Deaths add an arrow and a phase-24 blood pool, so this is per frame."""
        objs = [o for o in self.ctx.meshes if not o.hide_render]
        shadow = [o for o in objs if not any(o.name == e or o.name.startswith(e + ".") for e in self.excl)]
        assert b2.SPEAR in {o.name for o in objs} and b2.SPEAR not in {o.name for o in shadow}
        return objs, shadow

    def evaluate(self, objs, shadow_objs):
        dg = bpy.context.evaluated_depsgraph_get()
        out = {}
        for o in objs:
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            co = np.empty(len(me.vertices) * 3, dtype=np.float64)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            m = np.array(ev.matrix_world)
            world = co @ m[:3, :3].T + m[:3, 3]
            tris = None
            if o in shadow_objs:
                me.calc_loop_triangles()
                tris = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
                me.loop_triangles.foreach_get("vertices", tris)
                tris = tris.reshape(-1, 3)
            ev.to_mesh_clear()
            out[o.name] = (world, tris)
        return out

    def frame(self, key, out_dir):
        """Bounds, shadow file and checks for the current pose."""
        objs, shadow_objs = self.visible()
        ev = self.evaluate(objs, shadow_objs)
        cam = self.cam
        allpts = np.vstack([w for w, _t in ev.values()])
        body_px = cam.to_px(allpts)
        pts, tris, off = [], [], 0
        for o in shadow_objs:
            w, t = ev[o.name]
            z = np.maximum(0.0, w[:, 2] - self.ground_z)
            g = np.stack([w[:, 0] + self.shear[0] * z, w[:, 1] + self.shear[1] * z,
                          np.full(len(w), self.ground_z)], axis=1)
            pts.append(cam.to_px(g))
            tris.append(t + off)
            off += len(w)
        pts, tris = np.vstack(pts), np.vstack(tris)
        if self.topology is None or len(self.topology) != len(tris) or not np.array_equal(self.topology, tris):
            self.topology = tris
            self.topology_file = out_dir / f"{key}.topology.npy"
            np.save(self.topology_file, tris)
        q = np.round(pts * 32.0).astype(np.int32)
        assert np.abs(q).max() < 2 ** 31 - 1
        np.savez_compressed(out_dir / f"{key}.shadow.npz", pts32=q, topology=np.array(self.topology_file.name))
        both = np.vstack([body_px, pts])
        helmet = ev[b1.HELMET][0]
        helmet_top = float(((helmet - np.array(cam.ground)) @ cam.U).max() * cam.ppm)
        pel = np.array(self.ctx.rig.matrix_world @ self.ctx.rig.pose.bones["pelvis"].head)
        shield = ev[SHIELD_PARTS[0]][0].mean(axis=0)
        spear = ev[b2.SPEAR][0].mean(axis=0)
        sm = self.ctx.props[b2.SPEAR].matrix_world
        axis = np.array([list(sm @ Vector((0.0, 0.0, z))) for z in self.spear_axis_z])
        return {
                "spear_shaft_axis_px": [[round(float(v), 2) for v in p] for p in cam.to_px(axis)],
                "spear_butt_mm": round((sm.translation.z - self.ground_z) * 1000.0, 1),
                "grip_height_m": round(getattr(self.ctx, "grip_height", float("nan")), 4),"bounds_px": [round(float(both[:, 0].min()), 2), round(float(both[:, 1].min()), 2),
                              round(float(both[:, 0].max()), 2), round(float(both[:, 1].max()), 2)],
                "body_bounds_px": [round(float(body_px[:, 0].min()), 2), round(float(body_px[:, 1].min()), 2),
                                   round(float(body_px[:, 0].max()), 2), round(float(body_px[:, 1].max()), 2)],
                "helmet_top_above_pivot_px": round(helmet_top, 2),
                "pelvis_px": [round(float(v), 2) for v in cam.to_px(pel[None])[0]],
                "shield_dx_px": round(float((shield - pel) @ cam.R * cam.ppm), 2),
                "shield_depth_m": round(float((shield - pel) @ cam.D), 4),
                "spear_dx_px": round(float((spear - pel) @ cam.R * cam.ppm), 2),
                "spear_depth_m": round(float((spear - pel) @ cam.D), 4),
                "shadow_vertices": int(len(pts)), "shadow_triangles": int(len(tris)),
                "shadow_objects": len(shadow_objs), "rendered_objects": len(objs)}


# --------------------------------------------------------------------------- props placed per phase (deaths, sit)

def import_b2_death():
    saved = sys.argv
    sys.argv = [saved[0], "--", "back"]          # b2_death reads its kind from argv at import
    try:
        import b2_death
    finally:
        sys.argv = saved
    return b2_death


class PropExtras:
    """Per-phase spear and shield transforms saved in the state JSON (armature space: the deaths' release,
    the sit's planted spear and set-down shield), plus the deaths' arrow in the chest and phase-24 blood
    pool, rebuilt with b2_death's own functions and saved parameters."""

    def __init__(self, ctx, meta, poses):
        d = import_b2_death()
        self.ctx = ctx
        self.objs = {"spear": ctx.props[b2.SPEAR], "shield": ctx.props[b2.SHIELD]}
        self.basis = {n: o.matrix_basis.copy() for n, o in self.objs.items()}
        rows = meta["props_armature_space_4x4_row_major"]
        self.phases = sorted(poses)
        self.schedule = {n: [Matrix([v[0:4], v[4:8], v[8:12], v[12:16]]) for v in rows[n]] for n in self.objs}
        assert all(len(v) == len(self.phases) for v in self.schedule.values())
        self.made, self.blood = [], None
        turn = ctx.turntable.rotation_euler.z
        ctx.turntable.rotation_euler.z = 0.0      # the builders place both with the unit facing -Y
        bpy.context.view_layer.update()
        if meta.get("arrow"):
            d.ARROW = meta["arrow"]
            arrow, _info = d.make_arrow(ctx, poses[self.phases[0]])
            self.made.append(arrow)
        if meta.get("blood"):
            d.BLOOD = meta["blood"]
            self.blood, _info = d.make_blood(ctx, poses[self.phases[-1]], "spine_02")
            self.made.append(self.blood)
        ctx.turntable.rotation_euler.z = turn
        self.restore()                      # inactive until a frame of this block is posed

    def __call__(self, phase):
        i = self.phases.index(phase)
        mw = self.ctx.rig.matrix_world
        for n, obj in self.objs.items():
            obj.matrix_world = mw @ self.schedule[n][i]
        for obj in self.made:
            obj.hide_render = obj is self.blood and phase != self.phases[-1]
        bpy.context.view_layer.update()

    def restore(self):
        for n, obj in self.objs.items():
            obj.matrix_basis = self.basis[n]
        for obj in self.made:
            obj.hide_render = True
        bpy.context.view_layer.update()


class DigExtras:
    """The dig's shovel and soil, rebuilt with b2_dig's own constructors (the shovel from the SHOVEL
    parameters saved in the state JSON), and the per-phase frames of the shovel, the slung shield and
    spear and the soil, applied through b2_common.PhaseObjects exactly as the builder renders them."""

    def __init__(self, ctx, meta, poses):
        import b2_dig as d
        d.SHOVEL = meta["shovel"]
        self.phases = sorted(poses)
        shovel = d.make_shovel(ctx)
        if SHAFTS is not None:
            SHAFTS.apply(shovel, "B2_Shovel_Wood", SHAFT_SCALE)
        lump = d.make_blob(ctx, "B2_Soil_Lump", d.SOIL["lump"], 3)
        clods = [d.make_blob(ctx, f"B2_Soil_Clod_{j}", (0.035 + 0.01 * (j % 3),) * 3, 10 + j)
                 for j in range(d.SOIL["clods"])]
        by_name = {"B2_Shovel": shovel, "B2_Soil_Lump": lump, b2.SPEAR: ctx.props[b2.SPEAR],
                   b2.SHIELD: ctx.props[b2.SHIELD], **{f"B2_Soil_Clod_{j}": c for j, c in enumerate(clods)}}
        rows = meta["objects_armature_space_4x4_row_major"]
        assert set(rows) == set(by_name), (sorted(rows), sorted(by_name))
        mats = {by_name[n]: [Matrix([v[0:4], v[4:8], v[8:12], v[12:16]]) for v in seq] for n, seq in rows.items()}
        assert all(len(seq) == len(self.phases) for seq in mats.values())
        visible = {by_name[n]: flags for n, flags in meta["visible"].items()}
        self.hook = b2.PhaseObjects(ctx, mats, visible)
        self.shovel = shovel
        self.made = [shovel, lump] + clods
        self.restore()                      # inactive until a frame of this block is posed

    def __call__(self, phase):
        self.shovel.hide_render = False     # the soil's visibility is per phase (the hook)
        self.hook(self.phases.index(phase))

    def restore(self):
        self.hook.restore(hide=self.made)


# --------------------------------------------------------------------------- main

def fingerprint(cfg, preset, samples, block_meta, extra):
    data = {"render": cfg["render"], "camera": cfg["camera"], "canvas": cfg["canvas"],
                       "px_per_m": cfg["px_per_m"], "ground_z": cfg["ground_z"], "shadow": cfg["shadow"],
                       "team": cfg["team_colour"], "render_material_overrides": cfg.get("render_material_overrides", []),
                       "lighting": cfg["lighting"]["presets"][preset], "preset": preset,
                       "samples": samples, "block": block_meta, "extra": extra}
    if cfg.get("sleeve_colour_candidate"):
        data["sleeve_colour_candidate"] = cfg["sleeve_colour_candidate"]
        data["sleeve_colour_recipe_sha256"] = sha256(sleeve_colour.__file__)
    body = json.dumps(data, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()


def render_to(path):
    scene = bpy.context.scene
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert Path(path).is_file(), path


def main():
    args = parse()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    samples = args.samples or cfg["render"]["samples"]
    assert abs(cfg["ground_z"] - b1.GROUND_Z) < 1e-12, "config ground_z differs from the builders' GROUND_Z"
    bpy.ops.wm.open_mainfile(filepath=str(b2.BASE))
    ctx = b1.Ctx()
    assert ctx.uniform, "the renderer expects the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    if ctx.ground:
        ctx.ground.hide_render = True
    setup_render(cfg, samples)
    cam = Camera(cfg)
    sleeve_override = sleeve_colour.apply(cfg.get("sleeve_colour_candidate"))
    touched, regions = mark_team_region(ctx, cfg["team_colour"])
    material_overrides = remap_render_materials(cfg.get("render_material_overrides", []))
    helmet_override = helmet_material_override(cfg["render"].get("helmet_material_candidate"))
    if helmet_override:
        material_overrides.append(helmet_override)
    albedo_by_material = cfg["team_colour"].get("neutral_albedo_by_material", {})
    neutral = [neutralize_team(bpy.data.materials[m], albedo_by_material.get(m, cfg["team_colour"]["neutral_albedo"]))
               for m in touched]
    for o in bpy.data.objects:
        if o.name in SHIELD_PARTS:
            o["sprite_shield"] = 1.0
        if o.name == b2.SPEAR:
            o["sprite_spear"] = 1.0
    mask_mat = mask_material()
    geo = Geometry(ctx, cfg, cam)
    global SHAFTS, SHAFT_SCALE
    SHAFTS = Shafts(cfg["px_per_m"])
    read = cfg.get("readability", {})
    scale = args.shaft_scale if args.shaft_scale is not None else read.get("shaft_scale", 1.0)
    preset0 = args.preset or cfg["lighting"]["preset"]

    # jobs: (group, preset, shaft scale, block, [(phase, facing, slot_name or None)])
    jobs = []
    if args.lighting_test:
        for preset in args.test_presets or cfg["lighting_test"]["presets"]:
            for block, phase, facings in cfg["lighting_test"]["frames"]:
                jobs.append((f"lighting/{preset}", preset, scale, block, [(phase, f, None) for f in facings]))
    if args.shaft_test:
        for s in cfg["shaft_test"]["scales"]:
            for block, phase, facings in cfg["shaft_test"]["frames"]:
                jobs.append((f"shaft/x{s:.2f}", preset0, s, block, [(phase, f, None) for f in facings]))
    for block in args.blocks:
        jobs.append((block, preset0, scale, block, carrier.block_frames(block)))
    assert jobs, "nothing to render: pass --blocks, --lighting-test or --shaft-test"

    common = {"schema": "hoplite_sprites_raw/1", "base": str(b2.BASE), "base_sha256": sha256(b2.BASE),
              "b1_common_sha256": sha256(ACTIONS / "b1_common.py"), "b2_common_sha256": sha256(ACTIONS / "b2_common.py"),
              "palm_socket": b2.PALM, "spear_moved_to_palm_mm": moved, "camera": cam.info(),
              "render": dict(cfg["render"], samples=samples), "shadow": cfg["shadow"], "mask": cfg["mask"],
              "team_colour": {"status": cfg["team_colour"]["status"], "regions": regions, "neutral": neutral},
              "render_material_overrides": material_overrides,
              "sleeve_colour_override": sleeve_override,
              "atlas_pixels_per_unit": cfg["atlas"]["pixels_per_unit"], "blender": bpy.app.version_string,
              # the builders whose constructors rebuild per-state objects (arrow, blood, shovel, soil)
              "b2_death_sha256": sha256(ACTIONS / "b2_death.py"), "b2_dig_sha256": sha256(ACTIONS / "b2_dig.py")}
    print("## setup", json.dumps({k: common[k] for k in ("camera", "team_colour", "spear_moved_to_palm_mm")}))

    groups = {}
    for group, preset, s, block, frames in jobs:
        groups.setdefault((group, preset, s), []).append((block, frames))
    for (group, preset, s), items in groups.items():
        light_info = setup_lights(cfg, preset)
        SHAFT_SCALE = s
        for spec in read.get("shafts", []):
            if spec["object"] in bpy.data.objects:          # the shovel is thickened when the dig builds it
                SHAFTS.apply(bpy.data.objects[spec["object"]], spec["material"], s)
        out_dir = args.out / group
        out_dir.mkdir(parents=True, exist_ok=True)
        geo.topology = None               # each group folder carries its own topology files
        cache, extras = {}, {}
        records = []
        for block, frames in items:
            if block not in cache:
                cache[block] = load_block(cfg, block)
                kind = cfg["blocks"][block].get("extras")
                if kind == "props":
                    extras[block] = PropExtras(ctx, cache[block][2], cache[block][0])
                elif kind == "dig":
                    extras[block] = DigExtras(ctx, cache[block][2], cache[block][0])
                elif kind is not None:
                    raise SystemExit(f"{block}: unknown extras '{kind}'")
            poses, bmeta, _meta = cache[block]
            for phase, facing, slot in frames:
                assert phase in poses, f"{block}: no phase {phase} in {bmeta['action']} ({sorted(poses)})"
                key = f"{block}_p{phase:02d}_f{facing}"
                if args.keys and key not in args.keys:
                    continue
                records.append({"key": key, "block": block, "phase": phase, "facing": facing, "slot": slot,
                                "turntable_deg": round(math.degrees(b1.facing_turn(facing)), 3), "source": bmeta})
        fp = fingerprint(cfg, preset, samples, sorted({json.dumps(r["source"], sort_keys=True) for r in records}),
                         {"moved": moved, "b2": common["b2_common_sha256"], "b1": common["b1_common_sha256"],
                          "shaft_scale": s})
        man_path = out_dir / "frames.json"
        old = {}
        if args.resume and man_path.exists():
            prev = json.loads(man_path.read_text(encoding="utf-8"))
            if prev.get("fingerprint") == fp:
                old = {f["key"]: f for f in prev["frames"]}

        active = [None]                    # the block whose extras are applied (a group may mix blocks)

        def pose(rec):
            if active[0] != rec["block"]:
                if active[0] in extras:
                    extras[active[0]].restore()     # props back on their bones, its objects hidden
                active[0] = rec["block"]
                # the state's own grip: power-grip digits and the height on the shaft its builder used
                b2.attach_spear_to_palm(ctx, cache[rec["block"]][1]["grip_height_m"])
            ctx.turntable.rotation_euler.z = b1.facing_turn(rec["facing"])
            b1.apply_pose(ctx, cache[rec["block"]][0][rec["phase"]])
            if rec["block"] in extras:
                extras[rec["block"]](rec["phase"])

        # pass A: geometry, bounds, shadow; refuse before rendering if the canvas is too small
        t0 = time.time()
        clipped = []
        margin = cfg["canvas"]["margin_px"]
        for rec in records:
            pose(rec)
            rec.update(geo.frame(rec["key"], out_dir))
            x0, y0, x1, y1 = rec["bounds_px"]
            if x0 < margin or y0 < margin or x1 > cam.W - margin or y1 > cam.H - margin:
                clipped.append((rec["key"], rec["bounds_px"]))
        print(f"## geometry {len(records)} frames {time.time() - t0:.1f}s")
        for k, b in clipped:
            print("## CLIPS", k, b)
        if args.geometry_only:
            b = np.array([r["bounds_px"] for r in records])
            summary = {"group": group, "frames": len(records), "clipped": [k for k, _b in clipped],
                       "bounds_min_max_px": [float(b[:, 0].min()), float(b[:, 1].min()), float(b[:, 2].max()),
                                             float(b[:, 3].max())],
                       "margins_px": [float(b[:, 0].min()), float(b[:, 1].min()), float(cam.W - b[:, 2].max()),
                                      float(cam.H - b[:, 3].max())]}
            (out_dir / "geometry.json").write_text(json.dumps(dict(summary, records=records), indent=1), encoding="utf-8")
            print("## GEOMETRY", json.dumps(summary))
            for ex in extras.values():
                ex.restore()
            continue
        if clipped:
            raise SystemExit(f"{len(clipped)} frames reach the {cam.W}x{cam.H} canvas edge: enlarge the canvas "
                             "in sprite_config.json (never shrink the model)")

        # pass B: beauty; pass C: mask (one override material, Raw view)
        vl = bpy.context.view_layer
        for pass_name in ("beauty", "mask"):
            scene = bpy.context.scene
            if pass_name == "beauty":
                vl.material_override = None
                set_view(scene, cfg["render"]["view_transform"], cfg["render"]["look"])
            else:
                vl.material_override = mask_mat
                set_view(scene, cfg["render"]["mask_view_transform"])
            t0 = time.time()
            for i, rec in enumerate(records):
                name = f"{rec['key']}.png" if pass_name == "beauty" else f"{rec['key']}_raw_m.png"
                path = out_dir / name
                prev = old.get(rec["key"])
                if prev and path.is_file():
                    continue
                pose(rec)
                t1 = time.time()
                render_to(path)
                rec[f"{pass_name}_seconds"] = round(time.time() - t1, 2)
                print(f"## {pass_name} {i + 1}/{len(records)} {rec['key']} {rec[f'{pass_name}_seconds']}s", flush=True)
            print(f"## {pass_name} pass {len(records)} frames {time.time() - t0:.1f}s", flush=True)
        vl.material_override = None
        set_view(bpy.context.scene, cfg["render"]["view_transform"], cfg["render"]["look"])
        for ex in extras.values():
            ex.restore()
        for rec in records:
            rec["image"], rec["raw_mask"], rec["shadow"] = (f"{rec['key']}.png", f"{rec['key']}_raw_m.png",
                                                            f"{rec['key']}.shadow.npz")
        man = dict(common, group=group, lighting=light_info, fingerprint=fp, frames=records,
                   readability={"shaft_scale": s, "shafts": json.loads(json.dumps(SHAFTS.report))},
                   written=time.strftime("%Y-%m-%d %H:%M:%S"))
        man_path.write_text(json.dumps(man, indent=1), encoding="utf-8")
        print("## manifest", man_path, len(records))


if __name__ == "__main__":
    main()
