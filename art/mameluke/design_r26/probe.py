import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
m=json.loads((H.parent/'design_r25/manifest.json').read_text());p=Path(m['candidate']);assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update();rec=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render:
  co,tris=gk.world_mesh(o);lo=co.min(0);hi=co.max(0);inbelt=((co[:,2]>1.4)&(co[:,2]<1.95)&(np.abs(co[:,0])<.35)&(co[:,1]<-.25)).sum()
  rec.append({'name':o.name,'vertices':len(o.data.vertices),'evaluated_vertices':len(co),'belt_area_vertices':int(inbelt),'bounds':[lo.tolist(),hi.tolist()],'materials':[s.material.name if s.material else None for s in o.material_slots],'modifiers':[(mod.name,mod.type) for mod in o.modifiers]})
(H/'probe.json').write_text(json.dumps({'source':str(p),'source_sha256':m['candidate_sha256'],'visible_objects':rec},indent=2));print('## visible belt candidates',json.dumps([x for x in rec if x['belt_area_vertices'] or any(k in x['name'].lower() for k in ['belt','buckle'])]),flush=True)
