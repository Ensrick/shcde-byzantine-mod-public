"""Whole-body path-preserving acceleration. Offline R82 timing correction only."""
import bpy, json, sys, hashlib, bisect
from pathlib import Path
from mathutils import Quaternion, Matrix
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate')); import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((HERE.parent/'javelin_joint_roll_r82/manifest.json').read_text())
assert sha(bpy.data.filepath)==source['sha256']
scene=bpy.context.scene; rig=bpy.data.objects[source['rig']]
old=bpy.data.actions[source['action']]; h.c.ac.play(rig,old); old.use_fake_user=True
curves=list(h.c.ac.channelbag(old).fcurves); socket=Matrix(source['overhand_socket_hand_local'])
animated=[{'object':o.name,'action':o.animation_data.action.name,'type':o.type,'hide_render':o.hide_render} for o in bpy.data.objects if o.animation_data and o.animation_data.action]
active={r['object'] for r in animated if r['object']==rig.name or (r['type']=='MESH' and not r['hide_render'])}
assert active=={rig.name,'Vanguard_Javelin_Throw'},animated
def frame(f):
 scene.frame_set(int(f),subframe=f%1); bpy.context.view_layer.update()
arc=[]; distance=0; prev=None
for i in range(801):
 f=38+i*.025; frame(f); palm=(rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket).translation
 if prev is not None: distance+=(palm-prev).length
 arc.append([f,distance]); prev=palm.copy()
assert distance>.1
lengths=[r[1] for r in arc]
def mapped(t):
 if t<=38 or t>=58:return t
 u=(t-38)/20; d=distance*(.35*u+.65*u*u)
 i=max(1,min(len(arc)-1,bisect.bisect_left(lengths,d)))
 a,b=arc[i-1],arc[i];return a[0]+(b[0]-a[0])*(d-a[1])/(b[1]-a[1])
targets=[1+i*.125 for i in range(769)]
keys={}; groups={}
for c in curves:
 key=(c.data_path,c.array_index); keys[key]=[]
 if c.data_path.endswith('rotation_quaternion'):groups.setdefault(c.data_path,{})[c.array_index]=key
for t in targets:
 f=mapped(t)
 for c in curves:keys[c.data_path,c.array_index].extend([t,float(c.evaluate(f))])
for path,g in groups.items():
 assert set(g)=={0,1,2,3}; prev=None
 for i,t in enumerate(targets):
  q=Quaternion([keys[g[k]][2*i+1] for k in range(4)]);q.normalize()
  if prev is not None:q.make_compatible(prev)
  for k in range(4):keys[g[k]][2*i+1]=q[k]
  prev=q.copy()
new=h.c.ac.write_keys('Vanguard_R83_Accelerating_Throw',rig,keys);new.use_fake_user=True
jav=bpy.data.objects['Vanguard_Javelin_Throw'];oldjav=jav.animation_data.action;oldjav.use_fake_user=True
propkeys={};last=None;rows=[]
for t in targets:
 frame(t)
 if t<58:
  mat=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket
  # Object channels are parent-local, not the socket's world-space matrix.
  jav.matrix_world=mat
  loc=jav.location.copy();q=jav.rotation_quaternion.copy();scale=jav.scale.copy()
 else:
  h.c.ac.play(jav,oldjav);frame(t);loc=jav.location.copy();q=jav.rotation_quaternion.copy();scale=jav.scale.copy()
 if last is not None:q.make_compatible(last)
 last=q.copy()
 for field,value in [('location',loc),('rotation_quaternion',q),('scale',scale)]:
  for i,v in enumerate(value):propkeys.setdefault((field,i),[]).extend([t,float(v)])
 propkeys.setdefault(('hide_render',0),[]).extend([t,float(t>=62)])
 rows.append({'frame':t,'source_frame':mapped(t)})
prop=h.c.ac.write_keys('Vanguard_R83_Synchronized_Javelin',jav,propkeys)
for c in h.c.ac.channelbag(prop).fcurves:
 if c.data_path=='hide_render':
  for p in c.keyframe_points:p.interpolation='CONSTANT'
outroot=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r83');outroot.mkdir(parents=True,exist_ok=True)
out=outroot/'vanguard_accelerating_throw_r83.blend';h.c.ac.play(rig,new);h.c.ac.play(jav,prop);frame(1)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
m={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers','overhand_socket_hand_local','geometry')}
m.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],source_action=source['action'],action=new.name,prop_action=prop.name,raw_render_root=str(outroot),source_verdict='Author accepted R82 joint-roll correction; requested acceleration next.',allowed_change='Whole-body timing only, f38-58; synchronize held javelin. No pose, equipment, fingers, material or geometry edits.',arc_length_table=arc,retiming_samples=rows,retiming={'frames':[38,58],'distance_fraction':'0.35*u + 0.65*u*u','start_speed_m_s':distance*.35/.5,'release_speed_m_s':distance*1.65/.5,'path_length_m':distance,'bake_step_frames':.125,'release_frame_preserved':58,'visibility_hide_frame_preserved':62,'source_animated_objects':animated},status='Saved accelerating candidate; independent checks and full playback review pending',author_review='pending',installed_in_game=False)
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R83 saved; acceleration',m['retiming'],flush=True)
