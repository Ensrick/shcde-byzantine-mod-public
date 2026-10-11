from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
S=json.loads((H/'scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
assert {n:g.geo(bpy.data.objects[n]) for n in S['geometry']}==S['geometry']
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text())
assert g.sha(rb.MODEL_BLEND)==bow['private_bow_source_sha256'] and g.sha(rb.MODEL_DATA)==bow['private_bow_data_sha256']
rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,16);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R90 fitted neckline review');O=Path(S['scene']).parent/'native_review';O.mkdir(exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=rig.matrix_world@rig.pose.bones['Head'].head+Vector((0,0,-.015));rows=[]
def render(name,t,d,scale,res):
 old.gk.aim_camera(cam,t,d,scale);p=O/(name+'.png');assert not p.exists();old.gk.render_png(cam,p,res)
 rows.append(dict(name=name,file=str(p),sha256=g.sha(p),target=list(t),direction=d,ortho=scale,resolution=res));print('## R90 review view',name,flush=True)
for n,d in [('neck_front',(0,1,-.06)),('neck_right',(1,0,-.06)),('neck_left',(-1,0,-.06)),('neck_back',(0,-1,-.06)),('neck_quarter',(-.7,1,-.20)),('neck_rear_quarter',(-.7,-1,-.16))]:render(n,target,d,.96,(640,640))
render('full_mounted',(0,-.3,1.13),(-.7,1,-.28),3.3,(800,800))
assert g.sha(S['scene'])==S['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],rows=rows,method='Saved R90 native Cycles CPU16, original hoplite-b sprite lighting. Same close-up camera/frame as R89; diagnostic 640px versus R89 800px. Original detailed bow loaded for render only under R74 hashes. No saved source or appearance edits.',author_review='pending',installed=False),indent=2))
