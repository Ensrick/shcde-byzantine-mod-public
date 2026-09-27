"""Import a downloaded FBX into an empty scene and save it as a .blend beside it, for the other gear scripts.
Read only for the FBX; the .blend it writes stays in the git-ignored gear/_source/.

  pwsh -File art/varangian/gear/run_blender.ps1 -Script art/varangian/gear/import_fbx.py -Tag import_axe \
       -ScriptArgs art/varangian/gear/_source/cyril43_axe/source/axe.fbx
"""

import sys
from pathlib import Path

import bpy

src = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
bpy.ops.import_scene.fbx(filepath=str(src))
textures = src.parent.parent / "textures"
for img in bpy.data.images:                      # the FBX names its textures; they sit in ../textures
    if img.source == "FILE" and not Path(bpy.path.abspath(img.filepath)).exists():
        found = textures / Path(img.filepath.replace("\\", "/")).name
        if found.exists():
            img.filepath = str(found)
            img.reload()
        print("## image", img.name, "->", img.filepath, "found" if found.exists() else "MISSING")
out = src.with_suffix(".blend")
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print("## saved", out)
