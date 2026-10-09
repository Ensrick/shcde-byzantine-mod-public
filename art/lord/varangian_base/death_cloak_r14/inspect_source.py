"""Read-only approved death scene inventory; no scene save or posing."""
import bpy, json, hashlib, sys
from pathlib import Path
import numpy as np
root=Path(__file__).parent.parent
sys.path.insert(0,str(root.parents[1]/'tools'))
import gear_kit as gk
scene=bpy.context.scene
source=Path(bpy.data.filepath)
assert hashlib.sha256(source.read_bytes()).hexdigest()=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
frames=[scene.frame_start,scene.frame_start+10,(scene.frame_start+scene.frame_end)//2,scene.frame_end]
r=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),frames=[scene.frame_start,scene.frame_end],fps=scene.render.fps,active_actions={},meshes={},poses=[])
for ob in scene.objects:
 if ob.animation_data and ob.animation_data.action:r['active_actions'][ob.name]=ob.animation_data.action.name
 if ob.type=='MESH':r['meshes'][ob.name]=dict(vertices=len(ob.data.vertices),hide_render=ob.hide_render,modifiers=[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers])
for f in frames:
 scene.frame_set(f);bpy.context.view_layer.update()
 row=dict(frame=f,objects={})
 for name in ['Lord_Full_Cloak','Broad shoulder drape and clasp fronts','Lord_R14_Lamellar_Torso','Male_Peasant_Body','Male_Peasant_Legs']:
  ob=bpy.data.objects.get(name)
  if ob:
   v,t=gk.world_mesh(ob)
   row['objects'][name]=dict(count=len(v),bounds=[v.min(0).tolist(),v.max(0).tolist()] if len(v) else None)
 r['poses'].append(row)
Path(sys.argv[-1]).write_text(json.dumps(r,indent=2))
print('## Death source frames',r['frames'],'fps',r['fps'],'active',r['active_actions'])
