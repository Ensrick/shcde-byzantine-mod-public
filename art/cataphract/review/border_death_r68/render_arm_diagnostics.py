"""Review-only unobstructed arm chain; never save occluder changes."""
from pathlib import Path
import bpy,json,sys,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
receipt=json.loads((H/'scene_receipt.json').read_text());path=W/receipt['scene']
assert hashlib.sha256(path.read_bytes()).hexdigest()==receipt['sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
(H/'image_dependency_receipt.json').write_text(json.dumps({'scene_sha256':receipt['sha256'],'images':[{'name':im.name,'packed':bool(im.packed_file),'has_data':bool(im.has_data),'source_basename':Path(im.filepath).name} for im in bpy.data.images if im.source=='FILE']},indent=2),encoding='utf-8')
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
hidden=[];shield_members=set(bpy.data.objects['Cataphract_Shield'].children_recursive)
for o in scene.objects:
 if o.type=='MESH' and (o in shield_members or 'Cloak' in o.name or 'Shield' in o.name or 'shield' in o.name):
  o.hide_render=True;hidden.append(o.name)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cam=gk.ensure_camera('R68_Unobstructed_Arm_Review')
views={'front':(0,1,-.25),'side':(1,0,-.25),'quarter':(-.65,1,-.35)}
for f in [1,37,73]:
 scene.frame_set(f);bpy.context.view_layer.update();center=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).translation
 for name,direction in views.items():
  gk.aim_camera(cam,center,direction,2.6);gk.render_png(cam,W/'arm_diagnostics'/name/f'p{f:03d}.png',(540,540))
(H/'arm_diagnostic_receipt.json').write_text(json.dumps({'scene_sha256':receipt['sha256'],'frames':[1,37,73],'views':views,'hidden_review_only':hidden,'scope':'actual saved shoulder-to-hand chain; occluders hidden only for these diagnostic images; no scene save'},indent=2),encoding='utf-8')
print('## unobstructed arm diagnostics rendered; native saved asset unchanged',flush=True)
