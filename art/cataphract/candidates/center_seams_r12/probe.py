import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/center_seams_r12';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,common as c,render_sprites as rs
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
rig=bpy.data.objects['AnimalArmature'];horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];hc,ht=gk.world_mesh(horse);record={'source_sha256':spec['source_sha256'],'horse_groups':[(g.name,sum(any(w.group==g.index and w.weight>.05 for w in v.groups) for v in horse.data.vertices)) for g in horse.vertex_groups if 'tail' in g.name.lower()],
 'tail_bones':{b.name:{'rest_head':list(b.head_local),'rest_tail':list(b.tail_local),'head_world':list(rig.matrix_world@rig.pose.bones[b.name].head),'tail_world':list(rig.matrix_world@rig.pose.bones[b.name].tail)} for b in rig.data.bones if 'tail' in b.name.lower()},'armor':{}}
adj=[set() for _ in horse.data.vertices]
for e in horse.data.edges:a,b=e.vertices;adj[a].add(b);adj[b].add(a)
seen=set();tails=[]
for i in range(len(adj)):
 if i in seen:continue
 seen.add(i);stack=[i];ids=[]
 while stack:
  a=stack.pop();ids.append(a)
  for b in adj[a]-seen:seen.add(b);stack.append(b)
 raw=np.array([list(horse.data.vertices[a].co) for a in ids]);lo=raw.min(0);hi=raw.max(0)
 if max(abs(lo[0]),abs(hi[0]))<.11 and lo[1]>.29 and lo[2]<.72 and hi[2]>1.15:
  tails+=ids;record['tail_component']={'vertices':len(ids),'raw_bounds':[lo.tolist(),hi.tolist()],'world_bounds':[hc[ids].min(0).tolist(),hc[ids].max(0).tolist()]}
record['tail_component']['root_width_samples']={str(z):np.ptp(hc[[i for i in tails if z-.04<hc[i,2]<z+.04]],axis=0).tolist() for z in [1.25,1.35,1.45] if len([i for i in tails if z-.04<hc[i,2]<z+.04])>1}
for name in [c.FRONT,c.HIND]:
 ob=bpy.data.objects[name];co,tr=gk.world_mesh(ob);used=np.unique(tr);raw=np.array([list(v.co) for v in ob.data.vertices]);gr=ob.vertex_groups['Tail_parting_edges'];tail=[v.index for v in ob.data.vertices if any(w.group==gr.index and w.weight>.5 for w in v.groups)]
 record['armor'][name]={'raw_vertices':len(raw),'evaluated_vertices':len(co),'used':len(used),'modifiers':[(m.name,m.type,m.show_viewport) for m in ob.modifiers],'group_names':[g.name for g in ob.vertex_groups],
  'tail_edge_raw_coords':[raw[i].tolist() for i in tail], 'world_bounds':[co[used].min(0).tolist(),co[used].max(0).tolist()]}
 for m in ob.modifiers:
  if m.type=='SOLIDIFY':m.show_viewport=False
 bpy.context.view_layer.update();base,bt=gk.world_mesh(ob);counts={}
 for t in bt:
  for a,b in zip(t,np.roll(t,-1)):k=tuple(sorted((int(a),int(b))));counts[k]=counts.get(k,0)+1
 edges=[k for k,v in counts.items() if v==1];record['armor'][name]['rear_boundary_points']=[base[i].tolist() for i in sorted({int(i) for a,b in edges for i in [a,b] if base[i,1]>.45 and abs(base[i,0])<.15})]
 np.savez(OUT/(name+'.npz'),co=base,tr=bt,raw=raw)
 for m in ob.modifiers:
  if m.type=='SOLIDIFY':m.show_viewport=True
 bpy.context.view_layer.update()
(OUT/'probe.json').write_text(json.dumps(record,indent=2));print('## center seam probe',json.dumps({k:v for k,v in record.items() if k!='armor'}),flush=True)
# Complaint-focused source views; no material edits or source save.
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False
frames=OUT/'frames';frames.mkdir(exist_ok=True)
for facing,label,target,scale in [(3,'source_front',Vector((0,-.86,.92)),1.08),(7,'source_rear',Vector((0,.62,1.02)),1.10)]:
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();cam=gk.ensure_camera('R12_Source_Parting');gk.aim_camera(cam,rig.matrix_world@target,Vector((0,.99,-.14)),scale);gk.render_png(cam,frames/(label+'.png'),(850,850));print('## source center rendered',label,flush=True)
