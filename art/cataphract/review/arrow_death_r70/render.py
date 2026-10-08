"""Complete action in three fixed production-lit views from saved R70 only."""
from pathlib import Path
import bpy,json,numpy as np,sys,math,shutil,hashlib
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70')
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/review/border_death_r68')]
import gear_kit as gk,render_sprites as rs
from cache_display import coords
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));checks=json.loads((H/'saved_checks.json').read_text(encoding='utf-8'))
assert checks['candidate_sha256']==rec['sha256']==hashlib.sha256(Path(rec['scene']).read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=rec['scene']);s=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()]
views={'game':(-.65,1,-math.tan(math.radians(30))),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}
projection={};bounds={};settings={}
for name,d in views.items():projection[name]=np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix());bounds[name]=[np.ones(3)*np.inf,np.ones(3)*-np.inf]
for f in range(1,194,2):
 s.frame_set(f);bpy.context.view_layer.update();p=np.concatenate([coords(o) for o in visible])
 for name,m in projection.items():
  q=p@m;bounds[name][0]=np.minimum(bounds[name][0],q.min(0));bounds[name][1]=np.maximum(bounds[name][1],q.max(0))
for name,(lo,hi) in bounds.items():settings[name]={'target':(projection[name]@((lo+hi)/2)).tolist(),'direction':views[name],'ortho':float(max(hi[0]-lo[0],hi[1]-lo[1])*1.12)}
(H/'framing.json').write_text(json.dumps(settings,indent=2))
me=bpy.data.meshes.new('R70 Review Ground');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('R70 Review Only Ground',me);s.collection.objects.link(floor)
mat=bpy.data.materials.new('R70 Review Gray Ground');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.085,.09,.095,1);p.inputs['Roughness'].default_value=.9;floor.data.materials.append(mat)
cam=gk.ensure_camera('R70_Fixed_Review_Camera')
for name,v in settings.items():
 for f in ([1,73,193] if "--keys" in sys.argv else [*range(1,154,2),193]):
  s.frame_set(f);bpy.context.view_layer.update();gk.aim_camera(cam,v['target'],v['direction'],v['ortho']);gk.render_png(cam,W/'full'/name/f'p{f:03d}.png',(432,432))
  if f%20==1:print('## rendered whole action',name,f,flush=True)
 for f in ([] if "--keys" in sys.argv else range(155,193,2)):shutil.copyfile(W/'full'/name/'p153.png',W/'full'/name/f'p{f:03d}.png')
 print('## complete fixed view',name,flush=True)
