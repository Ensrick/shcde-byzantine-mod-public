import bpy,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
meta=json.loads((H/'capture_receipt.json').read_text());raw=np.load(W/'native_physics_raw.npz');source=np.load(W/'capture.npz')
bpy.ops.wm.open_mainfile(filepath=str(W/'Native_Physics_Setup_R53.blend'))
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];ids={g.index for g in horse.vertex_groups if 'Leg' in g.name or 'Shoulder' in g.name or g.name.startswith('FF')}
selected={v.index for v in horse.data.vertices if sum(g.weight for g in v.groups if g.group in ids)>.5}
horse.data.calc_loop_triangles();faces=[tuple(p.vertices) for p in horse.data.loop_triangles if all(i in selected for i in p.vertices)]
out=[]
for phase in [4,6,9]:
 ht=BVHTree.FromPolygons(source['collider_Horse'][phase].tolist(),faces,all_triangles=True)
 for name in meta['armor']:
  ob=bpy.data.objects['R50_Physics_'+name];mod=next(m for m in ob.modifiers if m.type=='CLOTH');vg=ob.vertex_groups[mod.settings.vertex_group_mass]
  topology=[list(p.vertices) for p in ob.data.polygons]
  q=raw[name][phase];at=BVHTree.FromPolygons(q.tolist(),topology);pairs=at.overlap(ht)
  ids=sorted({p[0] for p in pairs});z=[float(q[topology[i],2].mean()) for i in ids]
  pins={v.index for v in ob.data.vertices if any(g.group==vg.index and g.weight>.99 for g in v.groups)}
  out.append({'phase':phase,'surface':name,'raw_pairs':len(pairs),'contact_faces':len(ids),'z_range':[min(z),max(z)] if z else [],'all_pinned_faces':sum(all(v in pins for v in topology[i]) for i in ids),'any_pinned_faces':sum(any(v in pins for v in topology[i]) for i in ids),'face_vertices':[{'ids':topology[i],'points':q[topology[i]].tolist()} for i in ids]})
(H/'contact_localization.json').write_text(json.dumps(out,indent=2));print('## contact localization',json.dumps([{k:v for k,v in x.items() if k!='face_vertices'} for x in out]),flush=True)
