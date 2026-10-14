"""Actual rigid disk fit: complete contact diagnostic and matched close views."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/preview_A';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
p=n.read(H/'probe.json');fit=n.read(H/'fit_probe.json')['candidates'][0];path=R/p['source'];assert n.sha(path)==p['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects[p['clasp']];torso=bpy.data.objects[p['torso']];oldbasis=ob.matrix_basis.copy()
world=Matrix.Identity(4);world.translation=Vector(fit['center'])
for i in range(3):
 for j in range(3):world[i][j]=fit['basis'][i][j]
ob.matrix_world=world;bpy.context.view_layer.update();newbasis=ob.matrix_basis.copy();out={'source':p['source'],'source_sha256':p['source_sha256'],'clasp':ob.name,'old_basis':n.c.matrix(oldbasis),'new_basis':n.c.matrix(newbasis),'fit':fit,'samples':[]}
disk=[np.array([0.,0.])]
for rr in [.5,.95]:
 for angle in np.linspace(0,2*np.pi,24,endpoint=False):disk.append(.032*rr*np.array([np.cos(angle),np.sin(angle)]))
for fi in range(201):
 f=fi*.5;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();q,t=n.gk.world_mesh(torso);tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);row={'frame':f}
 for label,basis in [('before',oldbasis),('after',newbasis)]:
  ob.matrix_basis=basis;bpy.context.view_layer.update();M=np.array(ob.matrix_world);normal=M[:3,2];normal/=np.linalg.norm(normal);gaps=[]
  for xy in disk:
   back=(M@np.array([xy[0],xy[1],-.006,1]))[:3];hit=tree.ray_cast(Vector(back+normal*.12),Vector(-normal),.24)
   if hit[0] is not None:gaps.append(float(np.dot(back-np.array(hit[0]),normal)))
  row[label]={'valid_rays':len(gaps),'min_gap_m':min(gaps) if gaps else None,'max_gap_m':max(gaps) if gaps else None,'rms_gap_m':float(np.sqrt(np.mean(np.array(gaps)**2))) if gaps else None}
 out['samples'].append(row)
 if fi%40==0:print('## Clasp actual contact',f,row['after'],flush=True)
(H/'preview_contact.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('Clasp seating matched native close review');views={'front':(0,1,-.12),'quarter':(-.65,1,-.12),'side':(-1,.15,-.1)};images=[]
for f in [0,20,40]:
 s.frame_set(f);bpy.context.view_layer.update()
 for label,basis in [('before',oldbasis),('after',newbasis)]:
  ob.matrix_basis=basis;bpy.context.view_layer.update()
  for name,direction in views.items():
   n.gk.aim_camera(cam,(-.15,-.31,2.0),direction,.45);dest=W/f'{label}_{name}_{f:03d}.png';assert not dest.exists();n.gk.render_png(cam,dest,(448,448));images.append({'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest),'frame':f,'view':name,'version':label})
out['images']=images;out['scope']='Rigid clasp-transform audition only; original source unsaved.201 finite actual disk-back ray samples and nine paired views; full action visual review/author verdict pending.';(H/'preview_contact.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');assert n.sha(path)==p['source_sha256']
