"""Shared helpers for the tunic-skirt fix candidate (Blender 4.4, headless).

BASE = the uniform-scale spearman candidate (standing pose = rest, every scale 1). It is only read.
The validation states come from hoplite-actions' B1 builds (art/hoplite/actions/b1/*.json, made on
shared_humanoid.blend and world-matched onto BASE here). Dig and celebrate are there twice: B1's
phase lists, and the raw UAL donors retargeted onto BASE with anim_cookbook.retarget_action (full
frame runs, which check the bake's temporal filter; B1 had not built these two when this started).
"""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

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
B1_DIR = ART / "hoplite/actions/b1"
OUT = HERE / "out"
REVIEW = HERE / "review"
PANELS = REVIEW / "_panels"

RIG, HEIGHT = "Shared_Humanoid_CC0_Rig", "Shared_Humanoid_Height"
BODY, LINER = "Male_Peasant_Body", "Byzantine_Mail_Front_Slit_Liner"
LEGS, FEET = "Male_Peasant_Legs", "Male_Peasant_Feet"
GROUND_Z = -0.004
CONTACT_Z = GROUND_Z + 0.001          # a planted sole rests 1 mm above the review ground (as in B1)
FPS = 30
# Props are released or restaged per state in B2; they are hidden in every skirt check and render.
PROPS = ("Byzantine_Right_Hand_Spear", "Byzantine_Left_Forearm_Shield", "Shield_Leather_Forearm_Band",
         "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet")

# state -> source. B1 = hoplite-actions' saved build (world-matched); RAW = UAL donor retargeted here.
STATES = {
    "idle": ("B1", "Hoplite_B1_Idle", True),
    "walk": ("B1", "Hoplite_B1_Walk", True),
    "melee": ("B1", "Hoplite_B1_Melee_Phases", False),
    "death_back": ("B1", "Hoplite_B1_Death_Back", False),
    "death_forward": ("B1", "Hoplite_B1_Death_Forward", False),
    "sit": ("B1", "Hoplite_B1_Sit_Down", False),
    "sit_loop": ("B1", "Hoplite_B1_Sit_Phases", False),
    "dig": ("RAW", ("UAL2", "Farm_Harvest", 0, 70), True),
    "celebrate": ("RAW", ("UAL2", "Yes", 0, 43), False),
    "death_back_phases": ("B1", "Hoplite_B1_Death_Back_Phases", False),
    "death_forward_phases": ("B1", "Hoplite_B1_Death_Forward_Phases", False),
    "walk_phases": ("B1", "Hoplite_B1_Walk_Phases", True),
    "idle_phases": ("B1", "Hoplite_B1_Idle_Phases", False),
    "dig_phases": ("B1", "Hoplite_B1_Dig_Phases", True),
    "celebrate_phases": ("B1", "Hoplite_B1_Celebrate_Phases", False),
}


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


# --------------------------------------------------------------------------- rig tables and maths


class RigInfo:
    """Rest tables of the open rig (parent-first bone order)."""

    def __init__(self, rig, only=None):
        bones = rig.data.bones
        names = [b.name for b in sorted(bones, key=lambda b: len(b.parent_recursive))]
        self.names = [n for n in names if only is None or n in only]
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        self.children = {b.name: [c.name for c in b.children] for b in bones}
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.rest_len = {b.name: b.length for b in bones}
        self.rest_rel = {n: (self.rest[self.parent[n]].inverted() @ self.rest[n]) if self.parent[n]
                         else self.rest[n].copy() for n in self.rest}

    def descendants(self, name):
        out, stack = [], list(self.children[name])
        while stack:
            n = stack.pop()
            out.append(n)
            stack.extend(self.children[n])
        return out


def frame3(primary, secondary, primary_axis="Y", secondary_axis="X"):
    return gk.frame((0.0, 0.0, 0.0), primary, secondary, primary_axis, secondary_axis).to_3x3()


def aim_rotation(a_local, x_local, d_world, x_world):
    """Rotation turning a_local onto d_world, twisted so x_local goes to x_world (us_lib method)."""
    return frame3(d_world, x_world) @ frame3(a_local, x_local).transposed()


def kabsch(local_vectors, world_vectors):
    a = np.array([tuple(v) for v in local_vectors], dtype=np.float64)
    b = np.array([tuple(v) for v in world_vectors], dtype=np.float64)
    u, _s, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
    return Matrix([list(map(float, row)) for row in r])


def solve_world(R, old, rigid):
    """Armature-space bone matrices that world-match one old frame (uniform_scale build_candidate
    method, literal variant): root and pelvis heads take the old heads; each bone aims at its single
    child's old joint (a leaf at its old tail) with the twist from the old X axis; a bone with several
    children takes the least-squares rotation onto them; `rigid` bones keep their rest relation."""
    G = {}
    for n in R.names:
        p = R.parent[n]
        chain = G[p] @ R.rest_rel[n] if p else R.rest[n]
        head = old[n][0] if (p is None or n == "pelvis") else chain.translation
        kids = [k for k in R.children[n] if k in old]
        if n in rigid:
            rot = chain.to_3x3()
        elif p is None:
            rot = aim_rotation(Vector((0.0, R.rest_len[n], 0.0)), Vector((1, 0, 0)), old[n][1] - old[n][0], old[n][2])
        elif len(kids) >= 2:
            rot = kabsch([R.rest_rel[k].translation for k in kids], [old[k][0] - head for k in kids])
        else:
            a_local, target = Vector((0.0, R.rest_len[n], 0.0)), old[n][1]
            if kids and R.rest_rel[kids[0]].translation.length > 1e-4:
                a_local, target = R.rest_rel[kids[0]].translation, old[kids[0]][0]
            rot = aim_rotation(a_local, Vector((1, 0, 0)), target - head, old[n][2])
        G[n] = Matrix.Translation(head) @ rot.to_4x4()
    return G


def basis_of(R, G, n):
    p = R.parent[n]
    return ((G[p] @ R.rest_rel[n]) if p else R.rest[n]).inverted() @ G[n]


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


def parent_frame(rig, name):
    pb = rig.pose.bones[name]
    b = rig.data.bones[name]
    rel_ = b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local.copy()
    return (pb.parent.matrix @ rel_) if pb.parent else rel_


def pelvis_shift_local(rig, dz_world):
    """Pelvis local location change that moves it dz_world metres in world Z."""
    arm = rig.matrix_world.inverted().to_3x3() @ Vector((0.0, 0.0, dz_world))
    return parent_frame(rig, "pelvis").to_3x3().inverted() @ arm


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
