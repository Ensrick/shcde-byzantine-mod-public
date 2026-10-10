"""Bounded Lord ear/helmet/undercoat fitting. Source R13 stays untouched."""
import bpy, json, math, sys, hashlib
from pathlib import Path
from mathutils import Vector,Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
data_dir=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15');out=data_dir/'v2';out.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene;scene.frame_set(660)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];H=rig.matrix_world@rig.pose.bones['Head'].matrix
anatomy=json.loads((data_dir/'anatomy.json').read_text())
report={'status':'PROPOSED','source':bpy.data.filepath,'source_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'source_frame':660,'protected':'Action keys, rest rig, hands, weapons, UVs, material graphs, torso armor, cape and legs unchanged. Additional masks preserve raw mesh data.'}
def mask(name,selection,label):
 ob=bpy.data.objects[name];g=ob.vertex_groups.new(name=label);g.add(list(range(len(ob.data.vertices))),1.0,'REPLACE');g.remove(selection)
 mod=ob.modifiers.new(label,'MASK');mod.vertex_group=g.name
 # Apply before skinning; full original raw mesh and weights remain recoverable.
 idx=list(ob.modifiers).index(mod);bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
 return len(selection)
h=anatomy['CC0_Head_Only'];gi=h['groups'].index('Head')
ears=[i for i,p in enumerate(h['head_local']) if abs(p[0])>.077 and .058<p[1]<.117 and -.037<p[2]<.023 and dict(h['weights'][i]).get(gi,0)>.9]
assert ears and any(h['head_local'][i][0]<0 for i in ears) and any(h['head_local'][i][0]>0 for i in ears)
report['ear_vertices_removed']=mask('CC0_Head_Only',ears,'Lord_R15_Ears_Removed')
report['ear_selection']=ears
# Entire multipart helmet moves together, relative to the current anatomical head.
pivot=Vector((.018,.045,1.573));axis=(H.to_3x3()@Vector((1,0,0))).normalized()
rotation=Matrix.Rotation(math.radians(4),4,axis)
delta=Matrix.Translation(Vector((0,-.003,-.001)))@Matrix.Translation(pivot)@rotation@Matrix.Diagonal(Vector((1.09,1.09,1,1)))@Matrix.Translation(-pivot)
parts=[ob for ob in scene.objects if ob.type=='MESH' and ob.name.startswith('Lord_Helmet') and not ob.hide_render]
for ob in parts: ob.matrix_world=delta@ob.matrix_world
report['helmet_fit']={'parts':[o.name for o in parts],'forward_tilt_deg':4,'radial_fit_scale':1.09,'translation_m':[0,-.003,-.001],'pivot_world_m':list(pivot)}
# Redundant Quaternius chest layer protrudes through the donor padded neck/shoulders.
b=anatomy['Male_Peasant_Body'];indices={n:b['groups'].index(n) for n in ['spine_01','spine_02','spine_03','neck_01','Head']}
covered=[]
for i,p in enumerate(b['world']):
 w=dict(b['weights'][i]);trunk=sum(w.get(v,0) for v in indices.values())
 if p[2]>.975 and abs(p[0]-.012)<.255 and trunk>.55:covered.append(i)
assert covered
report['covered_jacket_vertices_removed']=mask('Male_Peasant_Body',covered,'Lord_R15_Redundant_Chest_Underlayer')
# Donor padding is kept at neck/shoulders; only its central region covered by cuirass is hidden.
v=anatomy['Varangian_Armour_Torso'];covered=[]
for i,p in enumerate(v['world']):
 if .99<p[2]<1.355 and abs(p[0]-.01)<.158:covered.append(i)
assert covered
report['covered_donor_padding_vertices_removed']=mask('Varangian_Armour_Torso',covered,'Lord_R15_Covered_Chest_Padding')
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Lord_Head_Fit_R15.blend'))
report['candidate_sha256']=hashlib.sha256((out/'Lord_Head_Fit_R15.blend').read_bytes()).hexdigest()
(out/'fit_receipt.json').write_text(json.dumps(report,indent=2))
print('## Local head fitting',json.dumps(report),flush=True)
# Review actual source shaders, never save preview tint back into scene.
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('front',Vector((-.5,-4,.05))),('side',Vector((-4,-.15,.05)))]:
 cam=gk.ensure_camera('Lord_R15_'+key);target=Vector((.012,.02,1.54));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.71
 gk.render_png(cam,out/('fit_'+key+'.png'),(720,720))

