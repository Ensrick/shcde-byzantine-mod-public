"""Append the reviewed spathion geometry into a unit's Blender scene.

This does not bind the roots to a rig or change the unit's visibility logic.
The caller owns fitting, action review, and any replacement of existing gear.
"""

from pathlib import Path

import bpy


BLEND = Path(__file__).with_name("byzantine_spathion_r1.blend")
DRAWN_ROOT = "SPATHION_DRAWN__grip_origin"
SHEATHED_ROOT = "SPATHION_SHEATHED__mouth_grip_origin"
SCABBARD_PARTS = {
    "Sheathed_Brass_chape",
    "Sheathed_Leather_over_wood_core",
    "Sheathed_Lower_brass_suspension_band",
    "Sheathed_Lower_suspension_ring",
    "Sheathed_Upper_brass_suspension_band",
    "Sheathed_Upper_leather_hanger",
    "Sheathed_Upper_suspension_ring",
}


def append_spathion(collection):
    """Return the two roots and three mesh groups, without placing or hiding them.

    The source scene separates its examples by +/-0.20 m for presentation.
    Resetting each imported root to zero removes only that display offset.
    Children remain in their authored, grip-origin local coordinates.
    """
    if not BLEND.is_file():
        raise FileNotFoundError(BLEND)
    with bpy.data.libraries.load(str(BLEND), link=False) as (source, target):
        names = tuple(name for name in source.objects if name in (DRAWN_ROOT, SHEATHED_ROOT)
                      or name.startswith(("Drawn_", "Sheathed_")))
        if DRAWN_ROOT not in names or SHEATHED_ROOT not in names:
            raise ValueError("Spathion blend is missing an attachment root")
        missing = SCABBARD_PARTS.difference(names)
        if missing:
            raise ValueError(f"Spathion blend is missing scabbard parts: {sorted(missing)}")
        target.objects = list(names)

    imported = dict(zip(names, target.objects))
    if any(obj is None for obj in imported.values()):
        raise ValueError("One or more spathion objects failed to append")
    for obj in imported.values():
        collection.objects.link(obj)
    drawn = imported[DRAWN_ROOT]
    sheathed = imported[SHEATHED_ROOT]
    drawn.location = (0.0, 0.0, 0.0)
    sheathed.location = (0.0, 0.0, 0.0)
    return {
        "drawn_root": drawn,
        "sheathed_root": sheathed,
        "drawn_sword": tuple(imported[n] for n in names if n.startswith("Drawn_")),
        "sheathed_sword": tuple(imported[n] for n in names
                                if n.startswith("Sheathed_") and n not in SCABBARD_PARTS),
        "scabbard": tuple(imported[n] for n in names if n in SCABBARD_PARTS),
    }
