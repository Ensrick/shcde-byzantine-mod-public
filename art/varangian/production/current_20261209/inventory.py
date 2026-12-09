"""Inspect each frozen scene without relying on older prototype object names."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *

result = {}
for item in read(WORK/'inputs.json')['actions']:
    key = item['scene']
    if key in result:
        continue
    path = ROOT/key
    assert sha(path)==item['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    turn = bpy.data.objects['Shared_Humanoid_Height']
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    stacks = {obj.name: [c.name for c in obj.users_collection] for obj in scene.objects if obj.type=='MESH'
              and not obj.hide_render}
    present = [bpy.data.objects[name] for name in stacks]
    action = rig.animation_data.action if rig.animation_data else None
    result[key] = dict(frames=[scene.frame_start,scene.frame_end],fps=scene.render.fps,
        action=action.name if action else None, action_frames=list(action.frame_range) if action else None,
        facing=turn.rotation_euler.z,turn_location=list(turn.location),render_meshes=stacks,
        props=[dict(name=o.name,parent=o.parent.name if o.parent else None,verts=len(o.data.vertices),
                    materials=[mat.name if mat else '' for mat in o.data.materials],
                    extents=[[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)])
               for o in present if any(p in o.name.lower() for p in ('shield','paint','ladder','blood','arrow'))
               and o.data.vertices])
    print(item['loadout'],item['state'],result[key]['frames'],result[key]['action'],flush=True)
write(WORK/'inventory.json',result)
