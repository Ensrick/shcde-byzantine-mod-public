"""Complete actual saved-scene action, constant cameras, production materials."""
from pathlib import Path
import bpy,json,sys,numpy as np,math,shutil
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk,render_sprites as rs
from cache_display import coords
rec=json.loads((H/'scene_receipt.json').read_text());checked=json.loads((H/'reopened_checks.json').read_text());path=W/rec['scene']
assert c.sha(path)==rec['sha256']==checked['scene_sha256'] and not checked['faults'],'Fresh actual equipped check must pass before full review'
bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()]
views={'game':(-.65,1,-math.tan(math.radians(30))),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}
projection={};bound={};sampled={}
for name,d in views.items():
 q=Vector(d).normalized().to_track_quat('-Z','Y');rotation=np.array(q.to_matrix());projection[name]=rotation;bound[name]=[np.ones(3)*np.inf,np.ones(3)*-np.inf]
for f in range(1,194,2):
 scene.frame_set(f);bpy.context.view_layer.update();points=np.concatenate([coords(o) for o in visible])
 for name,m in projection.items():
  p=points@m;bound[name][0]=np.minimum(bound[name][0],p.min(0));bound[name][1]=np.maximum(bound[name][1],p.max(0))
 if f%24==1:print('## actual whole-action framing',f,flush=True)
for name,(lo,hi) in bound.items():
 mid=(lo+hi)/2;sampled[name]={'target':(projection[name]@mid).tolist(),'direction':views[name],'ortho':float(max(hi[0]-lo[0],hi[1]-lo[1])*1.12),'projected_bounds':[lo.tolist(),hi.tolist()]}
(H/'view_framing.json').write_text(json.dumps(sampled,indent=2),encoding='utf-8')
# Review-only ground makes the real landing and shadows visible. It is absent
# from the saved native asset and from any future transparent sprite render.
me=bpy.data.meshes.new('R68 Review Floor');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('R68 Review Only Floor',me);scene.collection.objects.link(floor)
mat=bpy.data.materials.new('R68 Review Gray Ground');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.085,.09,.095,1);p.inputs['Roughness'].default_value=.9;floor.data.materials.append(mat)
cam=gk.ensure_camera('R68_Fixed_Review_Camera')
for name,settings in sampled.items():
 for f in [*range(1,154,2),193]:
  scene.frame_set(f);bpy.context.view_layer.update();gk.aim_camera(cam,settings['target'],settings['direction'],settings['ortho']);gk.render_png(cam,W/'full'/name/f'p{f:03d}.png',(540,540))
 for f in range(155,193,2):shutil.copyfile(W/'full'/name/'p153.png',W/'full'/name/f'p{f:03d}.png')
 print('## full actual rendered',name,flush=True)
rs.setup_render(cfg,12);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for f in [1,37,41,73,153,193]:
 scene.frame_set(f);bpy.context.view_layer.update();center=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).translation
 for name,direction in views.items():
  gk.aim_camera(cam,center,direction,3.0);gk.render_png(cam,W/'details'/name/f'p{f:03d}.png',(720,720))
print('## full motion, corpse hold and close phases rendered; no saved asset mutation',flush=True)
