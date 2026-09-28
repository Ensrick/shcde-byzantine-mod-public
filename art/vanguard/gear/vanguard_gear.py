"""The Vanguard's gear for a render, all at once (NOTES.md): the author's downloads on the props of the open
file (Vanguard_Actions.blend, or the outfit with the shared motions' back gear) and the metal's look.
Nothing here is saved: each module takes its model off before any save, and the materials get their own
values back.

  - the sulitsa javelins (sulitsa.py), the Magpie sword (magpie.py), mypPi's kite shield (shield.py) with its
    leather and wood in team colour: "sample" (palette 1, the reviews) or "neutral" (the atlas);
  - the metal (metal_look): the author (2026-09-27): "All the troops helmets should look metallic, I see we
    haven't got them all with that steel shien", and the lead's metal standard for every unit
    (art/NIGHT_2026-09-27.md): the helmet polished steel at metallic 0.9, roughness 0.3, with a few
    single-pixel glints; Sol's lamellar plates and shoulder guards toned down to about 0.6 / 0.45 so they do not
    blow out into white blocks at game scale. Cycles, which renders the in-game atlas, reads a material's
    Principled node; Workbench, which renders the reviews, reads its viewport values (0 and 0.4 in Sol's files,
    so every material rendered matte or glossy there regardless of its node). Both are set, as the Cataphract's
    art/cataphract/b3/cat_common.metal_sheen sets them (the same values on the same Sol lamellar materials);
    every other material's viewport values follow its node, so the reviews show what the atlas will;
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
# the look (NOTES.md, "Look 2"): "2", the default since the author's OK (2026-09-27), adds the war helmet, the spares
# in the shield hand's fist angled across the shield, the belt scabbard with the sword in it in the javelin kits
# (and in the shared motions, in place of the sword on his back), the lamellar ending at the belt, the new colours,
# the ready javelin carried at his right side in the javelin kit's idle (idles.install_guard), the throw aimed along
# his forward and the right arm held weapon-led (kits.py, right_hold.py), and the sword attacks reworked (melee.py);
# "1" is the look the atlas had before it. VANGUARD_LOOK picks it for a run.
LOOK = os.environ.get("VANGUARD_LOOK", "2")
# (metallic, roughness, tone): the tone scales the node's base colour, for Cycles only (None: kept). Measured in
# Cycles with the sprite rig's lights at 57.37 px/m by metal_check.py (pixels at 250 or more over the eight
# facings of an idle and a walk pose in the javelin kit and an idle in the sword kit):
#   - the helmet at the standard 0.9 / 0.3: about 8 blown pixels a view, clusters of up to 8 (Sol's own 0.88 /
#     0.26 about 7); a darker tone does not shrink the clusters, only a rougher surface would;
#   - Sol's lamellar at his 0.83 / 0.30 and 0.80 / 0.36: 366 blown pixels in 16 views, clusters of up to 16; at
#     the Cataphract's 0.6 / 0.45 tone 0.5, 40 (clusters of 6); at 0.6 / 0.5 tone 0.45, 7 (clusters of 4); at
#     0.6 / 0.5 tone 0.4, none. His shoulder guards (under the coat's plates in these views) get the same;
#   - the javelins' iron (the sulitsa's head, Sol's 0.83 / 0.28): 29 blown, clusters of 5; at 0.8 / 0.45 tone
#     0.5, none;
#   - the kite shield's rim and boss at their prepared 0.9 / 0.3: single and double-pixel glints; the Magpie at
#     its prepared 0.6 / 0.45 and the mail and buckle at their own values: none.
SHEEN = {"Sol_Vanguard_Helmet": (0.9, 0.3, None),
         "Sol_Lamellar_Light": (0.6, 0.5, 0.4), "Sol_Lamellar_Dark": (0.6, 0.5, 0.4),
         "Sol_Vanguard_Shoulder_L": (0.6, 0.5, 0.4), "Sol_Vanguard_Shoulder_R": (0.6, 0.5, 0.4),
         "Vanguard_Weapon_Steel": (0.8, 0.45, 0.5), "Vanguard_Dark_Steel": (0.75, 0.5, 0.5)}
_OWN = {}                 # material name -> (node metallic, node roughness, node base colour, viewport metallic, roughness)


def metal_look(on=True):
    """SHEEN on its materials' Principled nodes and viewport values, and every other material's viewport values
    from its node (a value a texture drives: matte, 0 and 0.8); off puts every material's own values back.
    Returns what SHEEN's materials now have."""
    if not on:
        for name, (metal, rough, base, shown_metal, shown_rough) in _OWN.items():
            mat = bpy.data.materials.get(name)
            if mat is None:
                continue
            bsdf = _bsdf(mat)
            if bsdf is not None:
                bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metal, rough
                if base is not None:
                    bsdf.inputs["Base Color"].default_value = base
            mat.metallic, mat.roughness = shown_metal, shown_rough
        _OWN.clear()
        return {}
    out = {}
    for mat in bpy.data.materials:
        bsdf = _bsdf(mat)
        if bsdf is None or mat.name in _OWN:
            continue
        metal, rough, base = bsdf.inputs["Metallic"], bsdf.inputs["Roughness"], bsdf.inputs["Base Color"]
        _OWN[mat.name] = (metal.default_value, rough.default_value,
                          None if base.is_linked else tuple(base.default_value), mat.metallic, mat.roughness)
        if mat.name in SHEEN:
            m, r, tone = SHEEN[mat.name]
            metal.default_value, rough.default_value = m, r
            if tone is not None and not base.is_linked:
                b = _OWN[mat.name][2]
                base.default_value = (b[0] * tone, b[1] * tone, b[2] * tone, b[3])
            mat.metallic, mat.roughness = m, r
            out[mat.name] = (m, r, tone)
        else:
            mat.metallic = 0.0 if metal.is_linked else metal.default_value
            mat.roughness = 0.8 if rough.is_linked else rough.default_value
    return out


def _bsdf(mat):
    if not mat.use_nodes or mat.node_tree is None:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


ATLAS_RENDERERS = ("render_identity_sprites.py", "render_unit_sprites.py")   # runtime/preview/tools


def team():
    """The team colour a run shows: VANGUARD_TEAM ("neutral" or "sample") where it is set; otherwise "neutral" in the
    in-game atlas renderers (their colour pass; the mask pass marks the team parts) and "sample" (palette 1) in
    the reviews."""
    chosen = os.environ.get("VANGUARD_TEAM")
    if chosen in ("neutral", "sample"):
        return chosen
    return "neutral" if any(Path(a).name in ATLAS_RENDERERS for a in sys.argv) else "sample"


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
    javelins and sword on the models (the scabbard is built to scabbard_fit), the metal's look, the shield's
    team colour (team()); in look 2 the belt scabbard with the sheathed sword, which join the kit (belt_scabbard,
    belt_sword) in place of the sword on his back (sm_common leaves that out in look 2)."""
    out = install(team())
    if LOOK == "2":
        import scabbard
        kit.update(scabbard.objects())
    return out


def install(team="sample"):
    """All of it, in LOOK; returns what went where."""
    out = {"javelins": sulitsa.install(), "sword": magpie.install(), "shield": shield.install(team), "team": team,
           "look": LOOK}
    actions = "Vanguard_Javelin_Left_A" in bpy.context.scene.objects and bpy.data.actions.get("Vanguard_Throw")
    if LOOK == "2":
        import outfit_look
        import scabbard
        import war_helmet
        out["helmet"] = war_helmet.install().name
        out["outfit"] = outfit_look.install(team)
        rig = bpy.data.objects.get("Shared_Humanoid_CC0_Rig")
        if rig is not None:                       # the actions file and the shared motions' outfit alike
            out["scabbard"] = [o.name for o in scabbard.install(scabbard_fit(), magpie.model(), rig)]
    out["metal"] = metal_look(True)
    if actions:
        import kits                               # the actions file only (core_common reads its objects)
        if LOOK == "2":                           # the ready javelin at his right side in the guard, before the
            import idles                          # throw is rebuilt from the guard's first pose
            out["guard"] = idles.install_guard()
        out["kits"] = kits.install()
        if LOOK == "2":                           # the sword attacks reworked
            import melee
            melee.install()
            out["melee"] = [name for name, _first in melee.ACTIONS.values()]
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    return out


@persistent
def _before_save(_path):
    metal_look(False)


@persistent
def _after_save(_path):
    metal_look(True)
