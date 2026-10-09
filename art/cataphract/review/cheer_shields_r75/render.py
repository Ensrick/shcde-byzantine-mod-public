"""Native larger-shield cheer in both weapon loadouts, plus contact angles."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));p=R/receipt['scene']
assert hashlib.sha256(p.read_bytes()).hexdigest()==receipt['scene_sha256']
check=json.loads((H/'saved_checks.json').read_text(encoding='utf-8'))
assert check['scene_sha256']==receipt['scene_sha256'] and check['status']=='NUMERICAL PASS ONLY'
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
rows=[];prune_checks=[]
def open_preview(key,weapon):
 bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
 own={n for v in receipt['variants'] for n in v['all_objects']}
 originals=[o for o in scene.objects if o.type=='MESH' and o.name not in own]
 def fingerprint(o):
  v,t=gk.world_mesh(o);return hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
 before={o.name:fingerprint(o) for o in originals}
 for item in receipt['variants']:
  for n in item['all_objects']:
   if item['key']!=key:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
   else:
    ob=bpy.data.objects[n];ob.hide_render=False;ob.hide_set(False)
 bpy.context.view_layer.update()
 assert before=={o.name:fingerprint(o) for o in originals},'Preview pruning changed original meshes'
 for tag in ['Mace','Lance']:
  ob=bpy.data.objects['Cataphract_'+tag];ob.hide_render=tag.lower()!=weapon;ob.hide_set(tag.lower()!=weapon)
 rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
 prune_checks.append({'shield':key,'weapon':weapon,'all_original_evaluated_meshes_preserved_at_frame0':True,'pruned_only_unused_R75_in_memory':True})
 return gk.ensure_camera('R75 Native Shield Review')
def render(cam,folder,f,direction,target=(0,-.08,2.0),ortho=4.3,res=(480,640)):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();gk.aim_camera(cam,target,direction,ortho)
 dest=W/'renders'/folder/f'p{f:03d}.png';gk.render_png(cam,dest,res)
 rows.append({'view':folder,'frame':f,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
for weapon in ['mace','lance']:
 cam=open_preview('almond_kite/chevrons_white',weapon)
 for f in range(0,181,2):
  render(cam,weapon,f,(-.6,.8,-.2))
  if f%30==0:print('## R75 kite cheer',weapon,f,flush=True)
 for view,direction in [('right',(1,0,-.15)),('rear',(-.6,-.8,-.2))]:
  for f in [0,16,32,60,100,150,180]:render(cam,weapon+'_'+view,f,direction)
for i,item in enumerate(receipt['variants']):
 cam=open_preview(item['key'],'lance')
 render(cam,f'catalog_{i:02d}',60,(-.7,1,-.25),target=(0,-.12,1.65),ortho=3.5,res=(480,480))
 print('## R75 raised shield appearance',item['key'],flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':receipt['scene_sha256'],'native_cycles_samples':6,'lighting_preset':cfg['lighting']['preset'],'source_frames':[0,180],'fps':40,'complete_views':{'kite_mace':91,'kite_lance':91},'additional_contact_frames':28,'raised_appearance_frames':16,'preview_preservation':prune_checks,'rows':rows},indent=2)+'\n',encoding='utf-8')
print('## R75 complete native shield reviews ready',len(rows),flush=True)
