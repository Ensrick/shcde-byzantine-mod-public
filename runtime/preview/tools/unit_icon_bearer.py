"""The Icon Bearer on the Bedouin healer carrier, one private identity atlas, for render_unit_sprites.py.

Sources, all read only and as committed (git HEAD, or the commit UNIT_ICON_BEARER_REV names: the owner may be
mid-change in the working copy; the .blend is opened and never saved): hoplite-actions' Icon Bearer
(art/icon_bearer/). The outfit is the one
ib_common.OUTFIT names; only the states whose data/<state>.json was made on that outfit ("base") are blocks, so
the atlas never mixes two looks (a state still on an older outfit is left out until it is re-made). The scene
is set up the way every Icon Bearer builder sets it up (ib_walk.build, ib_idle.main, ib_bless.main): the B3
kit's context and base stance, the hands, the spathion and scabbard attached to the pelvis on the base stance,
and the icon standard (ib_common.build_icon). Every frame is posed from the JSON rows (body bones, root and
pelvis locations, the state's digits) with the icon at its armature-space matrix, as the builders' render hook
places it. (The blessing's open right hand is in its data from 1a8e150 on.)

Slots (art/hoplite/CARRIER_BEDOUIN_HEALER.md; slot = image - 1):
  walk   8 x phase + facing, phases 0-15, with the in-betweens (x): 0-127
  bless  the heal (state 7): 8 x phase + 376 + facing, phases 1-32: 384-639
  idle   8 x phase + 632 + facing, phases 1-32: 640-895
  run    1472 + 8 x phase + facing, with x: 1472-1599 (what an ordinary move order shows)
Not yet built by hoplite-actions: the deaths (896-1471); 128-383 are never requested. ByzantineUnits keeps
the native frame for every slot the atlas lacks.

Button picture (system Python, after the atlas is built):
  py -3.13 runtime/preview/tools/unit_icon_bearer.py buttons [atlas root]
writes <root>/IconBearer/button.png from the idle's phase 1, facing 2.
"""
import json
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
# state: (data file, action for phases, action for in-betweens or None)
STATES = {"walk": ("walk", "Icon_Bearer_Walk_Phases", "Icon_Bearer_Walk_X"),
          "run": ("run", "Icon_Bearer_Run_Phases", "Icon_Bearer_Run_X"),
          "idle": ("idle", "Icon_Bearer_Idle_Phases", None),
          "bless": ("bless", "Icon_Bearer_Bless_Phases", None)}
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


def data(name):
    """data/<name>.json as committed (None when not committed)."""
    if name not in _DATA:
        text = committed(f"art/icon_bearer/data/{name}.json")
        _DATA[name] = json.loads(text) if text else None
    return _DATA[name]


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
INPUTS = ((str(BLEND.relative_to(REPO)).replace("\\", "/"),)
          + tuple(f"art/icon_bearer/data/{STATES[s][0]}.json" for s in BLOCKS)
          + ("art/icon_bearer/ib_common.py", "art/varangian/b3/var_common.py", "art/hoplite/actions/b1_common.py",
             "art/hoplite/actions/b2_common.py", "art/hoplite/actions/b3_common.py"))
# left out of the ground shadow: the 1.62 m icon pole, whose shadow would lie on the ground as a long line (the
# Hoplite pipeline leaves out its spear for the same reason)
SHADOW_EXCLUDE = ("IB_Icon_Standard",)


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block not in BLOCKS:
        raise SystemExit(f"{block}: not an Icon Bearer block on {BLEND.name} ({', '.join(BLOCKS) or 'none'}; "
                         f"left out: {LEFT_OUT})")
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


class Posing:
    """Poses one frame from the JSON data on the builders' scene; the .blend is never saved."""

    def __init__(self):
        ib = _ib_common()
        b1, vc = ib.b1, ib.vc
        ctx = b1.Ctx()
        assert ctx.uniform, f"{BLEND.name} is not the uniform-scale base"
        refs = b1.references(ctx)
        body = vc.Body(ctx, refs)
        ib.setup(ctx)
        b1.apply_pose(ctx, body.base)
        self.sword = ib.attach_sword(ctx)
        self.icon = ib.build_icon(ctx)
        self.rig = ctx.rig
        if self.rig.animation_data:
            self.rig.animation_data.action = None
        self.data = {s: data(STATES[s][0]) for s in BLOCKS}
        as_lists = lambda d: {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in d.items()}  # noqa: E731
        for s, d in self.data.items():        # the kit the data was made with is the kit built here
            if d["meta"].get("icon") and as_lists(ib.ICON) != as_lists(d["meta"]["icon"]):
                raise SystemExit(f"{s}: its icon {d['meta']['icon']} is not ib_common's {ib.ICON}")
        print(f"## outfit {BLEND.name}: blocks {BLOCKS}; left out {LEFT_OUT or 'none'}", flush=True)
        self.covered = {}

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
        digits = self.data[block]["digit_pose_wxyz"]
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
        self.icon.matrix_world = self.rig.matrix_world @ matrix(a["props_armature_space"]["icon"][i])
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
