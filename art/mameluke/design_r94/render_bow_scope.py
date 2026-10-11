"""Remove only datablocks introduced by this render's private bow import."""
import bpy

KINDS = ('meshes', 'materials', 'images')


def begin(obj):
    return obj.data, {kind: {b.as_pointer() for b in getattr(bpy.data, kind)} for kind in KINDS}


def restore(obj, baseline, helper):
    original, existing = baseline
    obj.data = original
    # The shared helper's generic gear_model tag also appears on unrelated
    # inherited equipment. Ownership is the actual import delta, not that tag.
    for kind in KINDS:
        blocks = getattr(bpy.data, kind)
        for block in [b for b in blocks if b.as_pointer() not in existing[kind]]:
            assert block.users == 0, ('Imported bow data still referenced', kind, block.name, block.users)
            blocks.remove(block)
        assert {b.as_pointer() for b in blocks} == existing[kind]
    helper._BASE.clear()
    helper._FRAMED.clear()
    helper._SWAPPED.clear()
    return True
