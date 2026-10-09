"""Complete saddle cheer, guided by the inspected CC0 KayKit Cheer.

The legacy mounted celebrate supplies timing context only. The current R43
equipment and existing native guard remain unchanged; no donor finger writes.
"""
from pathlib import Path
import sys,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
W=H/'_work';W.mkdir(parents=True,exist_ok=True)
driver=R/'art/cataphract/review/mace_swing_r55/melee.py'
case=json.loads((H/'case.json').read_text(encoding='utf-8'))
for relative,digest in case['helpers'].items():
 assert hashlib.sha256((R/relative).read_bytes()).hexdigest()==digest,('Changed helper',relative)
code=driver.read_text(encoding='utf-8').split("if MODE == 'axes':")[0]
code=code.replace('H = Path(__file__).resolve().parent; R = H.parents[3]','H=NEW_H;R=NEW_R')
code=code.replace("W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_swing_r55'); W.mkdir(parents=True, exist_ok=True)",'W=NEW_W')
ns={'__file__':str(driver),'NEW_H':H,'NEW_R':R,'NEW_W':W};exec(compile(code,str(driver),'exec'),ns)
globals().update({k:v for k,v in ns.items() if k not in ['__file__','H','R','W','code','ns']})
FRAMES=180;FPS=40
# Reused Python functions retain their defining namespace. Updating this
# module alone does not change the borrowed interpolation's action clock.
ns.update(FRAMES=FRAMES,FPS=FPS)
assert catmull.__globals__['FRAMES']==FRAMES
def horse_frame(f):return 30*(.5-.5*math.cos(4*math.pi*float(f)/FRAMES))
ns['horse_frame']=horse_frame
original_apply=apply_body
DONOR=json.loads((H/'donor_targets.json').read_text(encoding='utf-8'))
FINGERS=[n for n in base if any(s in n.lower() for s in ['thumb','index','middle','ring','pinky'])]
MATERIALS={m.name:c.material_hash(m) for m in bpy.data.materials}
MODIFIERS={o.name:[(m.name,m.show_viewport,m.show_render) for m in o.modifiers] for o in scene.objects if o.type=='MESH'}
rest=rest_controls().copy()
original_apply(0,(0,0,0),(0,0));set_arm(rest)
s=rig.matrix_world@rig.pose.bones['upperarm_r'].head
e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head
w=socket.matrix_world.translation.copy()
rest_upper=(e-s).normalized();rest_fore=(w-e).normalized();rest_dir=hand_state()[1]
UPPER=(e-s).length;FORE=(w-e).length

def shape(f):
 t=max(0,min(1,float(f)/FRAMES))
 a=min(1,t/.16);b=min(1,(1-t)/.19)
 return a*a*(3-2*a)*b*b*(3-2*b)
def body(f):
 z=shape(f);return original_apply(f,(-5*z,0,-3*z),(-5*z,8*z))
def set_props():
 head=(rig.matrix_world@rig.pose.bones['Head'].matrix)@world0['Head'].inverted()
 chest=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@world0['spine_03'].inverted()
 arm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@world0['lowerarm_l'].inverted()
 bpy.data.objects['Cataphract_Plume'].matrix_world=head@orig['Cataphract_Plume']
 bpy.data.objects['Cataphract_Cloak_Brooch'].matrix_world=chest@orig['Cataphract_Cloak_Brooch']
 shield.matrix_world=arm@orig[shield.name];cloth.matrix_world=chest@orig[cloth.name]
 bpy.context.view_layer.update()

def fit(row,start):
 f=row['frame'];seat=body(f);blend=shape(f)
 upper=rest_upper.lerp(Vector(row['upper']),blend).normalized()
 fore=rest_fore.lerp(Vector(row['fore']),blend).normalized()
 shoulder=rig.matrix_world@rig.pose.bones['upperarm_r'].head
 target=shoulder+seat.to_3x3()@(upper*UPPER+fore*FORE)
 etarget=shoulder+seat.to_3x3()@(upper*UPPER)
 up=Vector((0,0,1));raised=(fore*math.cos(math.radians(45))+(up-fore*up.dot(fore)).normalized()*math.sin(math.radians(45))).normalized()
 direction=(seat.to_3x3()@rest_dir.lerp(raised,blend).normalized()).normalized()
 def cost(v):
  set_arm(clamp(v));p,d=hand_state();el=rig.matrix_world@rig.pose.bones['lowerarm_r'].head
  return ((p-target).length/.025)**2+((el-etarget).length/.05)**2+(math.degrees(d.angle(direction))/5)**2+1e-4*float(((v-start)**2).sum())
 results=[]
 for candidate in [start,start+np.array([20,0,20,-15,0,0,0])]:
  simplex=[clamp(candidate)]+[clamp(candidate+np.eye(7)[i]*8) for i in range(7)];values=[cost(v) for v in simplex]
  for iteration in range(550):
   order=np.argsort(values);simplex=[simplex[i] for i in order];values=[values[i] for i in order]
   if values[-1]-values[0]<.0005:break
   center=np.mean(simplex[:-1],axis=0);xr=clamp(center+center-simplex[-1]);fr=cost(xr)
   if fr<values[0]:
    xe=clamp(center+2*(xr-center));fe=cost(xe);simplex[-1],values[-1]=(xe,fe) if fe<fr else (xr,fr)
   elif fr<values[-2]:simplex[-1],values[-1]=xr,fr
   else:
    xc=clamp(center+.5*((xr if fr<values[-1] else simplex[-1])-center));fc=cost(xc)
    if fc<min(fr,values[-1]):simplex[-1],values[-1]=xc,fc
    else:
     simplex=[simplex[0]]+[clamp(simplex[0]+.5*(v-simplex[0])) for v in simplex[1:]];values=[cost(v) for v in simplex]
  i=int(np.argmin(values));results.append((values[i],simplex[i]))
 value,v=min(results,key=lambda x:x[0]);set_arm(v)
 p,d=hand_state();return v,{'hand_target_error_m':(p-target).length,'weapon_direction_error_deg':math.degrees(d.angle(direction)),'cost':value}

if MODE=='solve':
 fast(True);solved=[];start=rest.copy()
 for row in DONOR['keys']:
  if row['frame'] in [0,FRAMES]:v=rest.copy();err={'protected_endpoint':True}
  else:v,err=fit(row,start)
  start=v;solved.append({**row,'controls':v.tolist(),'fit':err});print('## cheer key',row['frame'],err,flush=True)
 # Reuse the complete raise for the final lowering rather than selecting a
 # different redundant wrist branch while returning to the identical rest.
 initial=np.array(next(k['controls'] for k in solved if k['frame']==26))
 for row in solved:
  if row['frame']==154:row['controls']=initial.tolist();row['fit']={'recovery':'Same checked control pose as raise26'}
  if row['frame']==167:row['controls']=((initial+rest)/2).tolist();row['fit']={'recovery':'Halfway back along checked raise'}
 fast(False);(H/'keys.json').write_text(json.dumps({'keys':solved,'rest_controls':rest.tolist()},indent=2)+'\n',encoding='utf-8');sys.exit(0)
keys=json.loads((H/'keys.json').read_text(encoding='utf-8'))['keys']
CTRL=[(row['frame'],row['controls']) for row in keys[:-1]]
assert np.max(np.abs(catmull(CTRL,FRAMES)-catmull(CTRL,0)))<1e-8
assert max(np.max(np.abs(catmull(CTRL,k['frame'])-k['controls'])) for k in keys)<1e-8
CLOTH=np.load(W/'cloth_loop.npz') if (W/'cloth_loop.npz').exists() else None
if CLOTH is not None:
 for ob,key in [(cloth,'cape'),(bpy.data.objects['Cataphract_Plume'],'plume')]:
  ob.parent=None;ob.matrix_world=Matrix.Identity(4)
  if ob.data.shape_keys:ob.shape_key_clear()
def pose(f):
 body(f);set_arm(clamp(catmull(CTRL,f)));set_props()
 if CLOTH is not None:
  # Exact world-space cloth caches already follow chest/head from capture.
  for ob,key in [(cloth,'cape'),(bpy.data.objects['Cataphract_Plume'],'plume')]:
   ob.matrix_world=Matrix.Identity(4)
   phase=float(f)%FRAMES;i=int(phase);a=phase-i
   q=CLOTH[key][i]*(1-a)+CLOTH[key][i+1]*a
   ob.data.vertices.foreach_set('co',q.ravel());ob.data.update()
 bpy.context.view_layer.update()
def tri(ob):return gk.world_mesh(ob)
def tree(ob):
 v,t=tri(ob);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
body_objects=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and (o.name.startswith('Cataphract_Varangian') or 'Helmet' in o.name or 'Quarter_Armor' in o.name or o.name in ['Kenchoo_Body_CC0_Gaits_PROOF'])]
pose(0)
GRIPPING_GLOVE=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
SOURCE_GRIP_PAIRS=set(tree(mace).overlap(tree(GRIPPING_GLOVE)))
assert len(SOURCE_GRIP_PAIRS)>0,'Empty source grasp calibration'
def check(f):
 safe_pose.controls.validate(rig,setup)
 report=guard.inspect(rig);failures=[x for x in report['failures'] if x!='rest elbow too high']
 for n in FINGERS:assert np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(base[n])))<2e-6,n
 ht=tree(mace);pairs={o.name:len(ht.overlap(tree(o))) for o in body_objects if o!=GRIPPING_GLOVE}
 glove_pairs=set(ht.overlap(tree(GRIPPING_GLOVE)))
 if glove_pairs!=SOURCE_GRIP_PAIRS:failures.append('Changed protected glove/shaft contact triangle IDs')
 return {'frame':f,'native_guard_faults':failures,'source_grip_triangle_pairs':len(glove_pairs),'weapon_body_pairs':{k:v for k,v in pairs.items() if v}}
if MODE=='check':
 pose(0);endpoint_basis={n:np.array(b.matrix_basis) for n,b in rig.pose.bones.items()}
 endpoint_props={n:np.array(bpy.data.objects[n].matrix_world) for n in [mace.name,shield.name,cloth.name,'Cataphract_Plume','Cataphract_Cloak_Brooch']}
 rows=[]
 for f in range(FRAMES+1):
  pose(f);rows.append(check(f))
  if f%30==0:print('## equipped cheer check phase',f,flush=True)
 bad=[r for r in rows if r['native_guard_faults'] or r['weapon_body_pairs']]
 closure=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-v).max()) for n,v in endpoint_basis.items())
 propclosure=max(float(np.abs(np.array(bpy.data.objects[n].matrix_world)-v).max()) for n,v in endpoint_props.items())
 (H/'preflight.json').write_text(json.dumps({'rows':rows,'failures':bad,'endpoint_local_bone_error':closure,'endpoint_prop_world_error':propclosure},indent=2)+'\n',encoding='utf-8');print('## full cheer preflight failures',bad[:5],len(bad),'endpoint',closure,propclosure,flush=True)
 assert not bad and closure<2e-6 and propclosure<2e-6
 sys.exit(0)
if MODE=='capture':
 assert CLOTH is None,'Capture rigid driving targets, not previously simulated vertices'
 names={'Horse':['Kenchoo_Body_CC0_Gaits_PROOF'],'Rider':['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2'],'Helmet':[o.name for o in body_objects if 'Helmet' in o.name],'Saddle':['Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel','Cataphract_R6_Curved_Cantle'],'Lamellar_Front':['Cataphract_R6_Front_Quarter_Armor'],'Lamellar_Hind':['Cataphract_R7_Hind_Quarter_Armor']}
 for o in [cloth,bpy.data.objects['Cataphract_Plume']]+[bpy.data.objects[n] for n in names['Lamellar_Front']+names['Lamellar_Hind']]:
  for m in o.modifiers:
   if m.type in ('SUBSURF','SOLIDIFY','CLOTH'):m.show_viewport=m.show_render=False
 data={'cape':[],'plume':[]};data.update({'collider_'+k:[] for k in names});faces={}
 def surface(ob):
  e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);fa=[list(p.vertices) for p in me.polygons];e.to_mesh_clear();return q,fa
 for f in range(FRAMES):
  pose(f)
  for key,ob in [('cape',cloth),('plume',bpy.data.objects['Cataphract_Plume'])]:
   q,fa=surface(ob);data[key].append(q);faces.setdefault(key,fa)
  for label,objects in names.items():
   vv=[];tt=[];offset=0
   for name in objects:
    q,fa=surface(bpy.data.objects[name]);vv.append(q);tt.extend([[j+offset for j in face] for face in fa]);offset+=len(q)
   data['collider_'+label].append(np.concatenate(vv));faces.setdefault('collider_'+label,tt)
 np.savez_compressed(W/'capture.npz',**{k:np.array(v) for k,v in data.items()});(W/'capture_meta.json').write_text(json.dumps({'period':FRAMES,'fps':FPS,'faces':faces,'sources':names,'keys_sha256':c.sha(H/'keys.json'),'scene_sha256':ref['scene_sha256']})+'\n',encoding='utf-8');print('## cheer driving targets captured',flush=True);sys.exit(0)

cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
cam=gk.ensure_camera('R73 Cheer Review');VIEWS={'right':((0,-.08,1.65),(1,0,-.13),4.3),'front_right':((0,-.08,1.65),(.72,.7,-.25),4.3),'rear_right':((0,-.08,1.65),(.6,-.75,-.22),4.3)}
frames=[int(s) for s in OPT.get('frames','0+26+52+77+103+129+154+180').split('+')]
for f in frames:
 pose(f)
 for view in OPT.get('views','right+front_right').split('+'):
  target,direction,scale=VIEWS[view];gk.aim_camera(cam,target,direction,scale);gk.render_png(cam,W/'probe'/view/f'p{f:03d}.png',(480,480))
print('## native motion probe ready',flush=True)
