from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
S=json.loads((H/'intake.json').read_text(encoding='utf-8'))['approved_appearance'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1);rows=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 mods=[m for m in o.modifiers if m.type=='ARMATURE' and m.object and m.object.name=='Shared_Humanoid_CC0_Rig']
 if not mods:continue
 rows.append({'object':o.name,'vertices':len(o.data.vertices),'materials':[s.material.name for s in o.material_slots],'hide_get':o.hide_get(),'hide_viewport':o.hide_viewport})
(H/'source_layers.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## Original visible skinned rider layers',[(r['object'],r['vertices']) for r in rows],flush=True)
