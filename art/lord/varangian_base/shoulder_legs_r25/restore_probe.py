"""Restore donor leg materials and compare the actual continuous arm surface."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='bc52e5044eeb2b940959f83692e13f88117cc35df4c81bb6bd96e66a819e9256'
s=bpy.context.scene;s.frame_set(257);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];legs=bpy.data.objects['Male_Peasant_Legs'];leg_original=[m.name if m else None for m in legs.data.materials]
for slot in legs.material_slots:slot.link='DATA'
bg=bpy.data.objects['Varangian_Armour_BG'];bg.data=bg.data.copy();gold=bg.material_slots[0].material;original=bg.data.materials[0];bg.material_slots[0].link='DATA';bg.data.materials.append(gold);groups={g.index:g.name for g in bg.vertex_groups};metal=[]
for p in bg.data.polygons:
 w=sum(g.weight for i in p.vertices for g in bg.data.vertices[i].groups if groups[g.group] in ['calf_l','calf_r','foot_l','foot_r','ball_l','ball_r'])/len(p.vertices)
 if w<.5:p.material_index=1
 else:metal.append(p.index)
assert len(metal)>2000;assert original.name=='varangian_armour_bg'
base=out/'Lord_R25_Default_Legs.blend';bpy.ops.wm.save_as_mainfile(filepath=str(base),compress=True)
(out/'defaults.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(base),candidate_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),original_pants=leg_original,original_leg_material=original.name,original_leg_faces=metal,retained_bracer_material=gold.name),indent=2));print('## R25 donor leg default restoration',leg_original,original.name,len(metal),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
cam=gk.ensure_camera('R25 continuous arm probe');target=Vector((.15,-.06,1.15));cam.location=target+Vector((3,-4,.15));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.75
body=bpy.data.objects['Male_Peasant_Body'];cape=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'];body.hide_render=True;cape.hide_render=True
gk.render_png(cam,out/'original_arm_only.png',(720,720));print('## R25 isolated original arm',flush=True)
body.hide_render=False;cape.hide_render=False
target=Vector((0,.04,.48));cam.location=target+Vector((2,-4,.1));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.02;gk.render_png(cam,out/'default_legs.png',(720,720));print('## R25 donor leg default preview',flush=True)
