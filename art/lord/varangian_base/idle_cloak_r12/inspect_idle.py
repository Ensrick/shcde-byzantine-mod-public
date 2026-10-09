"""Inspect only the approved Varangian-based Lord standing scene."""
import bpy,json,hashlib,sys
from pathlib import Path
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
source=Path(bpy.data.filepath);sha=hashlib.sha256(source.read_bytes()).hexdigest()
assert sha=='2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7'
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
meshes=[dict(name=o.name,vertices=len(o.data.vertices),visible=not o.hide_render,modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers]) for o in sc.objects if o.type=='MESH']
record=dict(source=str(source),sha256=sha,frames=[sc.frame_start,sc.frame_end],fps=sc.render.fps,
 rig=rig.name,action=rig.animation_data.action.name,meshes=meshes,allowed_changes='Cloak only; preserve rest stance, equipment, original fists, all source meshes/materials/actions and rig.',author_approved=False)
(out/'inventory.json').write_text(json.dumps(record,indent=2));print('## Idle inventory',record['frames'],record['fps'],record['action'],flush=True)
