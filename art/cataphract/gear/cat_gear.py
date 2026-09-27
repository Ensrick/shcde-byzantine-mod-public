"""Cataphract gear: the author's ornate mace for family A (the mace riders), for cat_common.build_mace.

The mace is the CGTrader "Ornate Fantasy Mace" by neofigurelab (Royalty Free License; gear/NOTES.md),
framed by gear/prepare_mace.py as the old flanged mace was (butt at the origin, +Z up the haft to the head,
0.792 m overall, the fist 0.12 m above the butt on a round 31 mm grip) and made a little shiny (metallic 0.85,
roughness 0.30 over its base colour and normal maps). Its licence forbids redistributing the model, so the
prepared mesh lives only in the git-ignored gear/_source/prepared/ and must never reach a committed .blend:
call strip_models() before any save.

Hook (cat_common.py):
    sys.path.insert(0, str(HERE.parent / "gear"))
    import cat_gear  # noqa: E402

    def build_mace():
        return cat_gear.ornate_mace("Cataphract_Mace")

CATAPHRACT_MACE=procedural (or MACE["source"] = "procedural") builds the old flanged mace instead. A missing
prepared file stops the build with a message; it never falls back silently.
"""

import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

GEAR = Path(__file__).resolve().parent
sys.path.insert(0, str(GEAR.parents[1] / "tools"))            # art/tools: the gear kit (the old mace)
MACE_FILE = GEAR / "_source" / "prepared" / "ornate_mace.blend"
KEY = "ornate_mace"
MACE = {"source": os.environ.get("CATAPHRACT_MACE", "model")}      # "model" or "procedural"
OLD_SCALE = 1.2                                                     # cat_common.MACE_SCALE: the old mace
_MODELS = {}


def mace_mesh():
    """The prepared ornate mace's mesh, appended once per process (with its material and packed textures)."""
    if KEY not in _MODELS:
        if not MACE_FILE.exists():
            raise FileNotFoundError(f"{MACE_FILE} is missing: run art/cataphract/gear/prepare_mace.py "
                                    f"(gear/NOTES.md), or set CATAPHRACT_MACE=procedural")
        with bpy.data.libraries.load(str(MACE_FILE), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        me = dst.meshes[0]
        me.use_fake_user = False
        _MODELS[KEY] = me
        print(f"## gear {KEY}: {me.name} from {MACE_FILE.name} ({me.get('gear_source')})")
    return _MODELS[KEY]


def procedural_mace(name="Cataphract_Mace"):
    """The old mace: the gear kit's flanged mace, 20 % larger (cat_common.build_mace before the ornate mace)."""
    import gear_kit as gk
    mace = gk.build_mace(name)
    mace.data.transform(Matrix.Scale(OLD_SCALE, 4))
    return mace


def ornate_mace(name="Cataphract_Mace", collection=None):
    """Family A's mace as an object in the scene (not parented): the ornate model, or with
    MACE["source"] "procedural" the old flanged mace. Object space: butt at the origin, +Z up the haft to the
    head (0.792 m), the fist's grip 0.12 m above the butt (cat_common.MACE_GRIP)."""
    if MACE["source"] != "model":
        return procedural_mace(name)
    obj = bpy.data.objects.new(name, mace_mesh())
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def strip_models():
    """Before saving any .blend: every object on the model's mesh gets the old procedural mesh instead, then the
    model's meshes, materials and images leave bpy.data."""
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or "gear_model" not in obj.data:
            continue
        tmp = procedural_mace(obj.name + "_Procedural")
        me = tmp.data
        bpy.data.objects.remove(tmp)
        me.name = obj.name + "_Mesh"
        obj.data = me
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if "gear_model" in b]:
            blocks.remove(block)
    _MODELS.clear()
