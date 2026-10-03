import bpy,sys,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(R/'art/tools')]
import gear_kit as gk
out=R/'art/cataphract/review/front_split_r15';out.mkdir(parents=True,exist_ok=True)
rec={'frame':bpy.context.scene.frame_current,'actions':[(a.name,a.frame_range[:]) for a in bpy.data.actions],'objects':{}}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or ('Shield' not in ob.name and ob.name not in ['Cataphract_R6_Front_Quarter_Armor','Cataphract_R10_Front_Leather_Hem','Cataphract_R12_Paired_Front_Leather_Seam']):continue
 co,tr=gk.world_mesh(ob)
 rec['objects'][ob.name]={'hide':ob.hide_render,'verts':len(ob.data.vertices),'faces':len(ob.data.polygons),'matrix':list(map(list,ob.matrix_world)),'parent':ob.parent.name if ob.parent else None,'bone':ob.parent_bone,'bounds_raw':[np.min([v.co[:] for v in ob.data.vertices],axis=0).tolist(),np.max([v.co[:] for v in ob.data.vertices],axis=0).tolist()],'bounds_evaluated':[co[np.unique(tr)].min(0).tolist(),co[np.unique(tr)].max(0).tolist()] if len(tr) else None,'uv':[l.name for l in ob.data.uv_layers],'groups':[v.name for v in ob.vertex_groups],'materials':[(s.material.name,s.material.get('team_colour')) for s in ob.material_slots],'mods':[(m.name,m.type) for m in ob.modifiers]}
 if 'Front_Quarter' in ob.name:
  rec['front_grid_samples']={str(row):[[col,list(ob.data.vertices[row*129+col].co)] for col in [0,16,32,48,63,64,65,80,96,112,128]] for row in [0,8,16,24,32]}
 if 'Shield' in ob.name and not ob.hide_render:
  rec['objects'][ob.name]['faces_sample']=[{'vertices':list(p.vertices),'mat':p.material_index,'normal':list(p.normal)} for p in list(ob.data.polygons)[:10]]
  rec['objects'][ob.name]['material_nodes']={s.material.name:[(n.name,n.type) for n in s.material.node_tree.nodes] for s in ob.material_slots if s.material.node_tree}
(out/'probe.json').write_text(json.dumps(rec,indent=2,default=list));print('## probe',json.dumps(rec,default=list),flush=True)
