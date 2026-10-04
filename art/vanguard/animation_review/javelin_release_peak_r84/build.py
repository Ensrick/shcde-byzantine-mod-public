"""Keep the R82/R83 pose path. Clear release peak, slower continuous recovery."""
import bpy,json,sys,hashlib,struct
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE),str(REPO/'art/vanguard/relaxed_sword_candidate')];import timing,common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((HERE.parent/'javelin_acceleration_r83/manifest.json').read_text());assert sha(bpy.data.filepath)==source['sha256']
rig=bpy.data.objects[source['rig']];old=bpy.data.actions[source['action']];h.c.ac.play(rig,old);old.use_fake_user=True;scene=bpy.context.scene;socket=Matrix(source['overhand_socket_hand_local'])
def frame(t):scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
def arc(a,b,metric):
 rows=[];distance=0.;last=None
 for i in range(round((b-a)/.025)+1):
  t=a+i*.025;frame(t);palm=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket;ch=rig.matrix_world@rig.pose.bones['spine_03'].matrix
  world=palm.translation;relative=(ch.inverted()@palm).translation
  if last is not None:
   dw=(world-last[0]).length;dr=(relative-last[1]).length;distance+=dw if metric=='world' else max(dw,dr)
  rows.append([t,distance]);last=(world.copy(),relative.copy())
 assert distance>.1;return rows
maps={'throw_arc':arc(38,58,'world'),'lowering_arc':arc(58,75,'max_world_chest')}
curves=list(h.c.ac.channelbag(old).fcurves)
# Preserve each original source-curve corner, not just a uniform target grid.
def target_time(s):
 lo,hi=1.,121.
 for i in range(45):
  mid=(lo+hi)/2
  if timing.mapped(mid,maps)<s:lo=mid
  else:hi=mid
 return (lo+hi)/2
original_times=sorted({float(p.co.x) for c in curves for p in c.keyframe_points})
raw_targets=[1+i*.0625 for i in range(1921)]+[target_time(s) for s in original_times if 1<s<97]
# Blender stores F-curve times as float32. Canonicalize before merging so near
# identical inverse knots cannot become duplicate discrete release/hide keys.
targets=sorted({struct.unpack('f',struct.pack('f',t))[0] for t in raw_targets})
keys={};groups={}
for c in curves:
 keys[c.data_path,c.array_index]=[]
 if c.data_path.endswith('rotation_quaternion'):groups.setdefault(c.data_path,{})[c.array_index]=(c.data_path,c.array_index)
for t in targets:
 f=timing.mapped(t,maps)
 for c in curves:keys[c.data_path,c.array_index].extend((t,float(c.evaluate(f))))
for path,g in groups.items():
 assert set(g)=={0,1,2,3};last=None
 for i,t in enumerate(targets):
  q=Quaternion([keys[g[k]][i*2+1] for k in range(4)]);q.normalize()
  if last is not None:q.make_compatible(last)
  for k in range(4):keys[g[k]][i*2+1]=q[k]
  last=q.copy()
new=h.c.ac.write_keys('Vanguard_R84_Peak_At_Release',rig,keys);new.use_fake_user=True
jav=bpy.data.objects['Vanguard_Javelin_Throw'];oldprop=jav.animation_data.action;oldprop.use_fake_user=True;propkeys={};last=None;flight=None;aim=Vector(source['trajectory'])
for t in targets:
 frame(t);palm=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket
 if t<58:jav.matrix_world=palm
 else:
  if flight is None:flight=palm.copy()
  mat=flight.copy();dt=(t-58)/40;mat.translation+=aim*(4*dt)+Vector((0,0,-.5*9.81*dt*dt));jav.matrix_world=mat
 q=jav.rotation_quaternion.copy()
 if last is not None:q.make_compatible(last)
 last=q.copy()
 for field,values in [('location',jav.location),('rotation_quaternion',q),('scale',jav.scale)]:
  for i,v in enumerate(values):propkeys.setdefault((field,i),[]).extend((t,float(v)))
 propkeys.setdefault(('hide_render',0),[]).extend((t,float(t>=62)))
prop=h.c.ac.write_keys('Vanguard_R84_Synchronized_Javelin',jav,propkeys)
for c in h.c.ac.channelbag(prop).fcurves:
 if c.data_path=='hide_render':
  for p in c.keyframe_points:p.interpolation='CONSTANT'
outroot=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r84');outroot.mkdir(parents=True,exist_ok=True);out=outroot/'vanguard_release_peak_r84.blend'
scene.frame_start=1;scene.frame_end=121;scene.render.fps=40;scene.render.fps_base=1;h.c.ac.play(rig,new);h.c.ac.play(jav,prop);frame(1)
import mount
held_socket=mount.attach(rig,jav,socket)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
m={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','fps','trajectory','motion_source','fingers','overhand_socket_hand_local','geometry')}
m.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],source_action=source['action'],action=new.name,prop_action=prop.name,raw_render_root=str(outroot),frames=[1,121],duration_seconds=3.0,release_frame=58,throw_arc=maps['throw_arc'],lowering_arc=maps['lowering_arc'],retiming_samples=[{'frame':t,'source_frame':timing.mapped(t,maps)} for t in targets],allowed_change='Complete coordinated action timing only. Same poses and release pose; peak speed at release, slower lowering/recovery. Original fist, geometry/materials and joint path unchanged.',retiming={'intro_source':[1,18],'intro_target':[1,22],'throw':[38,58],'throw_distance_fraction':'0.1*u+0.9*u**3','lower_source':[58,75],'lower_target':[58,98],'lower_metric':'maximum world/chest-relative hand distance','lower_distance_fraction':'1.3*u-0.3*u*u','return_source':[75,97],'return_target':[98,121],'bake_step_frames':.0625,'original_curve_corners_preserved':True},status='Release-peak timing candidate; saved checks and full motion review pending',author_review='pending',installed_in_game=False)
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R84 saved; throw path',maps['throw_arc'][-1][1],'lowering combined path',maps['lowering_arc'][-1][1],flush=True)
m['held_attachment']={'socket_object':held_socket,'bone':'hand_r','constraint':'R84_Held_Javelin_Palm','release_frame':58,'interpolation':'CONSTANT','preserves_original_palm_socket':True}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
