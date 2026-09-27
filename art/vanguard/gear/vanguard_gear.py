"""The Vanguard's gear for a render, all at once (NOTES.md): the author's downloads on the props of the open
file (Vanguard_Actions.blend, or the outfit with the shared motions' back gear) and his helmet's steel sheen.
Nothing here is saved: each module takes its model off before any save, and the helmet's material goes back.

  - the sulitsa javelins (sulitsa.py), the Magpie sword (magpie.py), mypPi's kite shield (shield.py) with its
    leather and wood in team colour: "sample" (palette 1, the reviews) or "neutral" (the atlas);
  - the helmet: the author (2026-09-27): "All the troops helmets should look metallic, I see we haven't got
    them all with that steel shien." The outfit's helmet material sets metallic only in its shader nodes,
    which the Workbench renderer does not read; its viewport metallic and roughness (what Workbench reads)
    are set to HELMET_STEEL for the run. The lead asked for about 0.9 and 0.3 with no blown-out highlights
    at 57.37 px/m; at roughness 0.3 to 0.45 the highlight clips to white (255) in most of the eight facings
    of an idle and a walk pose, at 0.5 still in the forward death's phases 4 and 5 (the helmet's crown
    turned to the light), at 0.55 nowhere (helmet_check.py; the brightest helmet pixel of every review);
  - in Vanguard_Actions.blend, the spares on the bundle's new socket and the throw's path from it (kits.py,
    which also shows the javelin-count kits and builds the deaths in every kit);
  - on the shared motions' back gear (art/shared_motions/sm_common.stow_kit calls dress_stowed): the same
    models, stowed where Sol's props were (stow_fit, scabbard_fit).

  import vanguard_gear      # art/vanguard/gear on sys.path
  vanguard_gear.install("sample")          # use_gear.py does this as a --python pre-script
"""

import json
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy.app.handlers import persistent

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import magpie  # noqa: E402
import shield  # noqa: E402
import sulitsa  # noqa: E402

# the javelin-count kits (DESIGN.md, the author 2026-09-26: sprites for 3, 2, 1 and 0 javelins; kits.py)
KITS = {"javelin3": 3, "javelin2": 2, "javelin1": 1, "sword": 0}
HELMETS = ("Byzantine_Fitted_Helmet",)
HELMET_STEEL = (0.9, 0.55)                      # metallic, roughness
_HELMET_WAS = {}


def team():
    """The team colour a run shows: VANGUARD_TEAM (use_gear.py's switch), "sample" unless it says "neutral"."""
    return "neutral" if os.environ.get("VANGUARD_TEAM") == "neutral" else "sample"


def stow_fit():
    """Where the shared motions stow the models against Sol's props (sm_common._stow): the kite shield raised
    so its height on his back spans what Sol's did (the model hangs 0.17 m lower from the arm strap), and its
    boss's apex (m out of the board's middle and up the shield), which the javelins strapped over it rest on."""
    prepared = json.loads((shield.MODEL.with_suffix(".json")).read_text(encoding="utf-8"))
    old, z = prepared["old_procedural"]["z_m"], prepared["frame"]["z_m"]
    co = np.empty(len(shield.model().vertices) * 3)
    shield.model().vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    apex = co[co[:, 1].argmax()]
    return {"lift_m": round((old[0] + old[1] - z[0] - z[1]) / 2, 4), "boss_y_m": round(float(apex[1]), 4),
            "boss_z_m": round(float(apex[2]), 4)}


def scabbard_fit():
    """sm_common.build_scabbard's size for the Magpie: from just above its guard to past its point, as wide as
    its blade and a little more (Sol's scabbard fits his sword's shorter blade: 0.13-0.84 m)."""
    prepared = json.loads((magpie.MODEL.with_suffix(".json")).read_text(encoding="utf-8"))["frame"]
    guard, point = prepared["guard_z_m"][1], prepared["point_z_m"]
    co = np.empty(len(magpie.model().vertices) * 3)
    magpie.model().vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    blade = co[(co[:, 2] > guard + 0.01) & (co[:, 2] < point)]
    return {"mouth": round(guard + 0.004, 4), "end": round(point + 0.012, 4),
            "half": round(float(np.abs(blade[:, 0]).max()) + 0.006, 4)}


def dress_stowed(kit):
    """The kit sm_common.stow_kit makes for the dig, the ladder and the fall: its copies of Sol's shield,
    javelins and sword on the models (the scabbard is built to scabbard_fit), the helmet's steel, the shield's
    team colour (team())."""
    return install(team())


def steel_helmet(on=True):
    """The helmet's steel (its first material, the outfit's recolour) with Workbench's metallic sheen; off puts
    the saved values back."""
    for name in HELMETS:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.hide_render or not obj.data.materials:
            continue
        mat = obj.data.materials[0]
        if on:
            _HELMET_WAS.setdefault(mat.name, (mat.metallic, mat.roughness))
            mat.metallic, mat.roughness = HELMET_STEEL
        elif mat.name in _HELMET_WAS:
            mat.metallic, mat.roughness = _HELMET_WAS.pop(mat.name)
    return list(_HELMET_WAS)


def install(team="sample"):
    """All of it; returns what went where."""
    out = {"javelins": sulitsa.install(), "sword": magpie.install(), "shield": shield.install(team),
           "helmet": steel_helmet(True), "team": team}
    if "Vanguard_Javelin_Left_A" in bpy.context.scene.objects and bpy.data.actions.get("Vanguard_Throw"):
        import kits                               # the actions file only (core_common reads its objects)
        out["kits"] = kits.install()
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    return out


@persistent
def _before_save(_path):
    steel_helmet(False)


@persistent
def _after_save(_path):
    steel_helmet(True)
