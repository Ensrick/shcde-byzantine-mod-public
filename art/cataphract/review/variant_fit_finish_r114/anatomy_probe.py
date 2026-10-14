"""Actual equipped left cuff boundaries and rear shield connected components."""
from pathlib import Path
import bpy,sys,json,numpy as np
from collections import Counter
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(H.parent/'wrist_connection_r111'));from wrist_metrics import surface
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
case=n.read(H/'case.json');bpy.ops.wm.open_mainfile(filepath=str(R/case['actor']['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];w=np.array(rig.matrix_world@rig.pose.bones['hand_l'].head);e=np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].head);d=w-e;d/=np.linalg.norm(d)
u=np.cross(d,np.array([0,0,1.]));u/=np.linalg.norm(u);v=np.cross(d,u);basis=np.array([d,u,v]).T
out={'wrist':w.tolist(),'elbow':e.tolist(),'basis':basis.tolist(),'layers':{},'grip_components':[]}
for name in ['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots']:
 q,t,raw,ws=surface(bpy.data.objects[name]);p=(q-w)@basis;rad=np.linalg.norm(p[:,1:],axis=1)
 ids={i for i,x in enumerate(ws) if x.get('lowerarm_l',0)+x.get('hand_l',0)>.65 and p[i,0]>-.24 and rad[i]<.11}
 faces=np.array([x for x in t if all(int(i) in ids for i in x)],np.int32);assert len(faces)>10
 # Weld UV split points only in a diagnostic mapping; never weld the real mesh.
 mapping={};xyz=[];rawsets=[];lookup={}
 for i in sorted(ids):
  key=tuple(np.round(q[i],5))
  if key not in mapping:mapping[key]=len(xyz);xyz.append(q[i]);rawsets.append(set())
  k=mapping[key];lookup[i]=k;rawsets[k].add(int(raw[i]))
 xyz=np.array(xyz);edges=Counter()
 for face in faces:
  f=[lookup[int(i)] for i in face]
  for a,b in zip(f,np.roll(f,-1)):
   if a!=b:edges[tuple(sorted([a,b]))]+=1
 adj={i:set() for i in range(len(xyz))}
 for (a,b),count in edges.items():
  if count==1:adj[a].add(b);adj[b].add(a)
 remaining={i for i in adj if adj[i]};components=[]
 while remaining:
  seen={remaining.pop()};pending=list(seen)
  while pending:
   for j in adj[pending.pop()]-seen:seen.add(j);remaining.discard(j);pending.append(j)
  local=(xyz[list(seen)]-w)@basis
  components.append({'weld_ids':sorted(seen),'raw_ids':sorted(set().union(*(rawsets[i] for i in seen))),
   'points':len(seen),'station':[float(local[:,0].min()),float(local[:,0].max())],'radius':[float(np.linalg.norm(local[:,1:],axis=1).min()),float(np.linalg.norm(local[:,1:],axis=1).max())]})
 out['layers'][name]={'actual_left_triangles':len(faces),'boundaries':components}
 np.savez_compressed(W/(name+'_left_B.npz'),world=q,tri=faces,raw=raw,weld=xyz,rawsets=np.array([sorted(x) for x in rawsets],dtype=object),weld_faces=np.array([[lookup[int(i)] for i in x] for x in faces],np.int32))
o=bpy.data.objects['R97_R72_10_02'];q,t=n.gk.world_mesh(o);adj={i:set() for i in range(len(q))}
for face in t:
 for a,b in zip(face,np.roll(face,-1)):adj[int(a)].add(int(b));adj[int(b)].add(int(a))
remaining=set(adj)
while remaining:
 seen={remaining.pop()};pending=list(seen)
 while pending:
  for j in adj[pending.pop()]-seen:seen.add(j);remaining.discard(j);pending.append(j)
 a=q[list(seen)];out['grip_components'].append({'ids':sorted(seen),'count':len(seen),'center':a.mean(0).tolist(),'min':a.min(0).tolist(),'max':a.max(0).tolist()})
(H/'anatomy_probe.json').write_text(json.dumps(out,indent=2,default=lambda value:value.item())+'\n',encoding='utf8')
print('## R114 actual cuff boundaries',[(k,[(x['points'],x['station'],x['radius'])for x in v['boundaries']])for k,v in out['layers'].items()],flush=True)
cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,20);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.use_denoising=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[x for x in prefs.devices if x.type=='OPTIX'];assert gpu
for x in prefs.devices:x.use=x==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('R114 left anatomy proof')
center=(w+e)/2
bank={'front':(list(center),(0,1,-.10),.80),'outside':(list(center),(-1,0,-.08),.80),'quarter':(list(center),(-1,1,-.1),.80),'unobstructed':(list(center),(0,1,-.1),.65)};rows=[]
for view,(target,direction,ortho) in bank.items():
 hidden=[]
 if view=='unobstructed':
  for name in ['R97_R72_10_00','R97_R72_10_01','R97_R72_10_02','R110_Coupled_Rest_Cloth']:
   ob=bpy.data.objects[name];hidden.append((ob,ob.hide_render));ob.hide_render=True
 n.gk.aim_camera(cam,target,direction,ortho);dest=W/'before'/f'{view}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,(600,600));rows.append({'view':view,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
 for ob,value in hidden:ob.hide_render=value
(H/'before_render.json').write_text(json.dumps({'bank':bank,'images':rows},indent=2)+'\n',encoding='utf8');print('## R114 original anatomy proof rendered',flush=True)
