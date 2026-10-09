"""The Icon Bearer's author-approved 3D actions (art/icon_bearer/ANIMATION_CHECKLIST.json, 2026-10-06) on the Bedouin
healer carrier, for render_identity_sprites.py. Owner: Claude (Icon Bearer). The older unit_icon_bearer.py (JSON
poses, the 2026-09 outfit) is left as it was.

Each approved action is its own saved scene with native cloth (cape, banner, side cloths) and, in the deaths, the
dropped sword and standard; one render process per scene, chosen by ICON_BEARER_SCENE (walk, run, idle, arrow,
melee), recorded in frames.json as the renderers record every unit switch. The scenes live on D: (heavy files stay
off C:) and are reached through the junction art/icon_bearer/final_scenes -> D:/CodexArtReviews, so every recorded
source is a repository path. They are opened read only and never saved; their SHA-256 must match the approval.

Each frame is the review render's own scene state (render_walk_r86.py: the receipt's rig action, only the receipt's
native cloths live) at the sample's exact time. Cloth caches, the cape's frozen cache keys, the death items and the
mantle fastenings are world-space data that a turned turntable would leave behind, so every rendered mesh is frozen
for the sample (its evaluated mesh, materials and world matrix, parented to Shared_Humanoid_Height) and the originals
are hidden; the eight facings then turn the frozen copies together, as the other units turn their turntable.

The eagle print's frozen copies keep only the faces that show the eagle (see print_faces), so the mask pass's
opaque materials leave the banner's team field red around it.

Team colour: the materials the builders tagged team_colour (cape wool, skirt, banner field, sleeves, plume, padded
team cloth) are set to their neutral state (albedo 0.42, sleeve tint 1, the plume's neutral map); the mask pass makes
them red. Pack with team-mask strength 0.94 (team_cloth_r35 contract: 0.76 washes these colours out).

Slots (art/hoplite/CARRIER_BEDOUIN_HEALER.md; slot = image - 1):
  walk           8 x phase + facing, phases 0-15 with the in-betweens (x): 0-127      R86, one 24-frame stride cycle
  heal           state 7, 8 x phase + 376 + facing, phases 1-32: 384-639             the R89 idle (no blessing art,
                 author 2026-10-05: "He has an aura he's not healing like the healer")
  idle           8 x phase + 632 + facing, phases 1-32: 640-895                      R89, one 120-frame loop
  death_arrow    state 111: 8 x phase + 888 + facing, phases 1-24: 896-1087          R90d, its 24 phase times
  death_struck   states 114-116: 8 x phase + 1080 + facing: 1088-1279                R91 melee, its 24 phase times
  death_doubled  state 113 (disease): 8 x phase + 1272 + facing: 1280-1471           R91 without the blood (DESIGN.md
                 "Death and ladder requirements for every unit")
  run            1472 + 8 x phase + facing, phases 0-15 with x: 1472-1599            R88, one 20-frame sprint cycle
The two attacks have no healer slots (ISSUES.md I-05) and are not in this atlas.

  set ICON_BEARER_SCENE=walk
  blender --background -t 2 --factory-startup --python-exit-code 1 --python runtime/preview/tools/render_identity_sprites.py \
      -- --unit icon_bearer_final --out runtime/preview/out/icon_bearer_final --blocks walk
"""
import hashlib
import json
import math
import os
from pathlib import Path

try:
    import bpy
except ImportError:          # unit_info.py runs in system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
ROOT = REPO / "art" / "icon_bearer" / "final_scenes"           # junction to D:/CodexArtReviews
UNIT, FILE, MAX_SLOT = "IconBearer", "body_bedouin_healer", 1599
# scene: (folder and file stem, approved SHA-256, blocks)
SCENES = {
    "walk": ("icon_bearer_walk_r86", "9be13287cedecd66a321ec58494c06c9789e926b1049cdbd15c3e5d135154401", ("walk",)),
    "run": ("icon_bearer_run_r88", "fc83c15a1ceffdceb11d55a7408f71b8e5fe8262b6e80851c33241868ef0a1ab", ("run",)),
    "idle": ("icon_bearer_idle_r89", "c4e97791e17ac8c180884ab502967636128a77d6d4204d802ab6d459f943c218", ("idle", "heal")),
    "arrow": ("icon_bearer_death_arrow_r90d", "b8074156bf1543d4a0c20e8b70cc2b49e257cdb5a49dc079e00fde9e016a1570",
              ("death_arrow",)),
    "melee": ("icon_bearer_death_melee_r91", "fdb638530a45993d3bc121a112456798d503139ff66f4a7c7f5832235e68df30",
              ("death_struck", "death_doubled")),
}
BLOCKS = [b for _s, _h, blocks in SCENES.values() for b in blocks]
SCENE = os.environ.get("ICON_BEARER_SCENE", "idle")
STEM, SHA, SCENE_BLOCKS = SCENES[SCENE]
BLEND = ROOT / STEM / f"{STEM}_LOCAL.blend"
INPUTS = tuple(f"art/icon_bearer/final_scenes/{s}/{s}_LOCAL.blend" for s, _h, _b in SCENES.values()) + tuple(
    f"art/icon_bearer/final_scenes/{s}/{n}" for s, _h, _b in SCENES.values() for n in ("receipt.json", "body_receipt.json")) + (
    "runtime/preview/tools/unit_icon_bearer_final.py", "art/icon_bearer/ANIMATION_CHECKLIST.json")
TEAM_NEUTRAL = 0.42
# Darkening of every team material (linear albedo factor), so the team cloth sits in the stock troops' range
# (author 2026-10-06: "The Black has to be BLACK. The blue looks like Sky Blue"); packed at mask strength 1.0 like
# the native sprites and the Hoplite. Calibrated against the vanilla Archer (review/sprites_r95/README.md).
TEAM_SCALE = float(os.environ.get("ICON_BEARER_TEAM_SCALE", "0.374"))
PRINT_MATERIAL = "IB_R39_Eagle_Gold_Print"     # the eagle photograph on the banner (alpha by shader)


def _prefix():
    """The scene's object prefix (IB_R86_Walk_ ...), from its cape display's name."""
    try:
        rep = json.loads((BLEND.parent / "receipt.json").read_text(encoding="utf-8"))
    except OSError:
        return "IB_"
    cape = next(r["object"] for r in rep["native_cloths"] if r["kind"] == "cape")
    return cape[: -len("Cape_Display")]


PFX = _prefix()
# left out of the ground shadow, as the earlier Icon Bearer atlas: the standard (a long line on the ground), the banner
# and its fittings (their shadows would lie apart from the pole's), and the flat blood pool
INPUTS += ('runtime/preview/tools/icon_bearer_spathion.py',
           'art/icon_bearer/review/spathion_install_r1/approved_r3_prop_meshes.blend',
           'art/icon_bearer/review/spathion_install_r1/asset.json',
           'art/icon_bearer/review/spathion_fit_r1/APPROVAL.json')
SHADOW_EXCLUDE = ("IB_Icon_Standard", "IB_Standard_Ornaments", "IB_R45_Conforming", PFX + "IB_Banner",
                  PFX + "IB_Standard_Side_Cloth", PFX + "Pendant", PFX + "Conforming", PFX + "Blood")
FACINGS = range(8)


def frames(block):
    """(phase, facing, in-between, slot); phase-major, so the eight facings of a sample share one frozen scene."""
    if block not in SCENE_BLOCKS:
        raise SystemExit(f"{block}: not in the {SCENE} scene ({', '.join(SCENE_BLOCKS)}); set ICON_BEARER_SCENE")
    if block == "walk":
        return [(p, f, alt, 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block == "run":
        return [(p, f, alt, 1472 + 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block in ("idle", "heal"):
        base = 632 if block == "idle" else 376
        return [(p, f, False, 8 * p + base + f) for p in range(1, 33) for f in FACINGS]
    base = {"death_arrow": 888, "death_struck": 1080, "death_doubled": 1272}[block]
    return [(p, f, False, 8 * p + base + f) for p in range(1, 25) for f in FACINGS]


class Posing:
    def __init__(self):
        import anim_cookbook as ac
        import icon_bearer_spathion
        self.gear_receipt = icon_bearer_spathion.apply()
        digest = hashlib.sha256(BLEND.read_bytes()).hexdigest()
        if digest != SHA:
            raise SystemExit(f"{BLEND}: SHA-256 {digest} is not the approved {SHA}")
        self.rep = json.loads((BLEND.parent / "receipt.json").read_text(encoding="utf-8"))
        self.body = json.loads((BLEND.parent / "body_receipt.json").read_text(encoding="utf-8"))
        assert self.rep["candidate_sha256"] == SHA
        self.sc = bpy.context.scene
        self.tt = bpy.data.objects["Shared_Humanoid_Height"]
        rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
        ac.play(rig, bpy.data.actions[self.rep["action"]])
        # the review render's cloth state: only this candidate's native cloths read their caches
        names = {r["object"] for r in self.rep["native_cloths"]}
        for o in bpy.data.objects:
            if o.get("collision_source"):
                o.hide_viewport = True
            for m in o.modifiers:
                if m.type == "CLOTH":
                    m.show_viewport = o.name in names
                    m.show_render = m.show_viewport
            if o.hide_render and any(m.type == "CLOTH" for m in o.modifiers):
                o.hide_viewport = True
        self.neutral_team()
        self.gpu()
        self.snaps, self.hidden, self.muted, self.key, self.print_cache = [], {}, [], None, {}

    def neutral_team(self):
        mats = bpy.data.materials
        for name in ("IB_Skirt_Solid_Team", "IB_Banner_Team", "IB_R41_Team_Wool"):
            mats[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (TEAM_NEUTRAL * TEAM_SCALE,) * 3 + (1,)
        for name in ("IB_R35_Team_Lower_Sleeves", "IB_R35_Team_Upper_Sleeves"):
            mats[name].node_tree.nodes[mats[name]["team_tint_node"]].inputs[1].default_value = (TEAM_SCALE,) * 3
        plume = mats["IB_Plume_Team_Horsehair"]
        tex = plume.node_tree.nodes["Principled BSDF"].inputs["Base Color"].links[0].from_node
        tex.image = bpy.data.images[dict(plume["team_images"])["neutral"]]
        nt = plume.node_tree
        dark = nt.nodes.new("ShaderNodeMix")
        dark.data_type, dark.blend_type = "RGBA", "MULTIPLY"
        dark.inputs["Factor"].default_value = 1.0
        dark.inputs[7].default_value = (TEAM_SCALE,) * 3 + (1,)
        bsdf = nt.nodes["Principled BSDF"]
        nt.links.new(tex.outputs["Color"], dark.inputs[6])
        nt.links.new(dark.outputs[2], bsdf.inputs["Base Color"])
        pad = bpy.data.materials.get("Varangian_Padded_Team")
        if pad is not None and pad.get("team_colour"):
            print("## padded team cloth left as authored (hidden under the lamellar)", flush=True)

    def gpu(self):
        """Cycles on the OptiX GPU at the shared config's samples (setup_render sets CPU; the image settings stay)."""
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        used = [d for d in prefs.devices if d.type == "OPTIX"]
        if not used:
            raise SystemExit("no OptiX device: refusing to change the render silently")
        for d in prefs.devices:
            d.use = d in used
        self.sc.cycles.device = "GPU"

    def time(self, block, phase, alt):
        """The scene frame (fractional) a sample shows."""
        if block in ("walk", "run", "idle", "heal"):
            a, b = self.rep["frames"]["review_cycle"]
            if block in ("walk", "run"):
                return a + (phase + (0.5 if alt else 0.0)) * (b - a) / 16
            return a + (phase - 1) * (b - a) / 32
        return self.body["frames"]["phase_frames"][phase - 1]

    def describe(self, block, phase, alt):
        extra = ", blood hidden (disease)" if block == "death_doubled" else ""
        return f"{STEM} frame {self.time(block, phase, alt):.4f}{extra}"

    def clear(self):
        for s in self.snaps:
            me = s.data
            bpy.data.objects.remove(s, do_unlink=True)
            bpy.data.meshes.remove(me)
        self.snaps = []
        for name, value in self.hidden.items():
            bpy.data.objects[name].hide_render = value
        self.hidden = {}
        for fc in self.muted:
            fc.mute = False
        self.muted = []

    def pose(self, block, phase, alt):
        key = (block, phase, alt)
        if key == self.key:
            return
        self.clear()
        self.tt.rotation_euler.z = 0.0
        t = self.time(block, phase, alt)
        self.sc.frame_set(int(math.floor(t)), subframe=t % 1)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        cols = set()

        def walk(lc, ok):
            ok = ok and not lc.exclude and not lc.collection.hide_render
            if ok:
                cols.add(lc.collection)
            for c in lc.children:
                walk(c, ok)
        walk(bpy.context.view_layer.layer_collection, True)
        tt_inv = self.tt.matrix_world.inverted()
        for o in list(bpy.data.objects):
            if o.type not in ("MESH", "CURVE") or o.hide_render or o.name == "Ground":
                continue
            if not any(c in cols for c in o.users_collection):
                continue
            if block == "death_doubled" and o.name == PFX + "Blood":
                continue
            ev = o.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            s = bpy.data.objects.new(o.name + "~frozen", me)
            self.sc.collection.objects.link(s)
            for i, slot in enumerate(o.material_slots):
                if slot.link == "OBJECT" and i < len(s.material_slots):
                    s.material_slots[i].link = "OBJECT"
                    s.material_slots[i].material = slot.material
            s.matrix_world = ev.matrix_world.copy()
            s.parent = self.tt
            s.matrix_parent_inverse = tt_inv
            if o.active_material and o.active_material.name == PRINT_MATERIAL:
                self.trim_print(o, me)
            self.snaps.append(s)
        # hide every original that rendered (or could, through keyed visibility) for this sample
        for o in bpy.data.objects:
            if o.type in ("MESH", "CURVE") and not o.name.endswith("~frozen"):
                ad = o.animation_data
                if ad and ad.action:
                    for fc in ad.action.fcurves:
                        if fc.data_path == "hide_render" and not fc.mute:
                            fc.mute = True
                            self.muted.append(fc)
                if not o.hide_render:
                    self.hidden[o.name] = False
                    o.hide_render = True
        bpy.context.view_layer.update()
        self.key = key

    def print_faces(self, o):
        """The eagle print's faces that show any eagle: its shader cuts the photograph's cream paper away
        (luminance through a Map Range into a Transparent/Principled mix). Fully transparent faces show nothing in the
        beauty, but the mask pass gives every face a flat opaque material, which would cover the banner's team field
        with black; so the frozen copy keeps only these faces (about 1 cm each, under one game pixel)."""
        if o.name in self.print_cache:
            return self.print_cache[o.name]
        import numpy as np
        nt = o.active_material.node_tree
        tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        mr = next(n for n in nt.nodes if n.type == "MAP_RANGE")
        mix = next(n for n in nt.nodes if n.type == "MIX_SHADER")
        assert mr.data_type == "FLOAT" and mr.interpolation_type == "LINEAR", (mr.data_type, mr.interpolation_type)
        transparent_first = any(l.from_node.type == "BSDF_TRANSPARENT" for l in mix.inputs[1].links)
        img = tex.image
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float64).reshape(h, w, 4)[..., :3]
        if img.colorspace_settings.name == "sRGB":
            px = np.where(px > 0.04045, ((px + 0.055) / 1.055) ** 2.4, px / 12.92)
        lum = px @ np.array([0.2126, 0.7152, 0.0722])
        f0, f1, t0, t1 = (mr.inputs[k].default_value for k in ("From Min", "From Max", "To Min", "To Max"))
        fac = t0 + (lum - f0) / (f1 - f0) * (t1 - t0)
        if mr.clamp:
            fac = np.clip(fac, min(t0, t1), max(t0, t1))
        opacity = fac if transparent_first else 1.0 - fac
        me = o.data
        uv = next(l for l in me.uv_layers if l.active_render).data
        co = np.empty(len(uv) * 2)
        uv.foreach_get("uv", co)
        co = co.reshape(-1, 2)
        if tex.extension == "REPEAT":
            co = co % 1.0
        ix = np.clip((co[:, 0] * w).astype(int), 0, w - 1)
        iy = np.clip((co[:, 1] * h).astype(int), 0, h - 1)
        corner = opacity[iy, ix]
        if tex.extension == "CLIP":
            corner = np.where((co < 0).any(1) | (co > 1).any(1), 1.0 if not transparent_first else 0.0, corner)
        keep = []
        for poly in me.polygons:
            idx = list(poly.loop_indices)
            c = co[idx].mean(0)
            cx, cy = min(int(c[0] * w), w - 1), min(int(c[1] * h), h - 1)
            if max(corner[idx].max(), opacity[cy, cx]) > 1e-3:
                keep.append(poly.index)
        self.print_cache[o.name] = set(keep)
        print(f"## print {o.name}: {len(keep)} of {len(me.polygons)} faces show the eagle", flush=True)
        return self.print_cache[o.name]

    def trim_print(self, o, me):
        import bmesh
        keep = self.print_faces(o)
        assert len(me.polygons) == len(o.data.polygons), "the print's evaluated topology differs from its mesh"
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
        bm.to_mesh(me)
        bm.free()

    def face(self, block, facing):
        self.tt.rotation_euler.z = math.radians((3 - facing) * 45)

    def restore(self):
        self.clear()
        self.key = None
        self.tt.rotation_euler.z = 0.0
