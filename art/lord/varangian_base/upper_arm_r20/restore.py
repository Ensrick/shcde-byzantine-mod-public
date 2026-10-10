"""Restore actual donor upper sleeves excluded by an inherited chest mask."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='c4081bdd9ce03fe1bbb6f45e558018757c49a2e9b32d2ec6aa42849a6492be60'
ob=bpy.data.objects['Varangian_Armour_Torso'];mod=ob.modifiers['Lord_R15_Covered_Chest_Padding'];old=ob.vertex_groups[mod.vertex_group]
hidden=ob.data.attributes['lord_hidden'];arm_ids={g.index for g in ob.vertex_groups if g.name.startswith('upperarm_')};assert len(arm_ids)==2
weights={v.index:sum(g.weight for g in v.groups if g.group in arm_ids) for v in ob.data.vertices}
faces=[p.index for p in ob.data.polygons if not hidden.data[p.index].value and max(weights[i] for i in p.vertices)>.15]
indices=sorted({i for f in faces for i in ob.data.polygons[f].vertices});assert len(faces)>30 and len(indices)>50
before={v.index:next((g.weight for g in v.groups if g.group==old.index),0.) for v in ob.data.vertices}
restored=[i for i in indices if before[i]<=0];assert restored
new=ob.vertex_groups.new(name='Lord_R20_Covered_Chest_Keep_Upper_Sleeves')
for i,w in before.items():
 if w>0:new.add([i],w,'REPLACE')
new.add(indices,1.,'REPLACE');mod.vertex_group=new.name;bpy.context.view_layer.update()
report=dict(status='PROPOSED diagnostic sleeve restoration',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),object=ob.name,mask=mod.name,original_mask_group=old.name,new_mask_group=new.name,selected_faces=faces,selected_vertices=indices,restored_vertices=restored,raw_mesh_uv_material_weights_unchanged=True,scope='Additional keep-mask membership only for original padded upper-arm faces; original mask retained. Plate/skirt hide node unchanged; no body/action/grip/cloth edits.')
(out/'selection.json').write_text(json.dumps(report,indent=2));candidate=out/'Lord_Upperarms_R20.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);report['candidate']=str(candidate);report['candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();(out/'report.json').write_text(json.dumps(report,indent=2));print('## R20 restore',json.dumps({k:v for k,v in report.items() if not isinstance(v,list)}),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('quarter',Vector((3,-4,.1))),('rear',Vector((-3,4,.1)))]:
 cam=gk.ensure_camera('R20 sleeve '+name);target=Vector((0,-.05,1.24));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.05;gk.render_png(cam,out/(name+'.png'),(720,720))
print('## R20 restored views complete',flush=True)
