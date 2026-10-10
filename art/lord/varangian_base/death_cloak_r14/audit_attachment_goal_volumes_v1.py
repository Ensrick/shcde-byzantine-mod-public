"""Look for contained static attachment targets and close nonadjacent pins."""
import bpy,bmesh,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path[:0]=[str(here),str(here.parents[2]/'tools')]
import gear_kit as gk
from outer_guard_envelope import winding_samples
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted({v.index for v in cloth.data.vertices for x in v.groups if x.group==group.index and x.weight>0})
q=np.array([tuple(cloth.data.shape_keys.key_blocks['Neckline target 120'].data[i].co) for i in pins]);rows=[]
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or ob.hide_render or ob.name in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']:continue
 v,t=gk.world_mesh(ob)
 if not len(v):continue
 mesh=bpy.data.meshes.new('R14 read-only closed-volume probe');mesh.from_pydata(v.tolist(),[],t.tolist());bm=bmesh.new();bm.from_mesh(mesh)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
 closed=all(len(e.link_faces)==2 for e in bm.edges);boundary=sum(len(e.link_faces)!=2 for e in bm.edges);bm.free();bpy.data.meshes.remove(mesh)
 winding=winding_samples(q,v,t);inside=[dict(vertex=pins[i],winding=float(w)) for i,w in enumerate(winding) if abs(w)>.5]
 rows.append(dict(object=ob.name,closed=closed,nonmanifold_or_boundary_edges=boundary,inside_winding_witnesses=inside))
edges={tuple(sorted(e.vertices)) for e in cloth.data.edges};close=[]
for a,i in enumerate(pins):
 for b in range(a+1,len(pins)):
  j=pins[b];d=float(np.linalg.norm(q[a]-q[b]))
  if d<.002:close.append(dict(a=i,b=j,distance_m=d,shares_edge=tuple(sorted((i,j))) in edges))
record=dict(frame=120,attachments=120,body_volume_rows=rows,close_attachment_pairs=close,
 scope='Single static actual nominal target sample, per-visible-object winding and welded closure metadata. Open/mixed/self-intersecting meshes do not establish solid containment; no full649-volume or solver-causality proof. Close pins are not a self-collision verdict.')
(folder/'attachment_goal_volume_120.json').write_text(json.dumps(record,indent=2))
print('## Static attachment volume witnesses',[(r['object'],len(r['inside_winding_witnesses']),r['closed']) for r in rows if r['inside_winding_witnesses']],flush=True)
print('## Close attachment pairs',len(close),'not-edge',sum(not r['shares_edge'] for r in close),flush=True)
