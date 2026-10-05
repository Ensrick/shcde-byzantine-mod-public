"""Additional Cycles views of the immutable saved R5 pose."""
from pathlib import Path
p=Path(__file__).with_name('tilted_guard_r5.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
meta=json.loads((OUT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
preserve(meta['protected'])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord tilted guard review');frames=OUT/'frames'
views={'quarter':((-4,-6,1.50),(0,0,1),2.48,(540,675)),
       'right':((-6,0,1.15),(0,0,1),2.48,(540,675)),
       'back':((0,6,1.15),(0,0,1),2.48,(540,675))}
for name,(loc,target,scale,size) in views.items():
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(name+'.png'),size);print('## Tilted guard view',name,flush=True)
hidden=[]
for name in ['Lord_R43_Settled_Cape','Lord_Cloak_Gold_Clasp','Lord_Cloak_Clasp_Emblem','Lord_R42_Cloak_Clasp_Armor_Pin',
             'Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R']:
 obj=bpy.data.objects.get(name)
 if obj and not obj.hide_render:hidden.append(obj);obj.hide_render=True
for name,loc in [('unobstructed_front',(0,-6,1.15)),('unobstructed_left',(6,0,1.15))]:
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.48
 gk.render_png(cam,frames/(name+'.png'),(540,675));print('## Diagnostic pose view',name,flush=True)
for obj in hidden:obj.hide_render=False
(OUT/'review_render.json').write_text(json.dumps({'candidate_sha256':meta['candidate_sha256'],
 'recipe_sha256':sha(__file__),'cycles_samples':16,'sprite_lights':cfg['lighting']['preset'],'team_tint':'3D red',
 'view_scope':'front/left from initial probe; quarter/right/back and separately labeled cloak/shoulder-armor-hidden diagnostics',
 'diagnostic_render_only_hidden_parts':[o.name for o in hidden],
 'frame':96,'author_review':'pending','no_sprite_export_or_installation':True},indent=2))
