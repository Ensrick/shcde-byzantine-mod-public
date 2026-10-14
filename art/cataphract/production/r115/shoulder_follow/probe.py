"""Identify actual shoulder pixels and render bounded native diagnostic views."""
from pathlib import Path
import bpy, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/probe';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n, render_sprites as rs
rec=n.read(H.parent/'forward_cuff_D_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(40);bpy.context.view_layer.update()
cam=n.gk.ensure_camera('Shoulder pixel diagnosis');n.gk.aim_camera(cam,(0,-.3,1.85),(0,1,-.12),1.25);bpy.context.view_layer.update()
rows=[]
visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render]
trees=[]
for o in visible:
 q,t=n.gk.world_mesh(o)
 if len(t):trees.append((o,BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True),q,t))
for x,y in [(235,230),(254,263),(220,255),(205,295),(250,220),(283,255)]:
 origin=cam.matrix_world@Vector(((x/600-.5)*1.25,(.5-y/600)*1.25,0));direction=cam.matrix_world.to_3x3()@Vector((0,0,-1));hits=[]
 for o,tree,q,t in trees:
  p,no,idx,d=tree.ray_cast(origin,direction)
  if p is not None:hits.append((float(d),o.name,list(p),int(idx)))
 hits.sort();rows.append({'pixel':[x,y],'nearest':hits[:3]})
(H/'pixel_identification.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('## Shoulder pixels',json.dumps(rows),flush=True)
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json');rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU'
for f in [0,20,40,60,80]:
 s.frame_set(f);bpy.context.view_layer.update()
 for name,direction in [('front',(0,1,-.12)),('quarter',(-.6,1,-.12))]:
  n.gk.aim_camera(cam,(-.18,-.32,2.04),direction,.55);dest=W/f'{name}_{f:03d}.png';assert not dest.exists();n.gk.render_png(cam,dest,(450,450))
 print('## Shoulder closeup phase',f,flush=True)
assert n.sha(path)==rec['scene_sha256']
