import bpy,sys,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/leather_tack_r10'
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
record={'objects':[],'materials':{},'hem_boundaries':{}}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH':continue
 record['objects'].append({'name':ob.name,'visible':not ob.hide_render,'verts':len(ob.data.vertices),
  'materials':[s.material.name if s.material else None for s in ob.material_slots],
  'modifiers':[(m.name,m.type) for m in ob.modifiers],'properties':{k:str(ob[k]) for k in ob.keys()}})
for mat in bpy.data.materials:
 if not mat.use_nodes:continue
 record['materials'][mat.name]={'properties':{k:str(mat[k]) for k in mat.keys()},'images':[(n.name,n.image.filepath if n.image else '') for n in mat.node_tree.nodes if n.type=='TEX_IMAGE'],
  'principled':[{s.name:list(s.default_value) if hasattr(s.default_value,'__len__') and not isinstance(s.default_value,str) else s.default_value for s in n.inputs if not s.is_linked} for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED']}
for name in ['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor']:
 ob=bpy.data.objects[name];saved=[(m,m.show_viewport) for m in ob.modifiers if m.type=='SOLIDIFY']
 for m,state in saved:m.show_viewport=False
 bpy.context.view_layer.update();co,tr=gk.world_mesh(ob);counts={}
 for t in tr:
  for a,b in zip(t,np.roll(t,-1)):
   k=tuple(sorted((int(a),int(b))));counts[k]=counts.get(k,0)+1
 edges=[k for k,n in counts.items() if n==1];pts=np.array([(co[a]+co[b])/2 for a,b in edges])
 record['hem_boundaries'][name]={'edges':len(edges),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()],
  'low_edges':[(list(k),list(map(float,(co[k[0]]+co[k[1]])/2))) for k in edges if (co[k[0],2]+co[k[1],2])/2<1.03]}
 for m,state in saved:m.show_viewport=state
(OUT/'probe.json').write_text(json.dumps(record,indent=2));print('## tack probe',json.dumps({'visible_objects':[(x['name'],x['materials']) for x in record['objects'] if x['visible']], 'boundaries':{n:{k:v for k,v in x.items() if k!='low_edges'} for n,x in record['hem_boundaries'].items()}}),flush=True)
