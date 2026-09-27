"""Cataphract B3 gear: the helmet of sheffrator's "Medieval mace, shield and helmet." (Sketchfab, CC BY 4.0; gear/NOTES.md),
prepared by prepare_helmet.py, for cat_common.build_helmet.

The model and everything built from it stay in the git-ignored gear/_source/ (the repository keeps only renders
of downloaded models, CREDITS.md). No .blend holding it may be committed: cat_common.strip_models() (this
strip_models(), then cat_gear's for the mace) before any save.
"""

import json
from pathlib import Path

import bpy

GEAR = Path(__file__).resolve().parent
PREPARED = GEAR / "_source" / "prepared"
HELMET_FILE = PREPARED / "helmet.blend"
KEY = "sheffrator_helmet"
_MODELS = {}


def helmet_mesh():
    """The prepared helmet's mesh (the model's frame: metres, Z up, the mask toward -Y), appended once per process
    with its material and packed textures."""
    if KEY not in _MODELS:
        if not HELMET_FILE.exists():
            raise FileNotFoundError(f"{HELMET_FILE} is missing: run art/cataphract/b3/gear/prepare_helmet.py "
                                    f"(art/cataphract/b3/gear/NOTES.md)")
        with bpy.data.libraries.load(str(HELMET_FILE), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        me = dst.meshes[0]
        me.use_fake_user = False
        _MODELS[KEY] = me
        print(f"## gear {KEY}: {me.name} from {HELMET_FILE.name} ({me.get('gear_source')})")
    return _MODELS[KEY]


def socket():
    """The finial's top in the model's frame, where the plume hangs from (prepare_helmet.py)."""
    return tuple(helmet_mesh()["socket"])


def info():
    return json.loads((PREPARED / "helmet.json").read_text(encoding="utf-8"))


def strip_models():
    """Before saving any .blend: every object on the helmet's model mesh gets an empty mesh, then the model's
    meshes, materials and images leave bpy.data."""
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and obj.data.get("gear_model") == KEY:
            obj.data = bpy.data.meshes.new(obj.name + "_Stripped")
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    _MODELS.clear()
