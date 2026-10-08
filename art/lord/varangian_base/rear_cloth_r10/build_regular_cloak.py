"""R10 isolated garment rebuild. No body/action/equipment changes or raw edits."""
import bpy,sys,json,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent.parent;sys.path[:0]=[str(P.parents[1]/'tools'),str(P)]
import gear_kit as gk,anim_cookbook as ac
from closed_surface_clearance_r8h import ClosedSurfaceClearance
OUT=Path(sys.argv[-1]);assert not OUT.exists();OUT.mkdir(parents=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);assert sha(source)=='f43765c50d7031bdd22da6234920bd3b6d06215ffb7569dae416e4a196d02f78'
prior=json.loads((source.parent/'report.json').read_text());sc=bpy.context.scene
old=bpy.data.objects['Lord_R10_Native_Free_Cloak'];oldcl=next(m for m in old.modifiers if m.type=='CLOTH');oldcl.show_viewport=False
sc.frame_set(120);bpy.context.view_layer.update();seed=np.array([v.co[:] for v in old.data.shape_keys.key_blocks[0].data])
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix
# Open U: left clasp -> rear neckline -> right clasp. Uniform arc spacing.
path=seed[list(range(24,-1,-1))+list(range(225,249))]
dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
COLS=49;ROWS=9;BACK_FIRST=12;BACK_LAST=36;BC=25;BR=33
neck=path.copy()
oldgroup=old.vertex_groups[oldcl.settings.vertex_group_mass]
oldpins={v.index for v in old.data.vertices if any(w.group==oldgroup.index and w.weight>.99 for w in v.groups)}
path_ids=list(range(24,-1,-1))+list(range(225,249))
pins=[i for i,source_id in enumerate(path_ids) if source_id in oldpins]
theta=np.linspace(-2.8,2.8,COLS)
outer=np.stack([.005+.34*np.sin(theta),.065+.285*np.cos(theta),1.30-.025*np.abs(np.sin(theta))],axis=1)
# The front corners finish immediately below the protected clasp; do not grow a bib.
for j in range(COLS):
 fade=max(0,(abs(theta[j])-2.0)/.8)
 endpoint=neck[j]+np.array([-.018 if j<COLS/2 else .018,0,-.035])
 outer[j]=(1-fade)*outer[j]+fade*endpoint
points=[];uvs=[]
for r in range(ROWS):
 u=r/(ROWS-1)
 for j in range(COLS):
  q=(1-u)*neck[j]+u*outer[j];q=q.copy();q[2]+=.015*math.sin(math.pi*u)
  points.append(q);uvs.append((j/(COLS-1),1-u*.23))
points=np.array(points)
# Fit new rest pattern outside closed supports, before simulation only.
volumes=[]
for name in ['R8H9 solid torso support','R10 active collision Lord_Helmet_Cylinder.001','R10 active collision Lord_Helmet_Plane','R8H14 closed upper sleeve r','R8H14 closed upper sleeve l']:
 v,t=gk.world_mesh(bpy.data.objects[name]);volumes.append((name,ClosedSurfaceClearance(v,t)))
adjusted={}
for i in range(len(points)):
 if i in pins:continue
 for repeat in range(12):
  changed=False
  for name,vol in volumes:
   signed=vol.signed(points[i])
   if signed<.016:
    q,n,face,d=vol.tree.find_nearest(Vector(points[i]));normal=np.array(n)
    if vol.signed(np.array(q)+normal*.018)<0:normal=-normal
    points[i]=np.array(q)+normal*.018;changed=True;adjusted[i]=True
  if not changed:break
 else:raise AssertionError(('Rest fit did not converge',i))
faces=[]
for r in range(ROWS-1):
 for j in range(COLS-1):
  a=r*COLS+j;faces.append((a,a+1,a+1+COLS,a+COLS))
back_seed=seed[459:].reshape(32,17,3)
back=np.empty((BR,BC,3));back[0]=points[(ROWS-1)*COLS+BACK_FIRST:(ROWS-1)*COLS+BACK_LAST+1]
for r in range(1,BR):
 back[r]=np.stack([np.interp(np.linspace(0,16,BC),np.arange(17),back_seed[r-1,:,k]) for k in range(3)],axis=1)
oldseam=np.stack([np.interp(np.linspace(0,16,BC),np.arange(17),seed[[200,175,150,125,100,75,50,25,0,249,274,299,324,349,374,399,424],k]) for k in range(3)],axis=1)
delta=back[0]-oldseam
for r in range(1,10):back[r]+=delta*(1-r/10)
allpoints=list(points)
for r in range(1,BR):
 for j in range(BC):allpoints.append(back[r,j]);uvs.append((j/(BC-1),.77*(1-r/(BR-1))))
def bi(r,j):return (ROWS-1)*COLS+BACK_FIRST+j if r==0 else ROWS*COLS+(r-1)*BC+j
for r in range(BR-1):
 for j in range(BC-1):faces.append((bi(r,j),bi(r,j+1),bi(r+1,j+1),bi(r+1,j)))
allpoints=np.array(allpoints);N=len(allpoints)
mesh=bpy.data.meshes.new('R10 continuous open-front mantle and cape');mesh.from_pydata(allpoints.tolist(),[],faces);mesh.update()
uv=mesh.uv_layers.new(name='UVMap')
for p in mesh.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=uvs[vi]
for material in old.data.materials:mesh.materials.append(material)
attr=mesh.attributes.new('sprite_team','FLOAT','FACE');attr.data.foreach_set('value',[1.]*len(faces))
old.name='R9 archived native garment';old.hide_render=True;old.hide_set(True)
cape=bpy.data.objects.new('Lord_R10_Native_Free_Cloak',mesh);sc.collection.objects.link(cape);cape['team_colour']=1.
cape['native_physics_scope']='One regular U mantle sewn directly into rear cape; one-row neckline attachment; no shoulder pins'
group=cape.vertex_groups.new(name='R10 collar attachments with free arm clearance');group.add(pins,1,'REPLACE')
cape.shape_key_add(name='R10 fixed fitted basis');rest=cape.shape_key_add(name='R10 fixed fitted rest')
local=np.array([chest0.inverted()@Vector(p) for p in allpoints])
for f in range(1,301):
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 key=cape.shape_key_add(name=f'R10 collar target {f:03d}');q=allpoints.copy()
 q[pins]=np.array([chest@Vector(local[i]) for i in pins]);key.data.foreach_set('co',q.ravel())
 key.value=0;key.keyframe_insert('value',frame=f-1);key.value=1;key.keyframe_insert('value',frame=f);key.value=0;key.keyframe_insert('value',frame=f+1)
for fc in ac.channelbag(mesh.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
cl=cape.modifiers.new('R10 native continuous cloth','CLOTH')
# Copy physical recipe, including effector isolation. Only topology/attachment,
# mass per vertex (same total) and the declared zero-wind control differ.
for src,dst in [(oldcl.settings,cl.settings),(oldcl.collision_settings,cl.collision_settings),(oldcl.settings.effector_weights,cl.settings.effector_weights)]:
 for prop in src.bl_rna.properties:
  if prop.is_readonly or prop.identifier=='rna_type':continue
  try:setattr(dst,prop.identifier,getattr(src,prop.identifier))
  except (TypeError,AttributeError):pass
cl.settings.vertex_group_mass=group.name;cl.settings.rest_shape_key=rest;cl.settings.mass=2.006/N
assert abs(cl.settings.mass*N-2.006)<1e-5
cl.show_viewport=cl.show_render=False
wind=bpy.data.objects['Lord R11 steady headwind'];wind.field.strength=0
# Fixed seam vertices and fully fixed edges sampled <=3mm at all181 poses.
pinchecks=[];bad=[]
for f in range(120,301):
 sc.frame_set(f);bpy.context.view_layer.update();v,_=gk.world_mesh(cape)
 samples=[v[i] for i in pins]
 for j in range(COLS-1):
  if j not in pins or j+1 not in pins:continue
  a,b=v[j],v[j+1]
  for u in np.linspace(0,1,max(2,int(np.ceil(np.linalg.norm(a-b)/.003))+1)):samples.append((1-u)*a+u*b)
 minimum=1e9
 for name in ['R8H9 solid torso support','R10 active collision Lord_Helmet_Cylinder.001','R10 active collision Lord_Helmet_Plane','R8H14 closed upper sleeve r','R8H14 closed upper sleeve l']:
  q,t=gk.world_mesh(bpy.data.objects[name]);vol=ClosedSurfaceClearance(q,t)
  distances=[]
  for p in samples:
   try:distances.append(vol.signed(p))
   except AssertionError as error:
    (OUT/'invalid_collider.json').write_text(json.dumps(dict(frame=f,collider=name,point=p.tolist(),error=str(error)),indent=2))
    raise AssertionError((f,name,p.tolist(),str(error))) from error
  d=min(distances);minimum=min(minimum,d)
  if d<.010:bad.append(dict(frame=f,collider=name,signed=d))
 pinchecks.append(dict(frame=f,minimum_signed_clearance_m=minimum))
 if f%20==0:print('## collar audit',f,'minimum',minimum,flush=True)
preflight=dict(samples='Fixed collar vertices and fully fixed edges sampled <=3mm;181 actual poses; five closed supports. Unpinned frontal rim is NOT a fixed-goal clearance claim.',threshold_m=.010,pass_clearance=not bad,failed=bad,per_frame=pinchecks,
 adjusted_initial_vertices=len(adjusted),vertices=N,pins=pins,mantle_vertices=ROWS*COLS,faces=len(faces))
(OUT/'preflight.json').write_text(json.dumps(preflight,indent=2));np.savez_compressed(OUT/'rest_pattern.npz',positions=allpoints,pins=np.array(pins),faces=np.array(faces))
sc.frame_start=120;sc.frame_end=300;sc.frame_set(120);bpy.context.preferences.filepaths.save_version=0
setup=OUT/'Lord_Right_R10_NATIVE_SETUP.blend';bpy.ops.wm.save_as_mainfile(filepath=str(setup),compress=True)
report=dict(prior);report.update(setup=str(setup),setup_sha256=sha(setup),cloth_vertices=N,pins=len(pins),review_frames=[120,300],headwind={**prior['headwind'],'strength':0},rebuild_recipe_sha256=sha(__file__),scope='New continuous cloak pattern; no solve or promotion; exact body/actions retained; zero-wind geometry control')
report['cloth_parameters']['mass_per_vertex']=float(cl.settings.mass)
(OUT/'report.json').write_text(json.dumps(report,indent=2));print('## R10 pattern',N,len(faces),'collar clearance',not bad,'failed',len(bad),'min',min(r['minimum_signed_clearance_m'] for r in pinchecks),flush=True)
assert not bad,'New collar is not feasible through complete motion; do not simulate'
