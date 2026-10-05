"""Additional full-arm and hidden-kit diagnostic views; never saves the scene."""
from pathlib import Path
p=Path(__file__).with_name('left_overhand_r6.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
meta=json.loads((OUT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256'];preserved(meta)
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord overhand remaining views');frames=OUT/'frames'
def render(name,loc):
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.48
 gk.render_png(cam,frames/(name+'.png'),(540,675));print('## Overhand additional view',name,flush=True)
for name,loc in [('quarter',(-4,-6,1.50)),('right',(-6,0,1.15)),('back',(0,6,1.15))]:render(name,loc)
hidden=[]
for name in ['Lord_R43_Settled_Cape','Lord_Cloak_Gold_Clasp','Lord_Cloak_Clasp_Emblem','Lord_R42_Cloak_Clasp_Armor_Pin','Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R']:
 obj=bpy.data.objects.get(name)
 if obj and not obj.hide_render:hidden.append(obj);obj.hide_render=True
for name,loc in [('unobstructed_front',(0,-6,1.15)),('unobstructed_left',(6,0,1.15))]:render(name,loc)
for obj in hidden:obj.hide_render=False
(OUT/'review_render.json').write_text(json.dumps({'candidate_sha256':meta['candidate_sha256'],'recipe_sha256':sha(__file__),
 'render':'Cycles16 / Standard / None / hoplite-b fixed sprite lights','frame':96,'team_tint':'3D red',
 'normal_views':['front','left','hand','quarter','right','back'],'diagnostic_hidden_parts':[o.name for o in hidden],
 'scene_saved_after_diagnostic':False,'author_review':'pending'},indent=2))
