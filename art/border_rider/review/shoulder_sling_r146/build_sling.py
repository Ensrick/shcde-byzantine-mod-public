"""Separate native shoulder-slung lance previews, original shooting untouched."""
import sys,json,math,os
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work'
sys.path[:0]=[str(O),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136')]
import inspect_fitting as read
import geometry_reader as geo
import propagate as preserve
import calibrate,carry_motion as motion,body_frame,rigid_lance
START=691;COUNT=120
IDS=('standing_aim_0','standing_aim_4','moving_aim_0','moving_aim_4')

def mesh(name,points,faces,material):
 me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.materials.append(material)
 ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
 return ob

def keyed(ob,states,clock):
 ob.matrix_world=Matrix.Identity(4)
 ob.data.vertices.foreach_set('co',np.asarray(states[0],dtype=np.float32).ravel())
 for i,points in enumerate(states[:-1]):
  k=ob.shape_key_add(name='R146_Upper_Carry_Phase_'+str(i));k.data.foreach_set('co',np.asarray(points,dtype=np.float32).ravel());k.interpolation='KEY_LINEAR'
  if i==0:ob.data.shape_keys.use_relative=False
  assert abs(k.frame-clock.key_blocks[i].frame)<.001
 d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='upper_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='upper_clock'
 ob['R146_component']='Shoulder sling, follows current rider shot clock; future layer ownership unresolved'
 ob.data.update()

def ring(center,axis):
 a=Vector(axis);u=a.cross(Vector((0,1,0))).normalized();v=a.cross(u).normalized();points=[];faces=[];N=20
 for i in range(N):
  r=u*math.cos(i/N*math.tau)+v*math.sin(i/N*math.tau)
  for radius,depth in ((.027,-.016),(.027,.016),(.017,.016),(.017,-.016)):
   points.append(tuple(Vector(center)+radius*r+depth*a))
 for i in range(N):
  for j in range(4):faces.append((i*4+j,((i+1)%N)*4+j,((i+1)%N)*4+(j+1)%4,i*4+(j+1)%4))
 return np.array(points),faces

def strip(points,width=.032,thickness=.004):
 points=np.array(points);result=[];faces=[]
 for i,p in enumerate(points):
  tangent=Vector(points[min(i+1,len(points)-1)]-points[max(i-1,0)])
  if tangent.length<1e-8:tangent=Vector((1,0,0))
  tangent.normalize();side=tangent.cross(Vector((0,0,1)))
  if side.length<.1:side=tangent.cross(Vector((0,1,0)))
  side.normalize();normal=tangent.cross(side).normalized()
  for x,y in ((-1,-1),(-1,1),(1,1),(1,-1)):result.append(tuple(Vector(p)+side*x*width/2+normal*y*thickness/2))
 for i in range(len(points)-1):
  for j in range(4):faces.append((i*4+j,(i+1)*4+j,(i+1)*4+(j+1)%4,i*4+(j+1)%4))
 faces.extend(((3,2,1,0),tuple((len(points)-1)*4+j for j in range(4))))
 return np.array(result),faces

def strap_path(anchor,end,rot,translation,cloth,kind=None):
 # Flexible ribbon wraps the visible back garment instead of taking a straight
 # shortcut through the shoulder. Endpoints are actual old sling and shaft.
 back=rot@np.array([0,1 if kind else -1,0.]);points=[]
 for i in range(17):
  t=i/16
  if kind:
   controls=((- .26,-.24,2.15),(-.28,.00,2.14)) if kind=='Upper' else ((-.32,-.14,2.04),(-.30,.02,2.01))
   first=rot@np.array(controls[0])+translation;second=rot@np.array(controls[1])+translation
   point=(1-t)**3*anchor+3*(1-t)**2*t*first+3*(1-t)*t*t*second+t**3*end
  else:
   point=anchor*(1-t)+end*t;bulge=math.sin(math.pi*t)*.10;point+=back*bulge
  if 0<i<15:
   hits=[]
   for tree in cloth:
    hit=tree.ray_cast(Vector(point+back*1.0),Vector(-back),2.0)
    if hit[0] is not None:hits.append(np.array(hit[0]))
   if hits:
    outside=max(hits,key=lambda h:float(h@back))
    distance=float((outside-point)@back)
    if distance>-.014:point+=back*(distance+.014)
  points.append(point)
 return points

def main():
 original=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
 prior=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes())
 trial=os.environ.get('R146_TRIAL','R146')
 assert trial in ('R146','R146B','R146C','R146D','R146E','R146F')
 option_path=O/os.environ.get('R146_OPTION','diagonal_chosen_fitting.json')
 if not option_path.exists():option_path=O/'chosen_fitting.json'
 option=json.loads(option_path.read_bytes());ref=np.load(W/'strap_reference.npy');raw=np.load(W/'canonical_lance.npz');local=raw['points'];triangles=raw['triangles']
 measured=option.get('actual_chest',False)
 if measured:ref=np.load(W/'body_reference.npz')['points']
 roots={'Upper':[-.18,-.40,2.035],'Lower':[-.23,-.39,1.94]}
 library=R/prior['canonical_library'];assert read.sha(library)==prior['canonical_library_sha256']
 records=[]
 for ident in IDS:
  row=next(r for r in original['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256']
  dest=W/('Border_Rider_'+ident+'_Shoulder_Sling_'+trial+'.blend');assert not dest.exists()
  bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(START)
  for action in bpy.data.actions:action.use_fake_user=True
  originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions()
  old=read.obj('BR_Spear');oldstrap=read.obj('BR_Spear_Strap');clasp=bpy.data.objects['BR_R89_Chest_Clasp'];clock=clasp.data.shape_keys if measured else oldstrap.data.shape_keys;assert len(clock.key_blocks)==120
  cloth_objects=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)]
  assert cloth_objects
  straps=[];poses=[]
  for f in range(START,START+COUNT+1):
   read.frame(f);a,t=geo.world(clasp if measured else oldstrap);rot,off,err=body_frame.fit(ref,a) if measured else calibrate.torso_frame(ref,a)
   poses.append({'frame':f,'rotation':rot.tolist(),'translation':off.tolist(),'fit_error':err});straps.append(a)
  supports,axes,bottoms=motion.motion(poses,option)
  states={'R146_Shoulder_Lance':[],'R146_Upper_Sling_Loop':[],'R146_Lower_Sling_Loop':[],'R146_Shoulder_Sling_Upper':[],'R146_Shoulder_Sling_Lower':[]};faces={};lengths=[]
  for i,f in enumerate(range(START,START+COUNT+1)):
   read.frame(f);rot=np.array(poses[i]['rotation']);off=np.array(poses[i]['translation']);support=supports[i];axis=axes[i]
   states['R146_Shoulder_Lance'].append(motion.lance_points(local,axis,bottoms[i]));faces['R146_Shoulder_Lance']=triangles
   trees=[BVHTree.FromPolygons(*geo.world(o),all_triangles=True) for o in cloth_objects]
   for kind,shift,indices in (('Upper',0.,slice(8,12)),('Lower',-.18,slice(12,16))):
    center=support+axis*shift;a,fac=ring(center,axis);name='R146_'+kind+'_Sling_Loop';states[name].append(a);faces[name]=fac
    anchor=rot@np.array(roots[kind])+off if measured else straps[i][indices].mean(0)
    side=rot@np.array([.019,0,0]);side-=axis*float(side@axis);side=side/np.linalg.norm(side)*.025
    end=center+side;path=strap_path(anchor,end,rot,off,trees,kind if measured else None);a,fac=strip(path)
    name='R146_Shoulder_Sling_'+kind;states[name].append(a);faces[name]=fac
    lengths.append({'frame':f,'part':kind,'length':float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum())})
  with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
  lance=b.objects[0];sc.collection.objects.link(lance);lance.name='R146_Shoulder_Lance';lance.hide_render=False;lance.visible_camera=True
  mat=oldstrap.data.materials[0];newparts={'R146_Shoulder_Lance':lance}
  guide=None
  if trial=='R146F':
   guide=mesh('R146_Rigid_Lance_Clock',(bottoms[0],bottoms[0]+axes[0]),[],mat)
   keyed(guide,[np.array((bottoms[i],bottoms[i]+axes[i])) for i in range(COUNT+1)],clock)
   guide.hide_render=True;guide.visible_camera=False;rigid_lance.attach(lance,guide,local)
  for name in states:
   if name not in newparts:newparts[name]=mesh(name,states[name][0],faces[name],mat)
   if name!='R146_Shoulder_Lance' or guide is None:keyed(newparts[name],states[name],clock)
  old.visible_camera=False
  if measured:oldstrap.visible_camera=False
  assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in originals.items()),'Original mesh/material/UV/key modified'
  now=preserve.actions();assert all(now.get(n)==h for n,h in actions.items()),'Original animation modified'
  sc.frame_start=START;sc.frame_end=START+COUNT;sc.render.fps=30;sc.render.fps_base=1;read.frame(START)
  bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
  record={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'option':option,'original_mesh_count':len(originals),'original_mesh_fingerprints':originals,'original_action_count':len(actions),'original_action_fingerprints':actions,'upper_frame_max_fit_residual_m':max(p['fit_error'] for p in poses),'body_anchor_roots':roots if measured else None,'torso_clock':'BR_R89_Chest_Clasp' if measured else oldstrap.name,'visibility_replaced':[old.name,oldstrap.name] if measured else [old.name],'lance_length_m':2.76,'new_parts':list(newparts),'sling_lengths':lengths,'motion':'Periodic damped angular response to original torso orientation, not physical simulation','frame_range':[691,811],'fps':30,'installed':False,'author_review':'pending'}
  records.append(record);(O/(ident+'_receipt.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
  if guide:
   record['rigid_guide']=guide.name;record['rigid_method']='Geometry nodes normalize upper-clock guide; no shaft shape interpolation'
   (O/(ident+'_receipt.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
  assert read.sha(src)==row['candidate_sha256']
  print('## R146 BUILT',ident,'rigid lance; original',len(originals),'meshes and',len(actions),'actions unchanged',flush=True)
 (O/'fitting_manifest.json').write_text(json.dumps({'schema':'r146-native-shoulder-sling/1','trial':trial,'sources':records,'chosen_option_file':option_path.name,'author_review':'pending','installed':False,'sprites_exported':False},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
