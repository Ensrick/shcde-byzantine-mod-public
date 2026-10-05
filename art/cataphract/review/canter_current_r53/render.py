"""Replay raw native physics against the protected full cantering assembly."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
sys.path.insert(0,str(H));import driver,colors
d=driver.load();c=d['c'];gk=d['gk'];scene=d['scene'];rig=d['rig'];horse=d['horse'];cam=d['cam']
settings=json.loads((H/'physics_settings.json').read_text())
cache_path=W/'native_physics_loop.npz' if (W/'native_physics_loop.npz').exists() else W/'native_physics_raw.npz'
raw=np.load(cache_path)
if cache_path.name=='native_physics_loop.npz':
 closure=json.loads((H/'loop_closure.json').read_text())
 assert c.sha(W/'native_physics_raw.npz')==closure['native_sha256'] and c.sha(cache_path)==closure['loop_sha256'], 'Stale loop cache'
names=[v['output_object'] for v in settings['garments'].values()]
with bpy.data.libraries.load(str(W/'Native_Physics_Baked_R53.blend'),link=False) as (src,dst):dst.objects=names
garments={};edges={};material_bindings={}
for source,ob in zip(settings['garments'],dst.objects):
 scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_viewport=False
 ob.parent=None;ob.matrix_world=Matrix.Identity(4)
 # Restore the effective source slots, not the obsolete mesh-DATA fallback
 # copied by the first new_from_object capture. Physics and UVs are unchanged.
 source_ob=bpy.data.objects[source]
 material_bindings[source]={'source_data_fallback':[m.name if m else None for m in source_ob.data.materials],'source_effective':[{'link':s.link,'material':s.material.name if s.material else None} for s in source_ob.material_slots],'uv_maps':[uv.name for uv in ob.data.uv_layers]}
 assert len(ob.material_slots)==len(source_ob.material_slots)
 for i,slot in enumerate(source_ob.material_slots):ob.material_slots[i].link='DATA';ob.material_slots[i].material=slot.material
 for m in ob.data.materials:
  if m and m.use_nodes:
   for node in m.node_tree.nodes:
    if node.type=='UVMAP':assert ob.data.uv_layers.get(node.uv_map),('Missing approved shader UVs',source,node.uv_map)
 for m in list(ob.modifiers):ob.modifiers.remove(m)
 garments[source]=ob;bpy.data.objects[source].hide_render=True
 armor='Quarter_Armor' in source;plume=source=='Cataphract_Plume'
 if armor:
  counts={};adj={}
  for p in ob.data.polygons:
   for a,b in p.edge_keys:
    k=tuple(sorted((a,b)));counts[k]=counts.get(k,0)+1;adj[k]=tuple(p.vertices)
  q=raw[source][0]
  boundary=[(k,adj[k]) for k,v in counts.items() if v==1 and min(q[k[0],2],q[k[1],2])<1.18]
  verts=[];faces=[]
  for j,((a,b),_) in enumerate(boundary):verts.extend([q[a],q[b],q[b],q[a]]);faces.append(tuple(range(j*4,j*4+4)))
  me=bpy.data.meshes.new(source+'_Leather_Edges');me.from_pydata(verts,[],faces);me.update()
  trim=bpy.data.objects.new(source+'_Simulated_Leather_Edges',me);scene.collection.objects.link(trim)
  old=bpy.data.objects['Cataphract_R10_Hind_Leather_Hem' if 'Hind' in source else 'Cataphract_R15_Split_Front_Leather_Hem']
  me.materials.append(old.data.materials[0]);edges[source]=(trim,boundary)
  so=trim.modifiers.new('Leather thickness','SOLIDIFY');so.thickness=.003
 sub=ob.modifiers.new('Surface subdivision after simulation','SUBSURF');sub.levels=sub.render_levels=1 if armor or plume else 2
 # Preserve the actual collision-tested metal surface. Catmull-Clark shrinkage
 # pulled sewn crown panels into the legs; simple subdivision keeps their shape
 # while the original smooth normals shade the curved native mesh.
 if armor:sub.subdivision_type='SIMPLE'
 if not plume:
  so=ob.modifiers.new('Original cloth thickness','SOLIDIFY');so.thickness=.004 if armor else .002
  if armor:so.offset=1.0  # Native collision-tested surface is the inside of the metal shell.
 for p in ob.data.polygons:p.use_smooth=True
for n in settings['hidden_old_independent_trims']:bpy.data.objects[n].hide_render=True
palette=colors.apply();scene.render.threads=2
checks=[];render_checks=[]
horse_mesh=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
leg_group_ids={g.index for g in horse_mesh.vertex_groups if 'Leg' in g.name or 'Shoulder' in g.name or g.name.startswith('FF')}
leg_vertices={v.index for v in horse_mesh.data.vertices if sum(g.weight for g in v.groups if g.group in leg_group_ids)>.5}
horse_mesh.data.calc_loop_triangles()
leg_faces=[tuple(p.vertices) for p in horse_mesh.data.loop_triangles if all(i in leg_vertices for i in p.vertices)]
assert len(leg_vertices)>1000 and len(leg_faces)>1000,('Empty anatomical leg selection',len(leg_vertices),len(leg_faces))

def leg_tree():
 e=horse_mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 assert len(me.vertices)==len(horse_mesh.data.vertices)
 q=[e.matrix_world@v.co for v in me.vertices];e.to_mesh_clear()
 return BVHTree.FromPolygons(q,leg_faces,all_triangles=True)

def update(phase):
 d['apply'](phase)
 for name,ob in garments.items():
  q=raw[name][phase];ob.data.vertices.foreach_set('co',q.ravel());ob.data.update()
  if name in edges:
   trim,boundary=edges[name];v=[]
   for (a,b),face in boundary:
    center=q[list(face)].mean(axis=0);p=q[a];r=q[b]
    normal=np.cross(r-p,center-p);normal/=max(np.linalg.norm(normal),1e-9)
    inside=center-(p+r)*.5;inside/=max(np.linalg.norm(inside),1e-9)
    off=normal*.002;v.extend([p+off,r+off,r+inside*.018+off,p+inside*.018+off])
   trim.data.vertices.foreach_set('co',np.array(v).ravel());trim.data.update()
 bpy.context.view_layer.update()

def mesh_tree(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
 q=[e.matrix_world@v.co for v in me.vertices];faces=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(q,faces,all_triangles=True)

def render(view,path):
 before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [rig,horse]}
 direction={'game':(-.612,.612,-.5),'quarter':(-.72,.7,-.24),'side':(1,0,-.16),'cloth':(-.5,.85,-.13)}[view]
 gk.aim_camera(cam,Vector((0,-.02,1.28)) if view!='cloth' else Vector((0,.08,1.93)),direction,3.45 if view!='cloth' else 1.5)
 gk.render_png(cam,path,(640,640));bpy.context.view_layer.update()
 drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [rig,horse] for n,m in before[o.name].items())
 assert drift<2e-6,('Render reset',path,drift)
 render_checks.append({'image':str(path),'pose_drift':drift})

probe='--probe' in sys.argv
verify='--verify-only' in sys.argv
for phase in range(33):
 update(phase)
 legs=leg_tree()
 overlaps={n:len(mesh_tree(ob).overlap(legs)) for n,ob in garments.items() if 'Quarter_Armor' in n}
 checks.append({'phase':phase,'armor_vs_leg_triangle_pairs':overlaps,'leg_vertices':len(leg_vertices),'leg_triangles':len(leg_faces),'scope':'All front/rear upper/lower legs, feet and shoulder-weighted triangles (>50% limb weight on all vertices); actual rendered armor subdivision and thickness. Rest of body contacts are not leg penetration evidence.'})
 if phase==32 or verify or (probe and phase not in [0,4,8,18,24]):continue
 for view in ['game','quarter','side','cloth']:
  out=W/('probe' if probe else 'frames')/view;out.mkdir(parents=True,exist_ok=True);render(view,out/f'p{phase:02d}.png')
 print('## native physics review',phase+1,'of 32',flush=True)
update(0)
for view,direction in ([] if verify else [('front',(0,1,-.12)),('back',(0,-1,-.12))]):
 gk.aim_camera(cam,Vector((0,-.02,1.28)),direction,3.45)
 gk.render_png(cam,W/'review'/f'{view}.png',(640,640))
colors.apply('blue')
# Appended cloth materials may have Blender's duplicate-name suffix; update
# their actual node branches too, rather than relying on original datablock names.
for ob in garments.values():
 for m in ob.data.materials:
  if not m or not m.use_nodes:continue
  nt=m.node_tree
  if nt.nodes.get('R36_Team_Depth'):nt.nodes['R36_Team_Depth'].inputs[0].default_value=colors.BLUE
  if m.name.startswith('Cataphract_Plume_Team'):nt.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*tuple(.56*v for v in colors.BLUE),1)
gk.aim_camera(cam,Vector((0,-.02,1.28)),(-.72,.7,-.24),3.45)
if not verify:gk.render_png(cam,W/'review'/'team_blue.png',(640,640))
assert c.sha(d['source'])==d['ref']['scene_sha256'] and c.sha(R/d['donor']['proof'])==d['donor']['proof_sha256']
(H/('verify_manifest.json' if verify else 'probe_manifest.json' if probe else 'manifest.json')).write_text(json.dumps({'installed':False,'status':'PROPOSED; native physics with explicit measured seam closure when loop cache exists, visual and collision review required','palette':palette,'effective_material_bindings':material_bindings,'checks':checks,'protected_pose_checks':d['checks'],'post_render_checks':render_checks,'cache':str(cache_path),'geometry':'Raw native cache retained. Optional explicit seam correction in loop_closure.json; render-only subdivision, thickness and leather boundary strips. No post-bake collision pushout.'},indent=2))
print('## all-frame leg contacts',sum(sum(x['armor_vs_leg_triangle_pairs'].values()) for x in checks),flush=True)

assert not any(any(x["armor_vs_leg_triangle_pairs"].values()) for x in checks), "Rendered armor intersects selected horse leg triangles; see saved manifest"
