"""Restore donor elbow/forearm transition; no new mesh, rig or pose changes."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
source=Path(bpy.data.filepath)
assert hashlib.sha256(source.read_bytes()).hexdigest()=='d15e4837a926deb82eff6920b706f486176dd224aa35acf2b6549ea504f2b6f6'
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
o=bpy.data.objects['Male_Peasant_Arms']
groups={g.name:g.index for g in o.vertex_groups}
def weight(v,names):return sum(g.weight for g in v.groups if g.group in {groups[n] for n in names})
arm={v.index:weight(v,['upperarm_l','upperarm_r','lowerarm_l','lowerarm_r']) for v in o.data.vertices}
hand={v.index:weight(v,['hand_l','hand_r']) for v in o.data.vertices}
faces=[p.index for p in o.data.polygons if max(arm[i] for i in p.vertices)>.25]
indices=sorted({i for f in faces for i in o.data.polygons[f].vertices})
mod=next(m for m in o.modifiers if m.type=='MASK');assert not mod.invert_vertex_group
old=o.vertex_groups[mod.vertex_group]
kept={v.index:next((g.weight for g in v.groups if g.group==old.index),0.) for v in o.data.vertices}
missing=[p.index for p in o.data.polygons if p.index in faces and not all(kept[i]>mod.threshold for i in p.vertices)]
assert missing, 'Must reproduce omitted elbow/forearm faces'
# Original source topology, skinning, UVs and closed elbow transition remain intact.
# Extend visibility to the entire donor arm; underlying forearm naturally overlaps the bracer.
new=o.vertex_groups.new(name='Lord_R21_Continuous_Arm_Coverage')
for i,w in kept.items():
 if w>0:new.add([i],w,'REPLACE')
new.add(indices,1.,'REPLACE');mod.vertex_group=new.name
slot=next(i for i,m in enumerate(o.data.materials) if m and m.name=='Varangian_Padded_Team')
colored=[f for f in faces if max(hand[i] for i in o.data.polygons[f].vertices)<.5]
for f in colored:o.data.polygons[f].material_index=slot
candidate=out/'Lord_Elbow_Join_R21.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),faces=faces,vertices=indices,baseline_missing_faces=missing,cloth_material_faces=colored,scope='Visibility and existing padded shader assignment only. No raw geometry, UV, deform weights, joints, fingers, weapon, cloth or animation changes.')
(out/'report.json').write_text(json.dumps(report,indent=2))
print('## R21 restored',len(missing),'missing elbow/forearm faces',flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('quarter',Vector((3,-4,.1))),('side',Vector((4,0,.1))),('rear',Vector((-3,4,.1)))]:
 cam=gk.ensure_camera('R21 elbow '+name);target=Vector((0,-.05,1.24));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.05;gk.render_png(cam,out/(name+'.png'),(720,720))
print('## R21 static views complete',flush=True)
