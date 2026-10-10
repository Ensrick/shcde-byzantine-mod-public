"""Append only the native source scene and explicitly requested action.

Unused global animation libraries are not scene dependencies. This preserves
scene object hierarchies/view layers/world/packed material dependencies instead
of guessing a mesh subset. Native render equivalence is a required separate
gate before production use. Never save over approved sources.
"""
import bpy


def load(filepath,action=None,native_scene=None):
    assert native_scene, 'The exact rendered source scene must be resolved from native evidence'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    placeholder=bpy.context.scene
    with bpy.data.libraries.load(str(filepath),link=False) as (src,dst):
        assert native_scene in src.scenes,('Missing exact native scene',native_scene,src.scenes)
        dst.scenes=[native_scene]
        if action:
            assert action in src.actions,('Missing exact source action',action)
            dst.actions=[action]
    assert len(dst.scenes)==1 and dst.scenes[0]
    assert bpy.context.window
    bpy.context.window.scene=dst.scenes[0]
    bpy.data.scenes.remove(placeholder)
    bpy.context.scene.name=native_scene
    # Packed images/cloth geometry remain native dependencies. If any retained
    # external texture uses a relative path, resolve against its source file.
    for image in bpy.data.images:
        if image.filepath.startswith('//') and not image.packed_file:
            image.filepath=bpy.path.abspath(image.filepath,start=str(filepath.parent))
    bpy.context.view_layer.update()
    return bpy.context.scene
