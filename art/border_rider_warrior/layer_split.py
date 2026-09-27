"""His atlas's two layers for the Border Rider in the warrior outfit: which parts each facing's frames draw in the
horse layer (body_horse_archer) and which in the rider layer (body_horse_archer_top), so that the game, which draws
the horse layer and then the rider layer over it, shows what the 3D scene shows. Sol's writer and packer are only
read. His writer's rule is by object: the horse, BR_Tack, BR_Reins and his legs and feet (LOWER) in the horse layer,
every other mesh in the rider layer. This puts, per facing, some of the movable parts in the horse layer as well
(HORSE_LAYER, from layer_split.json): a render-time override of that rule.

Why per facing, and whole parts: the rider's shot frames (272-527) are drawn over two horse blocks, the standing loop
(944-1199, on its own clock) and the gallop (272-399) (art/hoplite/CARRIER_HORSE_ARCHER.md), so a rider frame cut
where one horse pose covers it would be wrong over the other. A part in the horse layer is drawn in every horse frame
of that facing, posed as that horse block's scene poses it, as his legs are (LOWER).

The movable parts (MOVABLE): the outfit's legs and each side's skirt below the belt (warrior.build_parts), the saddle
shield, the shield on his arm, his quiver and bow case. The fixed rider parts: the outfit's upper body, his hands, the
bow, the spear, an arrow.

One headless Blender per mode (ride; shot: the shot and the melee) and stage, from the repository root:
  pwsh -File art/horse/blender.ps1 <base .blend> art/border_rider_warrior/layer_split.py layers_ride_measure ride measure
measure: the gallop (16 phases), the shot (every other phase, 16) and the melee (18) at the 8 facings: the object-ID
render of the whole scene (which object is in front at each pixel), its team-colour pass, and the silhouette of each
movable part alone and of the fixed rider parts together, all without antialiasing. The rider layer covers the union
of its parts' silhouettes; a pixel is drawn wrongly when the rider layer covers it and the object in front there is in
the horse layer. The pixels are tallied by kind (the object in front, which silhouettes cover it, team colour or not)
into _work/layers/measure_<mode>.json; layer_choose.py then counts, for every split, the wrongly drawn pixels and the
team-coloured ones that go to the horse layer (whose mask his packer keeps empty) exactly, and picks per facing.
proof: the review's phases (gallop 1 and 5, shot 20 and 22, melee 4 and 8) at the 8 facings: each layer as his atlas
renders it (Workbench, the team colour neutral) with the split and with his rule alone, the rider layers' team-mask
ID passes, the plain render of the whole scene and its mask, and the object-ID render. Into _work/layers/<mode>/;
layer_proof.py packs them into test atlases, composites them as the game draws and flags the differences.
"""

import json
import sys
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_review as rr  # noqa: E402  (its path set-up and his modules; its main() only runs as a script)
import warrior  # noqa: E402

br, bm, cs, rpf, hc = rr.br, rr.bm, rr.cs, rr.rpf, rr.hc
OUT = HERE / "_work" / "layers"
CHOICE = HERE / "layer_split.json"
MOVABLE = ("leg_l", "leg_r", "skirt_l", "skirt_r", "shield", "arm_shield", "case", "quiver")
UNITS = {"skirt_l": warrior.PARTS["skirt_l"], "skirt_r": warrior.PARTS["skirt_r"], "leg_l": warrior.PARTS["leg_l"],
         "leg_r": warrior.PARTS["leg_r"], "shield": "BR_Chi_Rho_Shield_Saddle", "arm_shield": "BR_Chi_Rho_Shield_Arm"}
# the parts in the horse layer per facing (0 right-back, 1 right, 2 right-front, 3 front, 4 left-front, 5 left,
# 6 left-back, 7 back), chosen by layer_choose.py: the split used (it loses no team colour), and both splits it
# compares (keep_team_colour, fewest_errors) for the proof
_CHOICE = json.loads(CHOICE.read_text(encoding="utf-8")) if CHOICE.exists() else {}
HORSE_LAYER = {int(f): tuple(v) for f, v in _CHOICE.get("horse_layer", {str(f): () for f in range(8)}).items()}
SPLITS = {name: {int(f): tuple(v) for f, v in split.items()} for name, split in _CHOICE.get("splits", {}).items()}
PROOF = {"ride": {("ride", 0), ("ride", 4)}, "shot": {("shot", 19), ("shot", 21), ("melee", 3), ("melee", 7)}}
# the measured poses: (block, phase index, in-between) kept
MEASURED = {"ride": lambda i, alt: not alt, "shot": lambda i, alt: i % 2 == 0, "melee": lambda i, alt: True}
# the object-ID pass: flat object colours from these linear levels (sRGB 0, 0.5, 1), one per class
LEVELS = (0.0, 0.2140, 1.0)
CLASSES = ("horse", "tack", "reins", "upper", "skirt_l", "skirt_r", "leg_l", "leg_r", "shield", "arm_shield", "quiver",
           "case", "bow", "spear", "other")
CODE = {c: k + 1 for k, c in enumerate(CLASSES)}                 # base 3: red, green, blue level
COLOUR = {c: tuple(LEVELS[code // n % 3] for n in (9, 3, 1)) for c, code in CODE.items()}


def horse_names():
    """His writer's horse layer: the horse, the tack, the reins and his legs and feet."""
    return {"Horse", rr._SCENE["sc"].horse_mesh.name} | rpf.HORSE_KIT | rpf.LOWER


def unit_name(unit):
    kit = rr._SCENE["kit"]
    return kit[unit].name if unit in ("case", "quiver") else UNITS[unit]


def members(facing, units=None):
    """The mesh objects of each layer at a facing: (horse layer, rider layer); facing None: his rule alone; `units`:
    these parts in the horse layer instead of HORSE_LAYER's."""
    chosen = units if units is not None else (HORSE_LAYER[facing] if facing is not None else ())
    names = horse_names() | {unit_name(u) for u in chosen}
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    return {o for o in meshes if o.name in names}, {o for o in meshes if o.name not in names}


@contextmanager
def only(objs):
    """Render only these objects (of those shown)."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    original = {o: o.hide_render for o in meshes}
    try:
        for o in meshes:
            o.hide_render = original[o] or o not in objs
        bpy.context.view_layer.update()
        yield
    finally:
        for o, hidden in original.items():
            o.hide_render = hidden
        bpy.context.view_layer.update()


@contextmanager
def flat(color_type, aliased=False):
    scene = bpy.context.scene
    sh, vs, display = scene.display.shading, scene.view_settings, scene.display
    saved = (sh.color_type, sh.light, sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight,
             vs.view_transform, vs.look, vs.exposure, vs.gamma, display.render_aa)
    try:
        sh.color_type, sh.light = color_type, "FLAT"
        sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
        vs.view_transform, vs.look, vs.exposure, vs.gamma = "Standard", "None", 0.0, 1.0
        if aliased:
            display.render_aa = "OFF"
        yield
    finally:
        (sh.color_type, sh.light, sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight,
         vs.view_transform, vs.look, vs.exposure, vs.gamma, display.render_aa) = saved


def classify(obj):
    sc, kit = rr._SCENE["sc"], rr._SCENE["kit"]
    if obj == sc.horse_mesh or obj.name == "Horse":
        return "horse"
    named = {kit["tack"].name: "tack", kit["reins"].name: "reins", kit["quiver"].name: "quiver", kit["case"].name: "case",
             kit["bow"].name: "bow", kit["spear"].name: "spear", kit["strap"].name: "spear",
             "Male_Peasant_Arms": "upper", **{name: part for part, name in warrior.PARTS.items()},
             UNITS["shield"]: "shield", UNITS["arm_shield"]: "arm_shield"}
    if obj.name in named:
        return named[obj.name]
    if obj.parent is not None and obj.parent == kit["bow"]:
        return "bow"                                    # (its string)
    return "other"


@contextmanager
def id_mode():
    """The object-ID pass: each object flat in its class's colour, without antialiasing (a blend of two classes'
    colours can read as a third)."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    saved = {o: tuple(o.color) for o in meshes}
    try:
        for o in meshes:
            o.color = (*COLOUR[classify(o)], 1.0)
        with flat("OBJECT", aliased=True):
            yield
    finally:
        for o, c in saved.items():
            o.color = c


@contextmanager
def mask_mode(aliased=False):
    """The team-mask ID pass: the materials marked team colour white, all others black, flat (as his team_mask.py)."""
    saved = {m: tuple(m.diffuse_color) for m in bpy.data.materials}
    try:
        for m in bpy.data.materials:
            m.diffuse_color = (1.0, 1.0, 1.0, 1.0) if m.get("team_colour") else (0.0, 0.0, 0.0, 1.0)
        with flat("MATERIAL", aliased):
            yield
    finally:
        for m, c in saved.items():
            m.diffuse_color = c


def pixels(path):
    """An uncompressed Targa render (render_raw) as float RGBA, top row first, read without Blender's image loader
    (reading back thousands of just-written PNGs crashed it once, in OpenImageIO): a locked file is retried."""
    for attempt in range(20):
        try:
            data = path.read_bytes()
            break
        except PermissionError:
            time.sleep(0.1 * (attempt + 1))
    w, h = int.from_bytes(data[12:14], "little"), int.from_bytes(data[14:16], "little")
    assert data[2] == 2 and data[16] == 32, (path, data[2], data[16])
    start = 18 + data[0]
    px = np.frombuffer(data, dtype=np.uint8, count=w * h * 4, offset=start).reshape(h, w, 4)[..., [2, 1, 0, 3]]
    if not data[17] & 0x20:                            # (bottom row first)
        px = px[::-1]
    return px.astype(np.float32) / 255.0


def render_raw(cam, path, size):
    """As gear_kit.render_png, into an uncompressed Targa."""
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    fmt = scene.render.image_settings
    fmt.file_format, fmt.color_mode, fmt.color_depth = "TARGA_RAW", "RGBA", "8"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    fmt.file_format = "PNG"
    return path


def decode(px):
    """An object-ID render (float RGBA): each pixel's class code (CODE), or 0 where empty or unreadable."""
    q = np.rint(px[..., :3] * 2.0)
    ok = (px[..., 3] > 0.99) & (np.abs(px[..., :3] * 2.0 - q) < 0.16).all(-1)
    return np.where(ok, q[..., 0] * 9 + q[..., 1] * 3 + q[..., 2], 0).astype(np.int32)


class LayerWriter(rpf.FrameWriter):
    """His private atlas writer's camera and ground pivot; per pose the shield carried, the outfit draped and its
    parts synced; per facing the measurement or the proof's renders."""

    def __init__(self, mode, stage):
        super().__init__(OUT / mode, None, rpf.SIZE, resume=False)
        self.mode, self.stage = mode, stage
        self.posed = None
        self.kinds = {f: Counter() for f in range(8)}
        self.poses = Counter()

    def frame(self, layer, block, index, facing, alternate=False):
        if layer != "rider":
            return
        measure = self.stage == "measure" and block in MEASURED and MEASURED[block](index, alternate)
        proof = self.stage == "proof" and (block, index) in PROOF[self.mode] and not alternate
        if not (measure or proof):
            return
        key = (block, index, bool(alternate))
        if key != self.posed:
            self.posed = key
            rr.carry_for(block)
            warrior.drape(rr._SCENE["sc"], rr._SCENE["kit"])
            self.poses[block] += 1
        self.ready()
        self.tt.rotation_euler.z = hc.facing_turn(facing)
        bpy.context.view_layer.update()
        stem = f"{block}_{index + 1:02d}{'x' if alternate else ''}_f{facing}"
        if measure:
            self.measure(facing)
        if proof:
            self.shoot(stem, facing)
        self.tt.rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        self.done += 1

    def render(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        hc.gk.render_png(self.cam, path, (self.size, self.size))
        return path

    def raw(self, name):
        path = self.root / "_id" / f"{name}.tga"
        path.parent.mkdir(parents=True, exist_ok=True)
        return pixels(render_raw(self.cam, path, self.size))

    def measure(self, facing):
        """Tally this pose's pixels by kind: the object in front, the movable parts' silhouettes covering it (bits in
        MOVABLE's order), whether a fixed rider part covers it, whether it shows team colour."""
        _horse, rider = members(None)
        with id_mode():
            front = decode(self.raw("full"))
            cover = np.zeros(front.shape, dtype=np.int32)
            for bit, unit in enumerate(MOVABLE):
                obj = bpy.data.objects.get(unit_name(unit))
                if obj is None or obj.hide_render:
                    continue
                with only({obj}):
                    cover |= (self.raw("part")[..., 3] > 0.5).astype(np.int32) << bit
            with only({o for o in rider if classify(o) not in MOVABLE}):
                fixed = (self.raw("fixed")[..., 3] > 0.5).astype(np.int32)
        with mask_mode(aliased=True):
            team = (self.raw("team")[..., 0] > 0.5).astype(np.int32)
        kinds, counts = np.unique(front + 16 * (cover + 256 * (fixed + 2 * team)), return_counts=True)
        self.kinds[facing].update(dict(zip(kinds.tolist(), counts.tolist())))

    def shoot(self, stem, facing):
        """Each layer as his atlas renders it and the rider layer's team-mask ID pass, for his rule ("his") and each
        split; the plain render of the whole scene and its mask; the object-ID render."""
        d = self.root
        layers = {"his": members(None), **{name: members(facing, split[facing]) for name, split in SPLITS.items()}}
        hc.setup_render(True)                          # his atlas's set-up
        for name, (horse, rider) in layers.items():
            for objs, tag in ((horse, "horse"), (rider, "rider")):
                with only(objs):
                    self.render(d / f"{stem}_{name}_{tag}.png")
        self.render(d / f"{stem}_plain.png")
        with mask_mode():
            for name, (_horse, rider) in layers.items():
                with only(rider):
                    self.render(d / f"{stem}_{name}_rider_m.png")
            self.render(d / f"{stem}_plain_m.png")
        with id_mode():
            self.render(d / f"{stem}_id.png")
        hc.setup_render(True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mode, stage = args[0], args[1]
    assert mode in PROOF and stage in ("measure", "proof"), args
    rr.wear_on_build(shield=True, team=None)           # (the atlas's colour pass: the team colour neutral)
    inner = bm.build_kit

    def build(*a, **k):
        kit = inner(*a, **k)
        warrior.build_parts()
        return kit
    bm.build_kit = build
    writer = LayerWriter(mode, stage)
    if mode == "ride":
        rpf.mounted(writer)
    else:
        rpf.actions(writer)
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "proof":                               # (what layer_proof.py reads with the frames)
        (OUT / mode / "split.json").write_text(json.dumps({
            "codes": CODE, "horse_layer": {"his": {str(f): [] for f in range(8)},
                                           **{n: {str(f): list(v) for f, v in s.items()} for n, s in SPLITS.items()}},
            "always_horse_layer": ["horse", "tack", "reins"], "pivot_px_top_left": list(writer.pivot),
            "canvas_px": writer.size, "px_per_m": hc.GAME_PPM}, indent=1), encoding="utf-8")
    else:
        (OUT / f"measure_{mode}.json").write_text(json.dumps({
            "mode": mode, "poses": dict(writer.poses), "movable": MOVABLE, "codes": CODE,
            "kinds": {str(f): sorted(c.items()) for f, c in writer.kinds.items()}}), encoding="utf-8")
    print(f"## done {mode} {stage}: {writer.done} frames; poses {dict(writer.poses)}", flush=True)


if __name__ == "__main__":
    main()
