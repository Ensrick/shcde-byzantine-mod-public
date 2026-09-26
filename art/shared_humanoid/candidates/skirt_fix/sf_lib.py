"""Shared helpers for the tunic-skirt fix candidate (Blender 4.4, headless).

BASE = the uniform-scale spearman candidate (standing pose = rest, every scale 1). It is only read.
The validation states are hoplite-actions' B2 builds (art/hoplite/actions/b2/*.json), keyed on BASE
itself. (Round 1 used the B1 builds world-matched onto BASE; see git history.)
"""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
REPO = ART.parent
TOOLS = ART / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import anim_cookbook as ac  # noqa: E402
import gear_kit as gk  # noqa: E402

BASE = ART / "shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"
CANDIDATE = HERE / "Byzantine_Spearman_SkirtFix_CANDIDATE.blend"
ASSETS = ART / "shared_humanoid/assets"
B2_DIR = ART / "hoplite/actions/b2"
OUT = HERE / "out"
REVIEW = HERE / "review"
PANELS = REVIEW / "_panels"

RIG, HEIGHT = "Shared_Humanoid_CC0_Rig", "Shared_Humanoid_Height"
BODY, LINER = "Male_Peasant_Body", "Byzantine_Mail_Front_Slit_Liner"
LEGS, FEET = "Male_Peasant_Legs", "Male_Peasant_Feet"
GROUND_Z = -0.004
FPS = 30
GAME_PPM = 57.37                      # B2's game scale (px per m at true size)
# Props are released or restaged per state in B2; they are hidden in every skirt check and render.
PROPS = ("Byzantine_Right_Hand_Spear", "Byzantine_Left_Forearm_Shield", "Shield_Leather_Forearm_Band",
         "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet")

# state -> (b2 json, action, loop). idle and walk are full frame runs (baked, filtered); the rest are
# the carrier's phase lists. death_back_arrow is left out: its body keys equal death_back's.
STATES = {
    "idle": ("idle.json", "Hoplite_B2_Idle", True),
    "walk": ("walk.json", "Hoplite_B2_Walk", True),
    "idle_phases": ("idle.json", "Hoplite_B2_Idle_Phases", False),
    "walk_phases": ("walk.json", "Hoplite_B2_Walk_Phases", True),
    "walk_x": ("walk.json", "Hoplite_B2_Walk_X", True),
    "melee": ("melee.json", "Hoplite_B2_Melee_Level_Phases", False),
    "melee_up": ("melee_up.json", "Hoplite_B2_Melee_Up_Phases", False),
    "melee_down": ("melee_down.json", "Hoplite_B2_Melee_Down_Phases", False),
    "death_back": ("death_back.json", "Hoplite_B2_Death_Back_Phases", False),
    "death_forward": ("death_forward.json", "Hoplite_B2_Death_Forward_Phases", False),
    "sit": ("sit.json", "Hoplite_B2_Sit_Phases", False),
    "dig": ("dig.json", "Hoplite_B2_Dig_Phases", True),
    "celebrate": ("celebrate.json", "Hoplite_B2_Celebrate_Phases", False),
}
CONTINUOUS = ("idle", "walk")          # full frame runs: measured as baked (solved, then filtered)


def log(*args):
    print("##", *args, flush=True)


def rel(path):
    return Path(path).resolve().relative_to(REPO).as_posix()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, default=float) + "\n", encoding="utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def script_args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


# --------------------------------------------------------------------------- poses

def body_bones(rig):
    """The 65 source bones (skirt helper bones, when present, are excluded)."""
    return [b.name for b in rig.data.bones if not b.name.startswith("skirt_")]


def pose_array(rig, names):
    """(n, 7): quaternion wxyz + location of each bone's matrix_basis."""
    out = np.zeros((len(names), 7))
    for i, n in enumerate(names):
        pb = rig.pose.bones[n]
        out[i, :4] = list(pb.rotation_quaternion)
        out[i, 4:] = list(pb.location)
    return out


def apply_pose_array(rig, names, arr, update=True):
    ad = rig.animation_data
    if ad and ad.action:
        ad.action = None
    for i, n in enumerate(names):
        pb = rig.pose.bones[n]
        pb.rotation_quaternion = arr[i, :4]
        pb.location = arr[i, 4:]
        pb.scale = (1.0, 1.0, 1.0)
    if update:
        bpy.context.view_layer.update()


def reset_pose(rig):
    ad = rig.animation_data
    if ad and ad.action:
        ad.action = None
    for pb in rig.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


def load_poses(path=None):
    """{state: (names, (F, n, 7) array, meta)} from out/poses.npz."""
    path = path or OUT / "poses.npz"
    data = np.load(path, allow_pickle=False)
    meta = load_json(Path(path).with_suffix(".json"))
    names = [str(x) for x in data["bone_names"]]
    return {s: (names, data[f"{s}::pose"], meta["states"][s]) for s in meta["states"]}, meta


# --------------------------------------------------------------------------- meshes

def world_co(obj):
    return gk.world_mesh(obj)[0]


def solid_meshes(rig):
    """Every mesh that deforms with or is parented to the rig, minus props, the liner and the helmet
    is kept (it lands on the ground in the deaths)."""
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name in PROPS or o.name == LINER:
            continue
        if o.parent is rig:
            out.append(o)
    return sorted(out, key=lambda o: o.name)


def hide_props(visible=False):
    for n in PROPS:
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = not visible
            o.hide_viewport = not visible
