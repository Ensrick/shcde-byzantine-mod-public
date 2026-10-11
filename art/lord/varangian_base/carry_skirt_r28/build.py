"""R28 coupled original-arm carry, no synthetic torso ellipse."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
source=Path(bpy.data.filepath)
assert __import__('hashlib').sha256(source.read_bytes()).hexdigest()=='953f1d25c9faa6f2d8ac28a27b715d6ecf61f523de43147990416539aff729ee'
prefix=(repo/'art/lord/varangian_base/arm_reset_r26/fit.py').read_text().split('count=len(lo)')[0].replace("assert cp.sha_file(bpy.data.filepath)==reset['candidate_sha256'];",'')
exec(compile(prefix,str(repo/'art/lord/varangian_base/arm_reset_r26/fit.py'),'exec'),globals())
sys.path.insert(0,str(repo/'art/lord/varangian_base/arm_reset_r26'));from guard import source_guard
source_guard(rig,arm,reset)
oldhand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;oldmace=mace.matrix_world.copy()
# The inherited mount puts the original source shoulders at the rear of the
# torso. Seat the entire untouched arm assembly forward, never alter a wrist,
# stretch an arm or edit its source rest skeleton/skin to reach the shaft.
mount=rig.matrix_world.copy();mount.translation.y-=.10;mount.translation.z-=.03;rig.matrix_world=mount;bpy.context.view_layer.update();world=np.array(rig.matrix_world)
from mathutils.bvhtree import BVHTree
import bmesh
bodytrees=[]
for n in ['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion']:
 points,_=gk.world_mesh(bpy.data.objects[n]);bm=bmesh.new()
 for p in points:bm.verts.new(p)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.normal_update();centre=Vector(np.mean(points,axis=0))
 for face in bm.faces:
  if face.normal.dot(face.calc_center_median()-centre)<0:face.normal_flip()
 bodytrees.append(BVHTree.FromBMesh(bm));bm.free()
skin=[];armrel=np.linalg.inv(world)@np.array(arm.matrix_world)
for side in ['r','l']:
 selected=[]
 for vertex in arm.data.vertices:
  w={arm.vertex_groups[g.group].name:g.weight for g in vertex.groups}
  if w.get('lowerarm_'+side,0)>.6 and not any(n.startswith(('thumb','index','middle','ring','pinky')) and x>.01 for n,x in w.items()):selected.append((vertex,w))
 assert len(selected)>60
 for vertex,w in selected:
  p=armrel@np.r_[vertex.co,1.];skin.append((vertex.index,p[:3],[(n,x) for n,x in w.items() if n in ['upperarm_'+side,'lowerarm_'+side,'hand_'+side]]))
from mathutils import Matrix
skin_bones=sorted({n for i,p,rows in skin for n,x in rows});skin_weights=np.zeros((len(skin),len(skin_bones)));skin_raw=np.array([p for i,p,rows in skin])
for i,(vertex,p,rows) in enumerate(skin):
 for n,w in rows:skin_weights[i,skin_bones.index(n)]=w
skin_anchors=np.argmax(skin_weights,axis=1);rest_inverse={n:np.linalg.inv(rest[n]) for n in skin_bones}
def skin_points(t):
 qs=[];ds=[]
 for n in skin_bones:
  m=t[n]@rest_inverse[n];q=np.array(Matrix(m[:3,:3]).to_quaternion());a=m[:3,3];qs.append(q);ds.append(.5*np.r_[-a@q[1:],q[0]*a+np.cross(a,q[1:])])
 qs=np.array(qs);ds=np.array(ds);sign=np.where(qs[skin_anchors]@qs.T>=0,1.,-1.);w=skin_weights*sign;q=w@qs;d=w@ds;norm=np.linalg.norm(q,axis=1)[:,None];q/=norm;d/=norm
 v=q[:,1:];qw=q[:,:1];rot=skin_raw+2*np.cross(v,np.cross(v,skin_raw)+qw*skin_raw);translation=2*(qw*d[:,1:]-d[:,:1]*v-np.cross(d[:,1:],v))
 return (rot+translation)@world[:3,:3].T+world[:3,3]
current=np.array(json.loads((Path(__file__).parent/'SEED_FINAL.json').read_text())['parameters'])
for side,d in setup.items():
 for role,n in d['controls'].items():
  xyz=np.zeros(3)
  for a,i in idx[side][role]:xyz[a]=current[i]
  rig.pose.bones[n].rotation_euler=xyz
bpy.context.view_layer.update();native=gk.world_mesh(arm)[0];calibration_error=float(np.max(np.linalg.norm(skin_points(fk(current))-native[[i for i,p,r in skin]],axis=1)))
print('## R28 exact source DQ guide calibration',calibration_error,len(skin),flush=True);assert calibration_error<.0005,calibration_error
count=len(lo);lo=np.array(lo+[-.08,-.30,.99,-3,-.7,.25]);hi=np.array(hi+[.08,-.22,1.17,-.7,.7,.34])
def goals(v):
 z=np.array([v[-3],v[-2],1.]);z/=np.linalg.norm(z);return v[-6:-3]+z*v[-1]/2,v[-6:-3]-z*v[-1]/2,z
axis=np.array([-1.6,0,1.]);axis/=np.linalg.norm(axis)
def residual(v):
 t=fk(v);a=world@t['hand_r']@palms['r'];b=world@t['hand_l']@palms['l'];r,l,z=goals(v)
 er=(world@t['lowerarm_r'])[:3,3];el=(world@t['lowerarm_l'])[:3,3];sr=(world@t['upperarm_r'])[:3,3];sl=(world@t['upperarm_l'])[:3,3]
 clearance=[]
 for p in skin_points(t):
  for tree in bodytrees:
   nearest,normal,index,distance=tree.find_nearest(Vector(p))
   if nearest is None:raise ValueError('Missing actual torso/waist surface')
   signed=float((Vector(p)-nearest).dot(normal));clearance.append(2200*max(0,.005-signed))
 return np.r_[30000*(a[:3,3]-r),30000*(b[:3,3]-l),3000*(a[:3,2]/np.linalg.norm(a[:3,2])-z),3000*(b[:3,2]/np.linalg.norm(b[:3,2])-z),
  350*(v[-6:-3]-np.array([0,-.25,1.075])),35*(z-axis),25*(v[-1]-.29),
  110*(er-(sr+[-.09,-.04,-.21])),110*(el-(sl+[.09,-.04,-.21])),
  1000*max(0,er[2]-sr[2]+.18),1000*max(0,el[2]-sl[2]+.18),.1*v[:count],clearance]
base=current.copy();base=np.minimum(hi,np.maximum(lo,base));best=None
for attempt in range(1):
 start=base.copy()
 if attempt:start[:count]+=np.random.default_rng(928+attempt).normal(0,.5,count)
 v,c=fit(residual,start,lo,hi,280)
 if best is None or c<best[1]:best=v,c
 print('## R28 fit',attempt,c,flush=True)
v,c=best
for side,d in setup.items():
 for role,n in d['controls'].items():
  xyz=np.zeros(3)
  for a,i in idx[side][role]:xyz[a]=v[i]
  rig.pose.bones[n].rotation_euler=xyz
bpy.context.view_layer.update();newhand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;mace.matrix_world=newhand@oldhand.inverted()@oldmace;bpy.context.view_layer.update()
sys.path.insert(0,str(repo/'art/lord/varangian_base/arm_reset_r26'));from guard import source_guard
guard=source_guard(rig,arm,reset)
actual={side:np.array(rig.matrix_world@rig.pose.bones['hand_'+side].matrix)@palms[side] for side in ['r','l']};r,l,z=goals(v)
errors={side:dict(mm=float(np.linalg.norm(actual[side][:3,3]-g)*1000),axis_deg=float(np.degrees(np.arccos(np.clip((actual[side][:3,2]/np.linalg.norm(actual[side][:3,2]))@z,-1,1))))) for side,g in [('r',r),('l',l)]}
assert max(e['mm'] for e in errors.values())<2 and max(e['axis_deg'] for e in errors.values())<2,errors
candidate=out/'Lord_R28_Tucked_Carry.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'candidate.json').write_text(json.dumps(dict(source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),parameters=v.tolist(),mount_translation_y_m=-.10,mount_translation_z_m=-.03,forearm_skin_guide_points=len(skin),dq_calibration_error_m=calibration_error,palms={k:x.tolist() for k,x in palms.items()},hands_world={k:x.tolist() for k,x in actual.items()},errors=errors,guard=guard,scope='Arm fit prototype; original source mesh/skin/rest/fist unchanged, rigid mount reseated. Original DQ guide calibrated against native skin; tight actual-geometry convex guides used, actual native surface audit remains mandatory. Full moving native checks remain required.'),indent=2))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',(0,-4,.1)),('quarter',(3,-4,.1)),('left_side',(4,0,.1))]:
 cam=gk.ensure_camera('R28 '+name);target=Vector((-.05,-.05,1.1));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.48;gk.render_png(cam,out/(name+'.png'),(640,640));print('## R28 view',name,flush=True)
