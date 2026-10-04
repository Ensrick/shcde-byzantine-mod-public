"""Matched before/after waist views using production material and lighting."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((HERE/'sash_manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Sash_Review');old=bpy.data.objects['Mameluke_Broad_Folded_Cloth_Wrap_R2'];new=bpy.data.objects[m['active_wrap']]
receipt=[]
states=('before','after')
if '--after-only' in sys.argv:
 previous=json.loads((HERE/'review/sash_media_receipt.json').read_text())
 assert previous.get('source_sha256',m['source_sha256'])==m['source_sha256']
 for row in previous['views']:
  if row['state']=='before':
   assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
   receipt.append(row)
 assert len(receipt)==4
 states=('after',)
for state in states:
    old.hide_render=state!='before';new.hide_render=state!='after'
    for view,d in [('front',(0,1,-.12)),('side',(-1,0,-.12)),('rear',(0,-1,-.12)),('quarter',(-.6,1,-.15))]:
        gk.aim_camera(cam,Vector((0,-.34,1.62)),Vector(d).normalized(),.78)
        path=HERE/'review'/f'sash_{state}_{view}.png'
        gk.render_png(cam,path,(700,700))
        receipt.append({'state':state,'view':view,'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        print('## rendered',state,view,flush=True)
(HERE/'review/sash_media_receipt.json').write_text(json.dumps({'source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'views':receipt},indent=2))
