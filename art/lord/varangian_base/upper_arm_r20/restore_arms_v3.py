"""Restore original upper-arm surfaces under the padded sleeves, keeping torso/grip/cloth intact."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='048732452c833d1216967dea5c7216cea87415ef3c2d43c58615144d88e142fd'
ob=bpy.data.objects['Male_Peasant_Arms'];arm_ids={g.index for g in ob.vertex_groups if g.name.startswith('upperarm_')};assert len(arm_ids)==2
weights={v.index:sum(g.weight for g in v.groups if g.group in arm_ids) for v in ob.data.vertices}
faces=[p.index for p in ob.data.polygons if max(weights[i] for i in p.vertices)>.25]
indices=sorted({i for f in faces for i in ob.data.polygons[f].vertices});assert len(faces)>100 and len(indices)>100
restored={}
for mod in ob.modifiers:
 if mod.type!='MASK':continue
 assert not mod.invert_vertex_group
 old=ob.vertex_groups[mod.vertex_group];before={v.index:next((g.weight for g in v.groups if g.group==old.index),0.) for v in ob.data.vertices}
 new=ob.vertex_groups.new(name='R20 sleeve restore '+mod.name)
 for i,w in before.items():
  if w>0:new.add([i],w,'REPLACE')
 new.add(indices,1.,'REPLACE');restored[mod.name]=[i for i in indices if before[i]<=0];mod.vertex_group=new.name
# Reuse the existing team's padded-cloth shader for these restored sleeve faces;
# keep original torso shader and all original slots. No skin/hands are recolored.
pad=bpy.data.objects['Varangian_Armour_Torso'];hidden=pad.data.attributes['lord_hidden']
material_indices={p.material_index for p in pad.data.polygons if not hidden.data[p.index].value}
assert len(material_indices)==1,('Expected unique padded-cloth slot',material_indices)
slot=next(iter(material_indices));material=pad.material_slots[slot].material;assert material
ob.data.materials.append(material);new_slot=len(ob.data.materials)-1
for f in faces:ob.data.polygons[f].material_index=new_slot
bpy.context.view_layer.update();candidate=out/'Lord_Upperarms_R20_Sleeves.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(status='PROPOSED full-sleeve restoration',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),object=ob.name,faces=faces,vertices=indices,restored_by_mask=restored,padded_material=material.name,material_slot=new_slot,scope='Raw upper-arm positions/topology/UVs/skin weights retained; additional mask keep groups and sleeve-only original padded material assignment. No fingers/body pose/action/rig/cloth/equipment changes.')
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R20 complete sleeves',len(faces),len(indices),material.name,flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('quarter',Vector((3,-4,.1))),('rear',Vector((-3,4,.1)))]:
 cam=gk.ensure_camera('R20 full sleeve '+name);target=Vector((0,-.05,1.24));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.05;gk.render_png(cam,out/(name+'.png'),(720,720))
print('## R20 full sleeve views complete',flush=True)
