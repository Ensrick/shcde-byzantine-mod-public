"""Fit two source arms and a rigid mace; wrists stay in original bind alignment."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());assert cp.sha_file(bpy.data.filepath)==reset['candidate_sha256'];s=bpy.context.scene;s.frame_set(240);rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];oldrig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace'];setup=reset['bind']['setup'];world=np.array(rig.matrix_world);inv=np.linalg.inv(world)
helper=repo/'art/varangian/review/danish_arm_anatomy_r2/fit_pose.py';ns={'__file__':str(helper)};exec(compile(helper.read_text().split('r= Limb(')[0],str(helper),'exec'),ns);euler,fit=[ns[k] for k in ['euler','fit']]
def axes(side):
 h=rig.pose.bones['hand_'+side];H=h.matrix.inverted();roots=np.array([H@rig.pose.bones[n+'_01_'+side].head for n in ['index','middle','ring','pinky']]);tips=np.array([H@rig.pose.bones[n+'_03_'+side].tail for n in ['index','middle','ring','pinky']]);z=roots[0]-roots[-1];z/=np.linalg.norm(z)
 # The actual source knuckle row defines the channel direction. Circle centres
 # from the source curled digit joints define the cup, rather than the wrist.
 rootmid=roots.mean(axis=0);along=np.array([0.,1.,0.]);along-=z*(along@z);along/=np.linalg.norm(along);normal=np.cross(z,along);centres=[];radii=[]
 for n in ['index','middle','ring','pinky']:
  pts=np.array([H@rig.pose.bones[n+'_'+str(i).zfill(2)+'_'+side].head for i in [1,2,3]]+[H@rig.pose.bones[n+'_03_'+side].tail]);q=np.column_stack([pts@along,pts@normal]);A=np.column_stack([2*q,np.ones(len(q))]);x=np.linalg.lstsq(A,(q*q).sum(axis=1),rcond=None)[0];radius=math.sqrt(max(0,x[2]+x[0]**2+x[1]**2));centres.append(along*x[0]+normal*x[1]+z*(pts@z).mean());radii.append(radius)
 c=np.array(centres).mean(axis=0);assert np.isfinite(c).all() and np.linalg.norm(c)<.2 and max(radii)<.08,('Unusable original finger cup',side,c,radii)
 x=along;y=np.cross(z,x);P=np.eye(4);P[:3,0]=x;P[:3,1]=y;P[:3,2]=z;P[:3,3]=c
 return P,dict(roots=roots.tolist(),tips=tips.tolist(),cup_radii=radii,local=P.tolist())
palms={};cup={}
for side in ['r','l']:palms[side],cup[side]=axes(side)
model={};lo=[];hi=[];idx={};rest={b.name:np.array(b.matrix_local) for b in rig.data.bones};parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
for side,d in setup.items():
 ids={}
 for role,n in d['controls'].items():
  ids[role]=[]
  for axis,(a,b) in enumerate(zip(*d['limits'][role])):
   if a!=b:ids[role].append((axis,len(lo)));lo.append(math.radians(a));hi.append(math.radians(b))
 idx[side]=ids
def fk(v):
 transforms={};rotation={}
 for side,d in setup.items():
  for role,n in d['controls'].items():
   xyz=np.zeros(3)
   for a,i in idx[side][role]:xyz[a]=v[i]
   M=np.eye(4);M[:3,:3]=euler(xyz);rotation[n]=M
 def get(n):
  if n in transforms:return transforms[n]
  p=parents[n];base=rest[n] if p is None else get(p)@np.linalg.inv(rest[p])@rest[n];transforms[n]=base@rotation.get(n,np.eye(4));return transforms[n]
 for side in ['r','l']:get('hand_'+side)
 return transforms
count=len(lo);lo=np.array(lo+[-.12,-.48,.95,-3,-1,.23]);hi=np.array(hi+[.12,-.30,1.25,-.25,1,.42])
# Last variables are world midpoint xyz, shaft x/y components and hand spacing.
def goals(v):
 axis=np.array([v[-3],v[-2],1.]);axis/=np.linalg.norm(axis);mid=v[-6:-3];dist=v[-1];return mid+axis*dist/2,mid-axis*dist/2,axis
anchor=np.zeros(count);anchor[list(idx['r']['Elbow'])[0][1]]=math.radians(85-setup['r']['rest_flex_deg']);anchor[list(idx['l']['Elbow'])[0][1]]=math.radians(85-setup['l']['rest_flex_deg'])
target=np.array([0,-.365,1.065]);axisgoal=np.array([-2.,0,1.]);axisgoal/=np.linalg.norm(axisgoal)
def residual(v):
 transforms=fk(v);a=world@transforms['hand_r']@palms['r'];b=world@transforms['hand_l']@palms['l'];r,l,z=goals(v);Sr=(world@transforms['upperarm_r'])[:3,3];Sl=(world@transforms['upperarm_l'])[:3,3];Er=(world@transforms['lowerarm_r'])[:3,3];El=(world@transforms['lowerarm_l'])[:3,3]
 clearance=[]
 for E,W in [(Er,(world@transforms['hand_r'])[:3,3]),(El,(world@transforms['hand_l'])[:3,3])]:
  for t in np.linspace(.05,.95,7):
   p=E*(1-t)+W*t;q=math.sqrt((p[0]/.275)**2+((p[1]-.025)/.255)**2);clearance.append(25*max(0,1-q) if 1.00<p[2]<1.32 else 0)
 return np.r_[30000*(a[:3,3]-r),30000*(b[:3,3]-l),3000*(a[:3,2]/np.linalg.norm(a[:3,2])-z),3000*(b[:3,2]/np.linalg.norm(b[:3,2])-z),60*(v[-6:-3]-target),80*(z-axisgoal),5*(v[-1]-.34),25*(Er-(Sr+np.array([-.085,-.185,-.135]))),25*(El-(Sl+np.array([.085,-.185,-.135]))),200*max(0,Er[2]-Sr[2]+.10),200*max(0,El[2]-Sl[2]+.10),.3*v[:count],clearance]
best=None
if 'checked' in out.name and 'clear' not in out.name:
 cached=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/fit_v5/numerical_fit.json').read_text());v=np.array(cached['parameters']);assert len(v)==len(lo) and np.isfinite(v).all() and (v>=lo).all() and (v<=hi).all();best=v,float(residual(v)@residual(v));print('## R26 replay prior numerical targets under saved native guards',flush=True)
else:
 for attempt in range(8):
  start=np.r_[anchor,[0,-.365,1.065,-2.,0,.34]]
  if attempt:start[:count]+=np.random.default_rng(420+attempt).normal(0,.5,count)
  v,c=fit(residual,start,lo,hi,320)
  if best is None or c<best[1]:best=v,c
  print('## R26 paired original arm fit',attempt,c,flush=True)
v,c=best
(out/'numerical_fit.json').write_text(json.dumps(dict(parameters=v.tolist(),cost=c,limits=[lo.tolist(),hi.tolist()],control_indices=idx,goals=[a.tolist() for a in goals(v)]),indent=2))
for side,d in setup.items():
 for role,n in d['controls'].items():
  xyz=np.zeros(3)
  for a,i in idx[side][role]:xyz[a]=v[i]
  rig.pose.bones[n].rotation_euler=xyz
bpy.context.view_layer.update();r,l,z=goals(v);actual={side:np.array(rig.matrix_world@rig.pose.bones['hand_'+side].matrix)@palms[side] for side in ['r','l']};errors={side:dict(mm=float(np.linalg.norm(actual[side][:3,3]-goal)*1000),axis_deg=float(np.degrees(np.arccos(np.clip((actual[side][:3,2]/np.linalg.norm(actual[side][:3,2]))@z,-1,1))))) for side,goal in [('r',r),('l',l)]};print('## R26 actual cup alignment',json.dumps(errors),flush=True);assert max(e['mm'] for e in errors.values())<2 and max(e['axis_deg'] for e in errors.values())<2,errors
for n,angles in reset['bind']['fingers'].items():
 p=rig.pose.bones[n];p.lock_rotation=(True,)*3;p.lock_location=(True,)*3;p.lock_scale=(True,)*3
 if not p.constraints:
  for kind,value in [('LIMIT_LOCATION',0),('LIMIT_SCALE',1)]:
   constraint=p.constraints.new(kind);constraint.name='R26 no translate or stretch';constraint.owner_space='LOCAL'
   for axis in 'xyz':setattr(constraint,'use_min_'+axis,True);setattr(constraint,'use_max_'+axis,True);setattr(constraint,'min_'+axis,value);setattr(constraint,'max_'+axis,value)
  constraint=p.constraints.new('LIMIT_ROTATION');constraint.name='R26 sealed source-frame bounds';constraint.owner_space='LOCAL';constraint.euler_order='XYZ';constraint.use_transform_limit=True
  for axis,value in zip('xyz',angles):setattr(constraint,'use_limit_'+axis,True);setattr(constraint,'min_'+axis,value);setattr(constraint,'max_'+axis,value)
sys.path.insert(0,str(Path(__file__).parent));from guard import source_guard
guard_report=source_guard(rig,arm,reset);(out/'pre_save_guard.json').write_text(json.dumps(guard_report,indent=2))
# Transport the existing rigid mace by its actual source shaft axis/anchor.
cal=json.loads(Path('D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json').read_text());oldH=oldrig.matrix_world@oldrig.pose.bones['hand_r'].matrix;oldP=oldH@Matrix(cal['palm_r']);oldWorld=mace.matrix_world.copy();localAnchor=oldWorld.inverted()@oldP.translation;oldaxis=oldP.to_3x3().col[2].normalized();rotation=oldaxis.rotation_difference(Vector(z)).to_matrix().to_4x4();newWorld=rotation@oldWorld;newWorld.translation=Vector(r)-newWorld.to_3x3()@localAnchor;mace.animation_data_clear();mace.matrix_world=newWorld
# Keep boots untouched; replace both deforming bracers with rigid source pieces.
bg=bpy.data.objects['Varangian_Armour_BG'];bg.data=bg.data.copy();rawweights=[{bg.vertex_groups[g.group].name:g.weight for g in vert.groups} for vert in bg.data.vertices];selected={side:[] for side in ['l','r']}
for p in bg.data.polygons:
 for side in ['l','r']:
  w=sum(sum(x for n,x in rawweights[i].items() if n in ['lowerarm_'+side,'upperarm_'+side,'hand_'+side,'VG_ANAT_ARM_'+side.upper()+'_Twist']) for i in p.vertices)/len(p.vertices)
  if w>.5:selected[side].append(p.index)
hide={i for rows in selected.values() for i in rows};mask=bg.data.attributes.new('R26_old_armour_hidden','BOOLEAN','FACE');mask.data.foreach_set('value',[p.index in hide for p in bg.data.polygons]);ng=bpy.data.node_groups.new('R26 old bracers hidden only','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');ni=ng.nodes.new('NodeGroupInput');no=ng.nodes.new('NodeGroupOutput');attr=ng.nodes.new('GeometryNodeInputNamedAttribute');attr.data_type='BOOLEAN';attr.inputs['Name'].default_value=mask.name;delete=ng.nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE';ng.links.new(ni.outputs[0],delete.inputs['Geometry']);ng.links.new(attr.outputs['Attribute'],delete.inputs['Selection']);ng.links.new(delete.outputs[0],no.inputs[0]);bg.modifiers.new('R26 replace bracers, original boots retained','NODES').node_group=ng
for side,faces in selected.items():
 assert len(faces)>100;ids=sorted({i for j in faces for i in bg.data.polygons[j].vertices});lookup={i:j for j,i in enumerate(ids)};oldRest=oldrig.matrix_world@oldrig.data.bones['lowerarm_'+side].matrix_local;newRest=rig.matrix_world@rig.data.bones['lowerarm_'+side].matrix_local;map=newRest@oldRest.inverted();coords=[map@(bg.matrix_world@bg.data.vertices[i].co) for i in ids];mesh=bpy.data.meshes.new('R26 source rigid bracer '+side);mesh.from_pydata(coords,[],[[lookup[i] for i in bg.data.polygons[j].vertices] for j in faces]);mesh.update();mesh.materials.append(bpy.data.materials['Lord_R38_Gold_07']);uv=mesh.uv_layers.new(name='UVMap')
 for p,j in zip(mesh.polygons,faces):
  p.use_smooth=True
  for li,oldli in zip(p.loop_indices,bg.data.polygons[j].loop_indices):uv.data[li].uv=bg.data.uv_layers.active.data[oldli].uv
 ob=bpy.data.objects.new('Lord_R26_Rigid_Bracer_'+side,mesh);s.collection.objects.link(ob);bindworld=Matrix.Identity(4);ob.matrix_world=bindworld
 # Move rest mesh rigidly to its posed forearm, then bone-parent with its
 # correct local offset; metal cannot shear across a wrist or elbow.
 posed=rig.matrix_world@rig.pose.bones['lowerarm_'+side].matrix;ob.matrix_world=posed@newRest.inverted();keep=ob.matrix_world.copy();ob.parent=rig;ob.parent_type='BONE';ob.parent_bone='lowerarm_'+side;ob.matrix_world=keep
candidate=out/'Lord_R26_Original_Arms_Carry.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);(out/'fit.json').write_text(json.dumps(dict(source=bpy.data.filepath,reset_sha256=reset['candidate_sha256'],candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),controls={n:list(rig.pose.bones[n].rotation_euler) for d in setup.values() for n in d['controls'].values()},palms=cup,errors=errors,shaft_world=z.tolist(),hands_world={k:v.tolist() for k,v in actual.items()},status='PROPOSED static original-arm hold; saved rig/skin/equipment audit and visual verdict pending'),indent=2))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',(0,-4,.1)),('quarter',(3,-4,.1)),('left_side',(4,0,.1))]:
 cam=gk.ensure_camera('R26 original arms '+name);target=Vector((0,-.05,1.12));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.23;gk.render_png(cam,out/(name+'.png'),(660,660));print('## R26 original arm view',name,flush=True)
for side in ['l','r']:
 cam=gk.ensure_camera('R26 original wrist '+side);target=Vector(actual[side][:3,3]);cam.location=target+Vector((3,-4,.7) if side=='l' else (-3,-4,.7));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.46;gk.render_png(cam,out/('wrist_'+side+'.png'),(660,660));print('## R26 original wrist view',side,flush=True)
