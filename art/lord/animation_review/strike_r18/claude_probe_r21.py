"""Read-only probe of an R21 cloth review scene (Claude, 2026-10-05).

Modes (last argv):
  timeline  every review frame: actual display cape crossings against every
            rendered mesh, collider vertex counts and manifold state.
  closeup   Eevee close-ups of the right shoulder/arm region, late recovery.
Writes into the scene's own folder; never saves the .blend.
"""
import bpy,json,sys,os
import numpy as np
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;ART=P.parents[2];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk
from mathutils.bvhtree import BVHTree
BVH=lambda q,t:BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
OUT=Path(bpy.data.filepath).parent;scene=bpy.context.scene;mode=sys.argv[-1]
cape=bpy.data.objects.get('Lord_R21_Simulated_Cape_Bake')  # absent in pre-cloth scenes (close-ups only)
def manifold(ob):
 import bmesh
 bm=bmesh.new();bm.from_mesh(ob.data);n=sum(1 for e in bm.edges if not e.is_manifold);b=sum(1 for e in bm.edges if e.is_boundary);bm.free();return n,b
if mode=='timeline':
 visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=cape]
 colliders=[o for o in scene.objects if o.type=='MESH' and any(m.type=='COLLISION' for m in o.modifiers)]
 info=dict(visible=[o.name for o in visible],colliders={},manifold={})
 for o in visible:info['manifold'][o.name]=manifold(o)
 rows=[];counts={o.name:set() for o in colliders}
 for f in range(scene.frame_start,scene.frame_end+1):
  scene.frame_set(f);bpy.context.view_layer.update();cb=gk.world_bvh(cape);hit={}
  for o in visible:
   n=len(cb.overlap(gk.world_bvh(o)))
   if n:hit[o.name]=n
  for o in colliders:
   ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();counts[o.name].add(len(me.vertices));ev.to_mesh_clear()
  rows.append(dict(frame=f,crossings=hit))
  if hit or f%10==0:print('##',f,hit,flush=True)
 info['collider_vertex_counts']={k:sorted(v)[:5]+(['...',len(v),'distinct'] if len(v)>5 else []) for k,v in counts.items()}
 info['frames']=rows
 (OUT/'claude_probe_timeline.json').write_text(json.dumps(info,indent=1));print('## collider vertex counts',json.dumps(info['collider_vertex_counts']),flush=True)
 print('## non-manifold/boundary edges',json.dumps({k:v for k,v in info['manifold'].items() if v[0]}),flush=True)
if mode.startswith('closeup'):
 import render_sprites as rs
 cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
 scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=16
 # closeup[:frames[:region]]; region 'waist' frames the back hem and belt.
 parts=mode.split(':');frames=[int(x) for x in parts[1].split(',')] if len(parts)>1 else [180,190,200,205,210,215,220];region=parts[2] if len(parts)>2 else 'shoulder'
 folder=OUT/('claude_closeups' if region=='shoulder' else 'claude_closeups_'+region);folder.mkdir(exist_ok=True)
 cam=gk.ensure_camera('Claude close-up');target={'shoulder':Vector((-.17,-.08,1.50)),'waist':Vector((0,.05,1.05)),'collar':Vector((0,0,1.45)),'clasp':None,'arms':Vector((0,-.2,1.35))}[region]
 views={'shoulder':{'front_right':(-1.6,-2.4,1.9),'right':(-2.8,0,1.6),'rear_right':(-1.6,2.4,1.9),'top_right':(-1.2,-1.0,3.2)},
  'waist':{'rear':(0,2.8,1.3),'rear_left':(1.8,2.2,1.2),'rear_right':(-1.8,2.2,1.2),'left':(2.8,0,1.1)},
  'collar':{'front_left':(1.6,-2.4,1.9),'left':(2.8,0,1.7),'rear_left':(1.6,2.4,2.0),'front_right':(-1.6,-2.4,1.9),'rear_right':(-1.6,2.4,2.0)},
  'clasp':{'front':(0,-3,1.4),'front_left':(1.8,-2.4,1.4),'front_right':(-1.8,-2.4,1.4),'below':(0,-2.2,0.2)},
  'arms':{'front':(0,-3,1.5),'top':(0,-.6,3.4),'front_left':(1.9,-2.3,1.6),'front_right':(-1.9,-2.3,1.6)}}[region]
 if region=='collar':
  # Diagnostic only, in memory: paint the under-armour body flat green so any
  # body surface showing through the cape is unmistakable. Never saved.
  g=bpy.data.materials.new('Claude diagnostic green');g.use_nodes=True;nt=g.node_tree;nt.nodes.clear();em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(0,1,0,1);o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs[0],o.inputs[0])
  body=bpy.data.objects['Male_Peasant_Body']
  for slot in body.material_slots:slot.link='OBJECT';slot.material=g
 for n,loc in views.items():
  if target is not None:cam.location=loc;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  cam.data.ortho_scale=.8 if region=='collar' else 1.4 if region=='arms' else 1.1
  for f in frames:
   scene.frame_set(f);bpy.context.view_layer.update()
   if region=='clasp':
    # Follow the clasp: the camera keeps its offset from the clasp's evaluated centre.
    cq,_=gk.world_mesh(bpy.data.objects['Lord_Cloak_Gold_Clasp']);c=Vector(cq.mean(0).tolist());cam.location=c+(Vector(loc)-Vector((0,0,1.4)));cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.45
   p=folder/f'{n}_{f:03d}.png';gk.render_png(cam,p,(400,400))
  print('## closeup',n,flush=True)
if mode=='locate':
 raw=np.load(OUT/'cloth_raw.npz');pins=set(raw['pins'].tolist());rows=[]
 for f in ([int(x) for x in os.environ['LORD_LOCATE_FRAMES'].split(',')] if os.environ.get('LORD_LOCATE_FRAMES') else [60,80,100,120,140,160,180,200,210,220]):
  scene.frame_set(f);bpy.context.view_layer.update();q,ct=gk.world_mesh(cape);cb=gk.world_bvh(cape)
  for name in ['Male_Peasant_Body','Lord_Cloak_Gold_Clasp','CC0_Head_Only','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Male_Peasant_Arms','Lord_Varangian_Bracer_R','Lord_Guard_R3_Bound_Sleeve_R']:
   ob=bpy.data.objects[name];oq,ot=gk.world_mesh(ob);pairs=cb.overlap(BVH(oq,ot))
   if not pairs:continue
   cids={int(v)%1225 for i,j in pairs for v in ct[i]};oids={int(v) for i,j in pairs for v in ot[j]}
   bones={}
   for v in oids:
    gs=ob.data.vertices[v].groups if v<len(ob.data.vertices) else []
    if gs:g=max(gs,key=lambda g:g.weight);n=ob.vertex_groups[g.group].name;bones[n]=bones.get(n,0)+1
   rows.append(dict(frame=f,object=name,pairs=len(pairs),cape_vertices=len(cids),pinned=len(cids&pins),cape_ids=sorted(cids)[:60],object_bones=bones,bounds=[oq[list(oids)].min(0).round(3).tolist(),oq[list(oids)].max(0).round(3).tolist()]))
   print('##',f,name,len(pairs),'cape',len(cids),'pinned',len(cids&pins),bones,flush=True)
 (OUT/'claude_probe_locate.json').write_text(json.dumps(rows,indent=1))
if mode=='bakecheck':
 # Display bake must equal raw solver output at every integer review frame
 # (before its Solidify thickness, disabled here in memory only).
 raw=np.load(OUT/'cloth_raw.npz')['positions'];sol=[m for m in cape.modifiers if m.type=='SOLIDIFY']
 for m in sol:m.show_viewport=False
 errs=[]
 for f in range(scene.frame_start,scene.frame_end+1):
  scene.frame_set(f);bpy.context.view_layer.update();q,_=gk.world_mesh(cape);errs.append(float(np.abs(q-raw[f-1]).max()))
 r=dict(frames=[scene.frame_start,scene.frame_end],max_abs_error_m=max(errs),worst_frame=scene.frame_start+int(np.argmax(errs)),raw_frames=int(raw.shape[0]),vertices=int(raw.shape[1]))
 (OUT/'claude_bakecheck.json').write_text(json.dumps(r,indent=1));print('## bakecheck',json.dumps(r),flush=True)
if mode=='depth':
 # Signed depth of cape vertices under the visible jacket (Male_Peasant_Body),
 # plus a ray test of the jacket's face orientation (outward normals expected).
 sol=[m for m in cape.modifiers if m.type=='SOLIDIFY']
 for m in sol:m.show_viewport=False
 raw=np.load(OUT/'cloth_raw.npz');pins=set(raw['pins'].tolist());body=bpy.data.objects['Male_Peasant_Body'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
 for f in [60,100,140,176,180,200,220]:
  scene.frame_set(f);bpy.context.view_layer.update();bq,bt=gk.world_mesh(body);tree=BVH(bq,bt);q,_=gk.world_mesh(cape)
  c=rig.matrix_world@rig.pose.bones['spine_03'].head;orient=[]
  for d in [(0,-1,0),(0,1,0),(1,0,0),(-1,0,0),(.7,0,.7),(-.7,0,.7),(.7,-.7,0),(-.7,-.7,0),(.7,.7,0),(-.7,.7,0)]:
   d=Vector(d).normalized();o=c+d*1.0;hit,n,i,dist=tree.ray_cast(o,-d)
   if hit is not None:orient.append(round(float(n.dot(d)),2))
  inside=[];depths=[]
  for k,p in enumerate(q):
   near,n,i,dist=tree.find_nearest(Vector(p))
   if near is not None and dist<.06 and n.dot(Vector(p)-near)<0:inside.append(k);depths.append(dist)
  rows.append(dict(frame=f,orientation_dots=orient,inside=len(inside),inside_pinned=len(set(inside)&pins),max_depth_mm=round(1000*max(depths),1) if depths else 0,p95_depth_mm=round(1000*float(np.percentile(depths,95)),1) if depths else 0))
  print('## depth',json.dumps(rows[-1]),flush=True)
 (OUT/'claude_body_depth.json').write_text(json.dumps(rows,indent=1))
if mode=='sleeve_jacket':
 # Pre-existing model contact, independent of the cape: sleeves against the jacket.
 rows=[]
 for f in range(scene.frame_start,scene.frame_end+1,5):
  scene.frame_set(f);bpy.context.view_layer.update();b=gk.world_bvh(bpy.data.objects['Male_Peasant_Body'])
  rows.append(dict(frame=f,**{s:len(b.overlap(gk.world_bvh(bpy.data.objects['Lord_Guard_R3_Bound_Sleeve_'+s]))) for s in 'LR'}))
 (OUT/'claude_sleeve_jacket.json').write_text(json.dumps(rows,indent=1));print('## sleeve/jacket pairs',json.dumps(rows),flush=True)
