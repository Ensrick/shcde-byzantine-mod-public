"""The Icon Bearer on the Bedouin healer carrier, one private identity atlas, for render_unit_sprites.py.

Sources, all read only and as committed (git HEAD, or the commit UNIT_ICON_BEARER_REV names: the owner may be
mid-change in the working copy; the .blend is opened and never saved): hoplite-actions' Icon Bearer
(art/icon_bearer/) and icon-helper's deaths (art/icon_bearer/deaths/). The outfit is the one ib_common.OUTFIT
names; only the states whose data was made on that outfit ("base") are blocks, so the atlas never mixes two
looks (a state still on an older outfit is left out until it is re-made). The scene is set up the way every
Icon Bearer builder sets it up (ib_walk.build, ib_idle.main, ib_bless.main, ib_deaths.main): the B3 kit's
context and base stance, the hands, the spathion and scabbard attached to the pelvis on the base stance, and
the icon standard (ib_common.build_icon); the deaths add ib_deaths' arrow and blood pool. Every frame is posed
from the JSON rows (body bones, root and pelvis locations, the digits) with the props at their armature-space
matrices, as the builders' render hooks place them: in the deaths the icon, the spathion, the scabbard, the
arrow and the pool (shown from its phase), and the digits per frame over the hands' base (the idle's). From
icon-helper's fab89bd the standard carries a cloth banner (IB_Banner, a child of the standard), shaped per frame
from the data's lattice nodes (ib_common.pose_banner); its field is team colour (material IB_Banner_Team), so the
atlas is built with build_identity.ps1 -TeamColour.

Slots (art/hoplite/CARRIER_BEDOUIN_HEALER.md; slot = image - 1):
  walk           8 x phase + facing, phases 0-15, with the in-betweens (x): 0-127
  bless          the heal (state 7): 8 x phase + 376 + facing, phases 1-32: 384-639
  idle           8 x phase + 632 + facing, phases 1-32: 640-895
  death_arrow    state 111: 8 x phase + 888 + facing, phases 1-24: 896-1087
  death_struck   states 114-116: 8 x phase + 1080 + facing: 1088-1279
  death_doubled  state 113: 8 x phase + 1272 + facing: 1280-1471
  run            1472 + 8 x phase + facing, with x: 1472-1599 (what an ordinary move order shows)
128-383 are never requested. ByzantineUnits keeps the native frame for every slot the atlas lacks.

Button picture (system Python, after the atlas is built):
  py -3.13 runtime/preview/tools/unit_icon_bearer.py buttons [atlas root]
writes <root>/IconBearer/button.png from the idle's phase 1, facing 2.
"""
import json
import math
import os
import re
import subprocess
import sys
import types
from pathlib import Path

try:
    import bpy
    from mathutils import Matrix, Quaternion, Vector
except ImportError:          # unit_info.py and the button picture run in system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "art" / "icon_bearer"
UNIT = "IconBearer"
FILE = "body_bedouin_healer"
MAX_SLOT = 1599              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
# state: (data file under art/icon_bearer/, action for phases, action for in-betweens or None)
STATES = {"walk": ("data/walk.json", "Icon_Bearer_Walk_Phases", "Icon_Bearer_Walk_X"),
          "run": ("data/run.json", "Icon_Bearer_Run_Phases", "Icon_Bearer_Run_X"),
          "idle": ("data/idle.json", "Icon_Bearer_Idle_Phases", None),
          "bless": ("data/bless.json", "Icon_Bearer_Bless_Phases", None),
          "death_arrow": ("deaths/data/deaths.json", "Icon_Bearer_Death_Arrow", None),
          "death_struck": ("deaths/data/deaths.json", "Icon_Bearer_Death", None),
          "death_doubled": ("deaths/data/deaths.json", "Icon_Bearer_Death_Doubled", None)}
DEATH_BASE = {"death_arrow": 888, "death_struck": 1080, "death_doubled": 1272}     # 8 x phase + base + facing
FACINGS = range(8)
BUTTON_SLOT = 8 * 1 + 632 + 2    # idle phase 1, facing 2


# the commit read: HEAD, or one pinned by UNIT_ICON_BEARER_REV so a render and its build read the same commit
# while the owner keeps committing
REV = os.environ.get("UNIT_ICON_BEARER_REV", "HEAD")


def committed(rel):
    """A file's text as committed (at REV), or None when REV has no such file."""
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{REV}:{rel}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


_DATA = {}


def data(rel):
    """art/icon_bearer/<rel> (a data .json) as committed (None when not committed)."""
    if rel not in _DATA:
        text = committed(f"art/icon_bearer/{rel}")
        _DATA[rel] = json.loads(text) if text else None
    return _DATA[rel]


def _outfit():
    """The outfit REV's ib_common.OUTFIT names, from art/icon_bearer/ or art/outfits/, committed and unchanged."""
    m = re.search(r'^OUTFIT = .*"([^"]+\.blend)"\s*$', committed("art/icon_bearer/ib_common.py"), re.M)
    if not m:
        raise SystemExit("ib_common.py no longer names its OUTFIT as a .blend: check how the outfit is chosen")
    name = m.group(1)
    found = [p for p in (FOLDER / name, REPO / "art" / "outfits" / name) if p.is_file()]
    if len(found) != 1:
        raise SystemExit(f"{name}: expected in exactly one of art/icon_bearer/ and art/outfits/, found {found}")
    rel = str(found[0].relative_to(REPO)).replace("\\", "/")
    dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", rel], capture_output=True,
                           check=True).stdout.decode("utf-8").strip()
    if dirty:
        raise SystemExit(f"{rel} is not committed or has local changes: {dirty}")
    return found[0]


BLEND = _outfit()
# the states made on this outfit; the others wait for their re-make
BLOCKS = [s for s, (d, _p, _x) in STATES.items() if data(d) and data(d)["base"] == BLEND.name]
LEFT_OUT = {s: (data(d)["base"] if data(d) else "not committed") for s, (d, _p, _x) in STATES.items()
            if s not in BLOCKS}
# INPUTS[0] is the .blend; the others are what every frame is posed or built from
INPUTS = tuple(dict.fromkeys(
    (str(BLEND.relative_to(REPO)).replace("\\", "/"),)
    + tuple(f"art/icon_bearer/{STATES[s][0]}" for s in BLOCKS)
    + ("art/icon_bearer/data/idle.json", "art/icon_bearer/ib_common.py", "art/varangian/b3/var_common.py",
       "art/hoplite/actions/b1_common.py", "art/hoplite/actions/b2_common.py", "art/hoplite/actions/b3_common.py")
    + (("art/icon_bearer/deaths/ib_deaths.py", "art/icon_bearer/deaths/ibd_common.py")
       if any(s in DEATH_BASE for s in BLOCKS) else ())))
# left out of the ground shadow: the 1.62 m icon pole, whose shadow would lie on the ground as a long line (the
# Hoplite pipeline leaves out its spear for the same reason), the banner hung from its crossbar (its shadow would lie
# apart from the pole's), and the flat blood pool
SHADOW_EXCLUDE = ("IB_Icon_Standard", "IB_Banner", "IB_Blood")


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block not in BLOCKS:
        raise SystemExit(f"{block}: not an Icon Bearer block on {BLEND.name} ({', '.join(BLOCKS) or 'none'}; "
                         f"left out: {LEFT_OUT})")
    if block in DEATH_BASE:
        return [(p, f, False, 8 * p + DEATH_BASE[block] + f) for p in range(1, 25) for f in FACINGS]
    if block == "walk":
        return [(p, f, alt, 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block == "run":
        return [(p, f, alt, 1472 + 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block == "bless":
        return [(p, f, False, 8 * p + 376 + f) for p in range(1, 33) for f in FACINGS]
    if block == "idle":
        return [(p, f, False, 8 * p + 632 + f) for p in range(1, 33) for f in FACINGS]
    raise SystemExit(f"{block}: not an Icon Bearer block ({', '.join(BLOCKS)})")


def _ib_common():
    """ib_common as committed, with its real path as __file__ so its own paths resolve."""
    mod = types.ModuleType("ib_common")
    mod.__file__ = str(FOLDER / "ib_common.py")
    sys.modules["ib_common"] = mod
    exec(compile(committed("art/icon_bearer/ib_common.py"), mod.__file__, "exec"), mod.__dict__)
    return mod


def matrix(rows):
    flat = [v for row in rows for v in row] if isinstance(rows[0], list) else list(rows)
    return Matrix([flat[0:4], flat[4:8], flat[8:12], flat[12:16]])


def arrow_mesh(d2):
    """ib_deaths.make_arrow's arrow, its mesh as make_arrow builds it (b2_death's B2 arrow: a six-sided shaft along
    +Z from the origin, three vanes by the nock), named IB_Arrow."""
    import bmesh
    bm = bmesh.new()
    r, length, ring = d2.ARROW["radius"], d2.ARROW["length"], 6
    bottom = [bm.verts.new((r * math.cos(2 * math.pi * j / ring), r * math.sin(2 * math.pi * j / ring), 0.0))
              for j in range(ring)]
    top = [bm.verts.new((v.co.x, v.co.y, length)) for v in bottom]
    for j in range(ring):
        bm.faces.new((bottom[j], bottom[(j + 1) % ring], top[(j + 1) % ring], top[j]))
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    shaft_faces = len(bm.faces)
    vane_len, vane_h = d2.ARROW["vane"]
    for j in range(3):
        a = 2 * math.pi * j / 3
        dv = Vector((math.cos(a), math.sin(a), 0.0))
        z0, z1 = length - 0.02 - vane_len, length - 0.02
        bm.faces.new([bm.verts.new(dv * r + Vector((0, 0, z0))), bm.verts.new(dv * r + Vector((0, 0, z1))),
                      bm.verts.new(dv * (r + vane_h) + Vector((0, 0, z1 - 0.02))),
                      bm.verts.new(dv * (r + vane_h) + Vector((0, 0, z0 + 0.03)))])
    mesh = bpy.data.meshes.new("IB_Arrow")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(d2.material("B2_Arrow_Shaft", (0.52, 0.38, 0.22, 1.0)))
    mesh.materials.append(d2.material("B2_Arrow_Fletching", (0.86, 0.85, 0.80, 1.0)))
    for f in mesh.polygons:
        f.material_index = 0 if f.index < shaft_faces else 1
    arrow = bpy.data.objects.new("IB_Arrow", mesh)
    bpy.context.scene.collection.objects.link(arrow)
    return arrow


class Posing:
    """Poses one frame from the JSON data on the builders' scene; the .blend is never saved."""

    def __init__(self):
        ib = _ib_common()
        self.ib = ib                            # its pose_banner and banner_row shape the banner per frame
        b1, vc = ib.b1, ib.vc
        ctx = b1.Ctx()
        assert ctx.uniform, f"{BLEND.name} is not the uniform-scale base"
        refs = b1.references(ctx)
        body = vc.Body(ctx, refs)
        ib.setup(ctx)
        b1.apply_pose(ctx, body.base)
        self.sword = ib.attach_sword(ctx)                          # (spathion, scabbard), on the pelvis
        self.sword_basis = {o: o.matrix_basis.copy() for o in self.sword}
        self.icon = ib.build_icon(ctx)
        self.ctx, self.stance = ctx, body.base
        self.rig = ctx.rig
        if self.rig.animation_data:
            self.rig.animation_data.action = None
        self.data = {s: data(STATES[s][0]) for s in BLOCKS}
        # the hands' base (ib_common.setup's digits, which every state but the blessing saves): under the deaths'
        # per-frame digits, as the deaths builder's apply_pose sets them before its hook
        self.hand_base = data(STATES["idle"][0])["digit_pose_wxyz"]
        as_lists = lambda d: {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in d.items()}  # noqa: E731
        for s, d in self.data.items():        # the kit the data was made with is the kit built here
            if d["meta"].get("icon") and as_lists(ib.ICON) != as_lists(d["meta"]["icon"]):
                raise SystemExit(f"{s}: its icon {d['meta']['icon']} is not ib_common's {ib.ICON}")
        print(f"## outfit {BLEND.name}: blocks {BLOCKS}; left out {LEFT_OUT or 'none'}", flush=True)
        self.death_props = None
        self.covered = {}

    def deaths_kit(self):
        """ib_deaths' arrow and blood pool (their meshes do not depend on the pose they are built on; every frame
        places them from the data). The pool is ib_deaths.make_blood's; the arrow is make_arrow's mesh, made here
        because make_arrow needs the trunk tables its main() fills first."""
        if self.death_props is None:
            sys.path.insert(0, str(FOLDER / "deaths"))
            import ib_deaths as ibd
            blood = ibd.make_blood(self.ctx, self.stance)[0]
            arrow = arrow_mesh(ibd.d2)
            arrow.parent = self.rig                 # turned with the body, like the icon
            blood.hide_render = arrow.hide_render = True
            self.death_props = {"arrow": arrow, "blood": blood}
        return self.death_props

    def action(self, block, phase, alt):
        _d, phases, xs = STATES[block]
        a = self.data[block]["actions"][xs if alt else phases]
        return (xs if alt else phases), a, a["frames"].index(phase)

    def describe(self, block, phase, alt):
        return self.action(block, phase, alt)[0]

    def restore(self):
        pass

    def pose(self, block, phase, alt):
        _name, a, i = self.action(block, phase, alt)
        bones = self.rig.pose.bones
        death = block in DEATH_BASE
        digits = dict(self.hand_base if death else self.data[block]["digit_pose_wxyz"])
        if death:
            digits.update({n: rows[i] for n, rows in a["digit_pose_by_frame_wxyz"].items()})
        for bone, rows in a["rotation_quaternion"].items():
            bones[bone].rotation_quaternion = Quaternion(rows[i])
        for bone, rows in a["location"].items():
            bones[bone].location = Vector(rows[i])
        for bone, q in digits.items():
            bones[bone].rotation_quaternion = Quaternion(q)
        if block not in self.covered:           # once per state: every rig bone must be set by the data
            left = sorted(set(b.name for b in bones) - set(a["rotation_quaternion"]) - set(digits))
            self.covered[block] = left
            print(f"## {block}: rig bones not set by the data: {left or 'none'}", flush=True)
        bpy.context.view_layer.update()
        mw, props = self.rig.matrix_world, a["props_armature_space"]
        self.icon.matrix_world = mw @ matrix(props["icon"][i])
        # the cloth banner (icon-helper, fab89bd): its lattice nodes per frame from the data ("banner_nodes_icon_space"),
        # at rest where a state has none
        self.ib.pose_banner(self.icon, self.ib.banner_row(a, i))
        if death:                               # the spathion and scabbard leave the pelvis; the arrow, the pool
            kit = self.deaths_kit()
            sword, scabbard = self.sword
            sword.matrix_world = mw @ matrix(props["sword"][i])
            scabbard.matrix_world = mw @ matrix(props["scabbard"][i])
            kit["arrow"].hide_render = "arrow" not in props
            if "arrow" in props:
                kit["arrow"].matrix_world = mw @ matrix(props["arrow"][i])
            kit["blood"].hide_render = not a["blood_visible"][i]
            kit["blood"].matrix_world = mw @ matrix(a["blood_armature_space"][i])
        else:                                   # back on the pelvis where attach_sword put them; no death props
            for o, basis in self.sword_basis.items():
                o.matrix_basis = basis
            for o in (self.death_props or {}).values():
                o.hide_render = True
        bpy.context.view_layer.update()


def buttons(root):
    """The Map Editor picture: a 96 x 76 window over the upper body and the icon of BUTTON_SLOT's frame."""
    import csv
    from PIL import Image
    folder = root / UNIT / FILE
    rows = {(int(r["slot"]), int(r["alt"])): r for r in
            csv.DictReader(open(folder / "frames.tsv", encoding="utf-8"), delimiter="\t")}
    r = rows[(BUTTON_SLOT, 0)]
    page = Image.open(folder / f"page{r['page']}.png").convert("RGBA")
    x, y, w, h = int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])
    top = page.height - (y + h)
    frame = page.crop((x, top, x + w, top + h))
    px, py = float(r["pivot_x"]) * w, h - float(r["pivot_y"]) * h            # the feet, from the top-left
    left, top = round(px - 48), round(py - BUTTON_TOP)
    canvas = Image.new("RGBA", (96, 76), (0, 0, 0, 0))
    canvas.alpha_composite(frame, dest=(max(-left, 0), max(-top, 0)), source=(max(left, 0), max(top, 0)))
    out = root / UNIT / "button.png"
    if out.exists():
        n = 1
        while out.with_name(f"button.bak.v{n}.png").exists():
            n += 1
        out.rename(out.with_name(f"button.bak.v{n}.png"))
    canvas.save(out)
    print(f"{UNIT}: {out} from slot {BUTTON_SLOT}")


BUTTON_TOP = 128             # the window's top, px above the feet: the icon's panel just inside it

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "buttons":
    buttons(Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "runtime" / "preview" / "out" / "identity_units")
