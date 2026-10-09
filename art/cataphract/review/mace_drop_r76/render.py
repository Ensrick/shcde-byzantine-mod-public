"""Complete original fall, mace drop and shared shields in fixed native cameras."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np,math
from mathutils import Vector
sys.path.insert(0,str(R/'art/hoplite/sprites'))
import gear_kit as gk,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));check=json.loads((H/'saved_checks.json').read_text(encoding='utf-8'))
assert check['status']=='NUMERICAL PASS ONLY';assert sha(DEST)==rec['scene_sha256']==check['scene_sha256']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
framing={};proof=[];outputs=[]
def open_preview(key,arrow):
 bpy.ops.wm.open_mainfile(filepath=str(DEST));frame(1)
 own={n for v in rec['variants'] for n in v['all_objects']}
 originals=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in own]
 def fingerprint(o):
  v,t=gk.world_mesh(o);return hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
 before={o.name:fingerprint(o) for o in originals}
 for variant in rec['variants']:
  if variant['key']!=key:
   for name in variant['all_objects']:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
  else:
   for name in variant['all_objects']:
    o=bpy.data.objects[name];o.hide_render=False;o.hide_set(False)
 if key.startswith('almond'):bpy.data.objects.remove(bpy.data.objects[rec['round_ground_contact']],do_unlink=True)
 bpy.context.view_layer.update();assert before=={o.name:fingerprint(o) for o in originals}
 arrow_ob=bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank'];arrow_ob.hide_render=not arrow;arrow_ob.hide_set(not arrow)
 proof.append({'key':key,'original_evaluated_meshes_exact_at_frame1_after_unused_shield_pruning':True,'arrow_visible':arrow})
 rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);s=bpy.context.scene;s.render.threads=2
 visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
 directions={'game':(-.65,1,-math.tan(math.radians(30))),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}
 matrices={n:np.array(Vector(d).normalized().to_track_quat('-Z','Y').to_matrix()) for n,d in directions.items()};bounds={n:[np.full(3,np.inf),np.full(3,-np.inf)] for n in directions}
 for f in range(1,194,2):
  frame(f);v=np.concatenate([gk.world_mesh(o)[0] for o in visible])
  for n,m in matrices.items():
   q=v@m;bounds[n][0]=np.minimum(bounds[n][0],q.min(0));bounds[n][1]=np.maximum(bounds[n][1],q.max(0))
 cameras={n:{'target':(matrices[n]@((a+b)/2)).tolist(),'direction':directions[n],'ortho':float(max(b[0]-a[0],b[1]-a[1])*1.15)} for n,(a,b) in bounds.items()}
 me=bpy.data.meshes.new('R76 Review Ground');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('R76 Review Ground',me);s.collection.objects.link(floor)
 mat=bpy.data.materials.new('R76 Review Ground');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.085,.09,.095,1);p.inputs['Roughness'].default_value=.9;floor.data.materials.append(mat)
 return gk.ensure_camera('R76 Fixed Review Camera'),cameras
for key,arrow,prefix,full_views in [('sentinel_round/flower_border',False,'round_ordinary',['game']),('almond_kite/chevrons_white',True,'kite_arrow',['game','right'])]:
 cam,cameras=open_preview(key,arrow);framing[prefix]=cameras
 for view in full_views+['opposite']:
  phases=list(range(1,194,2)) if view in full_views else [1,13,17,33,49,73,193]
  for f in phases:
   frame(f);v=cameras[view];gk.aim_camera(cam,v['target'],v['direction'],v['ortho']);dest=W/'renders'/(prefix+'_'+view)/f'p{f:03d}.png';gk.render_png(cam,dest,(480,480));outputs.append({'path':str(dest.relative_to(R)).replace('\\','/'),'sha256':sha(dest)})
   if f%32==1:print('## R76 native full/contact render',prefix,view,f,flush=True)
  print('## R76 view completed',prefix,view,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'renderer_sha256':sha(Path(rs.__file__)),'sprite_config_sha256':sha(R/'art/hoplite/sprites/sprite_config.json'),'framing':framing,'frames':outputs,'preview_pruning':proof,'samples':6,'threads':2,'status':'Native review only; no source overwrite/export/install'},indent=2)+'\n',encoding='utf-8')
print('## R76 native previews finished',len(outputs),flush=True)
