"""Single original arm cloth surface; volume-preserving cloth, untouched grasp."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath);r=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/defaults_v1/defaults.json').read_text());assert hashlib.sha256(source.read_bytes()).hexdigest()==r['candidate_sha256']
s=bpy.context.scene;s.frame_set(240);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arm=bpy.data.objects['Male_Peasant_Arms'];groups={g.index:g.name for g in arm.vertex_groups};grasp=[v.index for v in arm.data.vertices if any(groups[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')) and g.weight>0 for g in v.groups)]
baseline=[]
for f in [240,257,270,300,330,360]:
 s.frame_set(f);bpy.context.view_layer.update();m=next(m for m in arm.modifiers if m.type=='MASK');m.show_viewport=False;bpy.context.view_layer.update();v,t=gk.world_mesh(arm);assert len(v)==len(arm.data.vertices);baseline.append(v[grasp].copy());m.show_viewport=True
cloth=arm.vertex_groups.new(name='Lord_R25_Cloth_Only_Volume');selected=[]
for v in arm.data.vertices:
 if v.index in grasp:continue
 if sum(g.weight for g in v.groups if groups.get(g.group,'').startswith(('upperarm_','lowerarm_','VG_ANAT_ARM_','clavicle_')))>0:
  cloth.add([v.index],1,'REPLACE');selected.append(v.index)
assert len(selected)>500
first=next(m for m in arm.modifiers if m.type=='ARMATURE');second=arm.modifiers.new('R25 cloth volume; original hand skinning retained','ARMATURE');second.object=rig;second.use_multi_modifier=True;second.use_deform_preserve_volume=True;second.vertex_group=cloth.name
# Consecutive armature modifiers are required for shared-input blending.
while list(arm.modifiers).index(second)>list(arm.modifiers).index(first)+1:
 bpy.context.view_layer.objects.active=arm;bpy.ops.object.modifier_move_up(modifier=second.name)
error=0.
for j,f in enumerate([240,257,270,300,330,360]):
 s.frame_set(f);bpy.context.view_layer.update();m=next(m for m in arm.modifiers if m.type=='MASK');m.show_viewport=False;bpy.context.view_layer.update();v,t=gk.world_mesh(arm);error=max(error,float(np.linalg.norm(v[grasp]-baseline[j],axis=1).max()));m.show_viewport=True
assert error<1e-7,('Original hand changed',error)
# The original restored arm now supplies the whole sleeve. Keep the redundant
# jacket immutable but hidden, instead of overlapping sleeves/shoulder tubes.
bpy.data.objects['Male_Peasant_Body'].hide_render=True;bpy.data.objects['Male_Peasant_Body'].hide_set(True)
s.frame_set(240);bpy.context.view_layer.update();candidate=out/'Lord_R25_Continuous_Arm.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'report.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),cloth_vertices=selected,protected_grasp_vertices=grasp,grasp_error_m=error,probe_frames=[240,257,270,300,330,360],scope='Original closed fists, bones and action untouched. Only cloth skinning blend and duplicate jacket visibility changed. Whole-cycle deformation/contacts and new cloth solve pending.'),indent=2));print('## R25 single sleeve hybrid skinning',len(selected),'protected grasp',len(grasp),error,flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
s.frame_set(257);bpy.context.view_layer.update()
for name,d in [('quarter',(3,-4,.15)),('side',(4,0,.15))]:
 cam=gk.ensure_camera('R25 hybrid arm '+name);target=Vector((.13,-.04,1.18));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.76;gk.render_png(cam,out/(name+'.png'),(720,720));print('## R25 hybrid arm actual view',name,flush=True)
