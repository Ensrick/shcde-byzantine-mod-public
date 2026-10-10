from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
rec=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();rows={}
for n in ['CC0_Head_Only','Cataphract_Helmet','Cataphract_Plume']:
 o=bpy.data.objects[n];v,t=gk.world_mesh(o);used=v[np.unique(t)]
 rows[n]={'vertices':len(v),'used_vertices':len(used),'bounds':[used.min(axis=0).tolist(),used.max(axis=0).tolist()],'parent':getattr(o.parent,'name',None),'parent_type':o.parent_type,'parent_bone':o.parent_bone,'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers]}
np.savez(H/'_work/head_helmet_points.npz',head=gk.world_mesh(bpy.data.objects['CC0_Head_Only'])[0],helmet=gk.world_mesh(bpy.data.objects['Cataphract_Helmet'])[0])
(H/'head_measurements.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8');print('## measurements',json.dumps(rows),flush=True)
