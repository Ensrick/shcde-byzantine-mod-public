"""Read-only animation visibility/deformation inventory for R18 feedback."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19'); ROOT.mkdir(exist_ok=True)
ART=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ART/'tools'))
import anim_cookbook as ac
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
ac.play(rig,bpy.data.actions['Lord_R18_Complete_Overhead_Mace_Attack_and_Recovery'])
rows=[]
for o in bpy.data.objects:
 if o.type!='MESH':continue
 rows.append(dict(name=o.name,hide_render=o.hide_render,hide_viewport=o.hide_viewport,hide_get=o.hide_get(),parent=o.parent.name if o.parent else None,parent_bone=o.parent_bone,
   materials=[m.name if m else None for m in o.data.materials],modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render,object=getattr(getattr(m,'object',None),'name',None),vertex_group=getattr(m,'vertex_group',None)) for m in o.modifiers],animation=o.animation_data.action.name if o.animation_data and o.animation_data.action else None))
(ROOT/'objects.json').write_text(json.dumps(rows,indent=2))
print('## visible meshes',json.dumps([r for r in rows if not r['hide_render']],indent=2),flush=True)
samples=[]
for f in range(0,109,3):
 scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();row=dict(frame=f,objects={})
 for o in bpy.data.objects:
  if o.type!='MESH' or o.hide_render:continue
  e=o.evaluated_get(dg);me=e.to_mesh();points=[e.matrix_world@v.co for v in me.vertices]
  row['objects'][o.name]=dict(vertices=len(points),bounds=[[min(p[a] for p in points) for a in range(3)],[max(p[a] for p in points) for a in range(3)]] if points else [],hide_render=e.hide_render,hide_viewport=e.hide_viewport)
  e.to_mesh_clear()
 samples.append(row)
(ROOT/'deformation.json').write_text(json.dumps(samples,indent=2))
print('## inventory saved',str(ROOT),flush=True)
