"""Cataphract-only mount choice for the private Kenchoo/Naminoff test.

The proof blend is deliberately kept in its ignored candidate work folder.  No
source model or derived texture is copied into the repository by this loader.
"""

import os
import hashlib
import json
import subprocess
import sys
import types
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix


PROOF = (Path(__file__).resolve().parents[2] / "horse" / "candidates" /
         "kenchoo_composite" / "_work" / "kenchoo_cc0_geared_PROOF.blend")
REPO = Path(__file__).resolve().parents[3]
# This is the reviewed Cataphract state code.  Loading its git blob keeps the
# horse candidate deterministic while another art session edits cat_common.py.
PINNED_COMMIT = "f7cb2e0398c97b33f2be745f20546af10d6e936c"
PINNED_COMMON = "art/cataphract/b3/cat_common.py"
OTHER_STATE_SOURCES = (
    "runtime/preview/tools/unit_cataphract.py",
    "art/cataphract/b3/cat_ride.py",
    "art/cataphract/b3/cat_idle.py",
    "art/cataphract/b3/cat_celebrate.py",
    "art/cataphract/b3/melee/cat_melee.py",
    "art/cataphract/b3/deaths/cat_deaths.py",
)
BODY = "Kenchoo_Body_CC0_Gaits_PROOF"
EYES = ("Kenchoo_Sphere", "Kenchoo_Sphere.001")
GEAR = tuple(f"Naminoff_Gear_{n:02d}" for n in range(1, 9))
ACTION_ALIASES = {
    "Horse_Walk": "Kenchoo_Proof_Walk_Registered",
    "Horse_Canter": "Kenchoo_Proof_Canter_Registered",
    "Horse_Gallop": "Kenchoo_Proof_Gallop_Registered",
}
CALIBRATION = Path(__file__).resolve().parent / "_work" / "kenchoo_ride_calibration.json"


def selected():
    return os.environ.get("CAT_HORSE", "").lower() == "kenchoo"


def proof_sha256():
    return hashlib.sha256(PROOF.read_bytes()).hexdigest()


def git_blob(relative):
    return subprocess.check_output(("git", "show", f"{PINNED_COMMIT}:{relative}"), cwd=REPO)


def frozen_common():
    """Import the reviewed Cataphract common module from a fixed git object."""
    source = git_blob(PINNED_COMMON)
    path = REPO / PINNED_COMMON
    module = types.ModuleType("cat_common")
    module.__file__ = str(path)  # preserve ART/HERE lookups in the original code
    sys.modules["cat_common"] = module
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module


def check_state_sources():
    """Refuse mixed state versions across the movement and death processes."""
    for relative in OTHER_STATE_SOURCES:
        if (REPO / relative).read_bytes() != git_blob(relative):
            raise RuntimeError(f"Kenchoo source pin changed: {relative}; review before rendering")


def freeze_inputs(inputs):
    """Record the on-disk inputs that a live candidate render may read.

    cat_common is deliberately excluded because this candidate executes the
    fixed git blob above instead of the concurrently edited working file.
    """
    paths = set(inputs) | {"runtime/preview/tools/unit_cataphract.py",
                           "runtime/preview/tools/unit_cataphract_kenchoo.py"}
    paths.discard(PINNED_COMMON)
    return {relative: hashlib.sha256((REPO / relative).read_bytes()).hexdigest()
            for relative in sorted(paths)}


def verify_inputs(frozen):
    """Abort before a block if another art session changed any source file."""
    for relative, expected in frozen.items():
        if hashlib.sha256((REPO / relative).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Kenchoo source changed during render: {relative}; discard/rebuild the atlas")


def load_calibration(stage):
    """Cache the candidate's own saddle/weapon solve outside production data."""
    source = proof_sha256()
    integration = hashlib.sha256(Path(__file__).read_bytes() + PINNED_COMMIT.encode()).hexdigest()
    if CALIBRATION.is_file():
        saved = json.loads(CALIBRATION.read_text(encoding="utf-8"))
        if saved.get("proof_sha256") == source and saved.get("integration_sha256") == integration:
            stage.calib = saved["calibration"]
            return stage.calib
    stage.calibrate(stage.gait_probes(["Horse_Walk", "Horse_Canter"]))
    CALIBRATION.parent.mkdir(parents=True, exist_ok=True)
    CALIBRATION.write_text(json.dumps({"proof_sha256": source, "integration_sha256": integration,
                                       "calibration": stage.calib}, indent=2),
                           encoding="utf-8")
    return stage.calib


def install(cc):
    """Patch only this candidate renderer's Blender process, never shared art files."""
    if getattr(cc, "_kenchoo_candidate_installed", False):
        return
    original_skirt = cc.Skirt
    original_weights = cc._skin_weights

    class KenchooSkirt(original_skirt):
        def __init__(self, sc, hr):
            def trunk_weights(kd, mesh, names, point, n=4):
                weights = original_weights(kd, mesh, names, point, n)
                trunk = {"Body", "Torso", "Torso2", "Torso3", "Back"}
                kept = [(bone, weight) for bone, weight in weights if bone in trunk]
                total = sum(weight for _bone, weight in kept)
                if total < 0.01:
                    return [("Torso3" if point.y < -0.40 else "Back", 1.0)]
                return [(bone, weight / total) for bone, weight in kept]

            rear = cc.SKIRT_REAR
            cc.SKIRT_REAR = 0.28
            cc._skin_weights = trunk_weights
            try:
                super().__init__(sc, hr)
            finally:
                cc.SKIRT_REAR = rear
                cc._skin_weights = original_weights

        def need(self, fr, skin):
            # The candidate bind leaves a few rump points on the far side of
            # the panel.  They would turn an entire rigid plate 180 degrees.
            rel = skin[None, :, :] - fr["M"][:, None, :]
            a = np.einsum("pvi,pi->pv", rel, fr["h"])
            q = rel - a[..., None] * fr["h"][:, None, :]
            qu, qn = np.einsum("pvi,pi->pv", q, fr["u"]), np.einsum("pvi,pi->pv", q, fr["n"])
            rho = np.hypot(qu, qn)
            ok = ((np.abs(a) <= self.W[:, None] / 2 + cc.SKIN_CLEAR) & (qu > 0.0) &
                  (rho < self.L[:, None] + cc.SKIN_CLEAR))
            req = np.arctan2(qn, qu) + np.arcsin(np.clip(cc.SKIN_CLEAR / np.maximum(rho, 1e-6), 0.0, 1.0))
            needed = np.array([np.quantile(req[i, ok[i]], 0.90) if ok[i].any() else -np.inf
                               for i in range(len(self.panels))])
            return np.minimum(needed, np.radians(45.0))

    cc.hc.append_horse = append_horse
    cc.Skirt = KenchooSkirt
    cc.Stage.load_calibration = load_calibration
    cc._kenchoo_candidate_installed = True


def append_horse(_path=None):
    """Return the same three objects as horse_common.append_horse, with the proof body.

    The source rig is the CC0 AnimalArmature, so all Cataphract bone-based seat
    and state code can keep its existing action names.  Corrected proof actions
    replace only the three movement actions in this Blender process.
    """
    if not PROOF.is_file():
        raise FileNotFoundError(f"Private Cataphract horse proof is missing: {PROOF}")
    mount_parts = (BODY,) + EYES
    wanted = ("Horse_Turntable", "AnimalArmature") + mount_parts
    with bpy.data.libraries.load(str(PROOF), link=False) as (src, dst):
        missing = set(wanted) - set(src.objects)
        missing |= set(ACTION_ALIASES.values()) - set(src.actions)
        if missing:
            raise RuntimeError(f"Incomplete Kenchoo composite proof: {sorted(missing)}")
        dst.objects = list(wanted)
        dst.actions = list(src.actions)
    for obj in dst.objects:
        bpy.context.scene.collection.objects.link(obj)
    turntable = bpy.data.objects["Horse_Turntable"]
    rig = bpy.data.objects["AnimalArmature"]
    body = bpy.data.objects[BODY]
    # The source material's Mix selects vertex colour at Factor=1.  Select its
    # original UV albedo for the candidate so the four coat textures can use
    # the same material path without changing the proof blend on disk.
    mat = body.data.materials.get("defaultMat")
    mix = mat.node_tree.nodes.get("Mix") if mat is not None and mat.use_nodes else None
    if mix is None or mix.type != "MIX":
        raise RuntimeError("Kenchoo body is missing its texture/vertex-colour Mix node")
    mix.inputs[0].default_value = 0.0
    # The proof renders its extra meshes unparented.  Put them under the same
    # turntable as the armature so all eight game facings turn as one unit.
    for name in mount_parts:
        obj = bpy.data.objects[name]
        world = obj.matrix_world.copy()
        obj.parent = turntable
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_world = world
        obj.hide_render = False
    for target, corrected in ACTION_ALIASES.items():
        old = bpy.data.actions.get(target)
        if old is not None:
            old.name = f"Kenchoo_Uncorrected_{target}"
        bpy.data.actions[corrected].name = target
    bpy.context.view_layer.update()
    return turntable, rig, body
