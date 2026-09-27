"""The PolyNex "War helmet" on the Vanguard, opt-in (NOTES.md). The author (2026-09-27): "I downloaded a helmet OBJ
that might be useful for the Vanguard". It is his candidate, shown for his review only: vanguard_gear does not load
it, the atlas does not render it, and nothing here changes the Vanguard's committed render inputs.

install() (after vanguard_gear.install) hides his current helmet (the outfit's Byzantine_Fitted_Helmet, its bowl
and mail) and puts the prepared model (prepare_war_helmet.py) on his head bone at FIT (war_helmet_fit.json,
fit_war_helmet.py: the scale and place where it clears his head, face, eyes and eyebrows). His own head stays
inside: his eyes show between the brim and the visor, his face at the open sides. strip() takes it off and shows
his helmet again; a save handler does that before any save and puts it back after, so no saved .blend holds the
model (the CGTrader licence forbids passing it on).

  import war_helmet            # art/vanguard/gear on sys.path
  war_helmet.install()
"""

import json
from pathlib import Path

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
MODEL = HERE / "_source" / "prepared" / "war_helmet.blend"
FIT_FILE = HERE / "war_helmet_fit.json"
KEY = "war_helmet"
NAME = "Vanguard_War_Helmet"
MESH = "War_Helmet_Model"                     # the helmet as used (its crown drawn up to a point)
ROUND = "War_Helmet_Model_Round"              # the same with the model's own round bowl, for the reviews
RIG, BONE = "Shared_Humanoid_CC0_Rig", "Head"
HELMET = "Byzantine_Fitted_Helmet"            # his current helmet (the outfit's bowl and mail)
# metallic, roughness, and a tone on the node's base colour (Cycles only): steel with no clipped pixel in Cycles with
# the sprite rig at 57.37 px/m, and about as bright as his helmet now. Its big smooth shells (the neck guard above
# all) take the key light harder than his fitted helmet: over the idle's eight facings and the review's throw,
# thrust and death frames, the most blown pixels (250 or more) in one view were 37 at 0.9 / 0.55 (the value asked
# for, his helmet's before the metal standard), 34 at 0.65, 6 at 0.65 with tone 0.8, none at 0.65 with tone 0.65
# (measured without the visor; with it, and the throw's release added, still none). Its helmet pixels' mean
# brightest channel there is 138 with the visor (his helmet now, 0.9 / 0.3: 132; at 0.75 with tone 0.8, also
# unclipped, 153, a whiter steel)
STEEL = (0.9, 0.65)
TONE = 0.65
# the model's axes on the head bone's: its +X across, +Y back (the pointed brow is at -Y), +Z up onto the bone's +X,
# -Z (the bone's +Z points out of his face) and +Y (up the neck to the crown)
MODEL_TO_BONE = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)))
_STATE = {"mesh": None, "hidden": None, "others": {}}


def fit():
    return json.loads(FIT_FILE.read_text(encoding="utf-8"))


def local(scale, offset):
    """The model's frame in the head bone's: MODEL_TO_BONE, scaled, its origin (the brim band's centre) at
    `offset` (m, bone frame)."""
    m = (MODEL_TO_BONE @ Matrix.Scale(scale, 3)).to_4x4()
    m.translation = Vector(offset)
    return m


def model(name=MESH):
    """The prepared mesh `name` (MESH, or ROUND for a review) with its two steels, appended once per process."""
    have = _STATE["mesh"] if name == MESH else _STATE["others"].get(name)
    if have is None:
        if not MODEL.exists():
            raise FileNotFoundError(f"{MODEL} is missing: unpack helmet.obj.rar into art/vanguard/gear/_source/war_helmet/ "
                                    f"and run art/vanguard/gear/prepare_war_helmet.py (art/vanguard/gear/NOTES.md)")
        with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
            assert name in src.meshes, f"{name} is not in {MODEL.name}: run prepare_war_helmet.py again"
            dst.meshes = [name]
        me = have = dst.meshes[0]
        me.use_fake_user = False
        for mat in me.materials:
            mat.use_fake_user = False
            bsdf = mat.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = STEEL
            base = mat.diffuse_color                         # the prepared steel colour
            bsdf.inputs["Base Color"].default_value = (base[0] * TONE, base[1] * TONE, base[2] * TONE, base[3])
            mat.metallic, mat.roughness = STEEL              # Cycles reads the node, Workbench these
        if name == MESH:
            _STATE["mesh"] = me
        else:
            _STATE["others"][name] = me
        print(f"## war helmet: {me.name} from {MODEL.name} ({me.get('gear_source')})")
    return have


def place(obj, scale, offset):
    """obj on the head bone at (scale, offset), whatever the pose: its bone-parent space found from the current
    pose, its basis set so its world matrix is the bone's frame times local()."""
    rig = bpy.data.objects[RIG]
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", BONE
    obj.matrix_parent_inverse = Matrix()
    obj.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    parent = obj.matrix_world.copy()
    want = rig.matrix_world @ rig.pose.bones[BONE].matrix @ local(scale, offset)
    obj.matrix_basis = parent.inverted() @ want
    bpy.context.view_layer.update()


def install(scale=None, offset=None):
    """The war helmet on (at FIT, or at `scale` and `offset`), his helmet hidden; the save guard registered.
    Returns the helmet object."""
    if scale is None or offset is None:
        f = fit()
        scale = f["scale"] if scale is None else scale
        offset = f["offset_m"] if offset is None else offset
    obj = bpy.data.objects.get(NAME)
    if obj is None:
        obj = bpy.data.objects.new(NAME, model())
        bpy.context.scene.collection.objects.link(obj)
    obj[KEY] = 1
    place(obj, scale, offset)
    helmet = bpy.data.objects.get(HELMET)
    if helmet is not None and _STATE["hidden"] is None:
        _STATE["hidden"] = helmet.hide_render
        helmet.hide_render = True
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    return obj


def strip():
    """The war helmet off and out of bpy.data; his helmet shown again. Returns whether it was on."""
    obj = bpy.data.objects.get(NAME)
    was = obj is not None
    if obj is not None:
        bpy.data.objects.remove(obj)
    for blocks in (bpy.data.meshes, bpy.data.materials):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    _STATE["mesh"] = None
    _STATE["others"].clear()
    helmet = bpy.data.objects.get(HELMET)
    if helmet is not None and _STATE["hidden"] is not None:
        helmet.hide_render = _STATE["hidden"]
    _STATE["hidden"] = None
    return was


_WAS_ON = {"on": False}


@persistent
def _before_save(_path):
    _WAS_ON["on"] = strip()


@persistent
def _after_save(_path):
    if _WAS_ON["on"]:
        install()
