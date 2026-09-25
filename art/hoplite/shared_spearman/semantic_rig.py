"""Semantic lookup and non-deforming Bone Collection layout for the spearman.

The source rig's bone names, hierarchy, skin weights and actions remain intact.
This helper only adds labels and Bone Collections to the derived .blend.
"""

import hashlib
import json
from pathlib import Path


MANIFEST_PATH = Path(__file__).with_name("anatomy_map.json")
EXPECTED_COLLECTIONS = (
    "Core/Pelvis",
    "Spine/Head",
    "Right Weapon Arm",
    "Left Shield Arm",
    "Legs/Feet",
    "Fingers (protected)",
)


def load_anatomy_map():
    """Load the full role-to-bone map, failing on malformed or partial edits."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["rig"] == "Shared_Humanoid_CC0_Rig"
    assert tuple(manifest["collections"]) == EXPECTED_COLLECTIONS
    assert manifest["protected_groups"] == ["Fingers (protected)"]
    assert len(manifest["roles"]) == 65
    assert len({item["bone"] for item in manifest["roles"].values()}) == 65
    assert {item["group"] for item in manifest["roles"].values()} == set(EXPECTED_COLLECTIONS)
    return manifest


def anatomy_map_sha256():
    """Hash the exact authoring map used to create a derived .blend."""
    return hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest()


def bone_for_role(rig, role, manifest=None):
    """Resolve a readable anatomy role to the unchanged source pose bone."""
    if manifest is None:
        manifest = load_anatomy_map()
    name = manifest["roles"][role]["bone"]
    return rig.pose.bones[name]


def joint_world(rig, joint_role, manifest=None):
    """Locate a named anatomical joint from a source bone endpoint in world space."""
    if manifest is None:
        manifest = load_anatomy_map()
    item = manifest["joints"][joint_role]
    return rig.matrix_world @ getattr(bone_for_role(rig, item["bone_role"], manifest), item["endpoint"])


def validate_role_map(rig, manifest=None):
    """Check all 65 mapped names, sides and parent relationships."""
    if manifest is None:
        manifest = load_anatomy_map()
    assert rig.name == manifest["rig"] and rig.type == "ARMATURE"
    roles = manifest["roles"]
    assert {item["bone"] for item in roles.values()} == set(rig.data.bones.keys())
    for role, item in roles.items():
        bone = rig.data.bones[item["bone"]]
        actual_parent = bone.parent.name if bone.parent else None
        assert actual_parent == item["parent"], (role, actual_parent, item["parent"])
        side = item["side"]
        assert side in ("left", "right", "center"), (role, side)
        if side != "center":
            assert bone.name.endswith("_l" if side == "left" else "_r"), (role, bone.name)
        assert item["group"] in EXPECTED_COLLECTIONS, role
    for item in manifest["attachments"].values():
        assert item["bone_role"] in roles
    for item in manifest["joints"].values():
        assert item["bone_role"] in roles
        assert item["endpoint"] in ("head", "tail")
    return True


def organize_bone_collections(rig, manifest=None):
    """Add editor-friendly collections and role labels; never change transforms."""
    if manifest is None:
        manifest = load_anatomy_map()
    validate_role_map(rig, manifest)
    collections = {}
    for name in manifest["collections"]:
        collections[name] = rig.data.collections.get(name) or rig.data.collections.new(name)
    for role, item in manifest["roles"].items():
        bone = rig.data.bones[item["bone"]]
        collections[item["group"]].assign(bone)
        bone["anatomy_role"] = role
        bone["anatomy_side"] = item["side"]
        bone["animation_protected"] = item["group"] in manifest["protected_groups"]
    validate_semantic_rig(rig, manifest, check_attachments=False)


def validate_semantic_rig(rig, manifest=None, *, check_attachments=True):
    """Verify the saved Blender labels and optional prop-parent mapping."""
    if manifest is None:
        manifest = load_anatomy_map()
    validate_role_map(rig, manifest)
    assert set(EXPECTED_COLLECTIONS).issubset(set(rig.data.collections.keys()))
    for role, item in manifest["roles"].items():
        bone = rig.data.bones[item["bone"]]
        collection_names = {collection.name for collection in bone.collections}
        assert collection_names & set(EXPECTED_COLLECTIONS) == {item["group"]}, (role, collection_names)
        assert bone["anatomy_role"] == role
        assert bone["anatomy_side"] == item["side"]
        assert bone["animation_protected"] == (item["group"] in manifest["protected_groups"])
    if check_attachments:
        import bpy

        for prop_role, item in manifest["attachments"].items():
            obj = bpy.data.objects[item["object"]]
            expected_bone = manifest["roles"][item["bone_role"]]["bone"]
            assert obj.parent == rig and obj.parent_type == "BONE", prop_role
            assert obj.parent_bone == expected_bone, (prop_role, obj.parent_bone, expected_bone)
    return True
