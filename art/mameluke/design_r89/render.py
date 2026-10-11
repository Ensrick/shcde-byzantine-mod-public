"""Native palette proofs plus unchanged neck/shoulder diagnostic views."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,palettes as p,idle as old
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
S=json.loads((H/'scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
assert {n:g.geo(bpy.data.objects[n]) for n in S['geometry']}==S['geometry']
assert {n:old.c.rig_hash(bpy.data.objects[n]) for n in S['rigs']}==S['rigs']
bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text())
assert g.sha(rb.MODEL_BLEND)==bow['private_bow_source_sha256'] and g.sha(rb.MODEL_DATA)==bow['private_bow_data_sha256']
rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text())
old.rs.setup_render(cfg,24);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R89 material and neckline review');O=Path(S['scene']).parent/'native_review';O.mkdir(exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert 'head' not in rig.pose.bones and 'Head' in rig.pose.bones
anchor=rig.matrix_world@rig.pose.bones['Head'].head
neck_target=anchor+Vector((0,0,-.015));rows=[]
def render(name,target,direction,ortho,res,key):
 old.gk.aim_camera(cam,target,direction,ortho);dest=O/(name+'.png');assert not dest.exists()
 old.gk.render_png(cam,dest,res)
 rows.append(dict(name=name,file=str(dest),sha256=g.sha(dest),appearance=key,target=list(target),direction=direction,ortho=ortho,resolution=res))
 print('## R89 native review',name,flush=True)
p.apply(S['registry'],p.DEFAULT)
views=[('neck_front',(0,1,-.06)),('neck_right',(1,0,-.06)),('neck_left',(-1,0,-.06)),
 ('neck_back',(0,-1,-.06)),('neck_quarter',(-.7,1,-.20)),('neck_rear_quarter',(-.7,-1,-.16))]
for name,direction in views:render(name,neck_target,direction,.96,(800,800),p.DEFAULT)
# Exact same camera/frame/lighting with source R88 bindings, for material-only proof.
for z in S['registry'][p.DEFAULT]['bindings']:
 sl=bpy.data.objects[z['object']].material_slots[z['slot']];sl.material=bpy.data.materials[z['source']]
render('neck_quarter_original_r88',neck_target,views[4][1],.96,(800,800),'R88 original steel')
for key in S['registry']:
 p.apply(S['registry'],key)
 render(key+'_mounted',(0,-.3,1.13),(-.7,1,-.28),3.3,(800,800),key)
assert g.sha(S['scene'])==S['scene_sha256'] and g.sha(S['source_scene'])==S['source_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],rows=rows,neck_target=list(neck_target),
 method='Saved material-set native, Cycles CPU24; original hoplite-b sprite lights. Original detailed bow loaded for rendering only under R74 hashes. All geometry and neck/shoulder fits unchanged; diagnostics not a clearance certificate.',
 author_review='pending',installed=False),indent=2));print('## R89 all17 proof images complete',flush=True)
