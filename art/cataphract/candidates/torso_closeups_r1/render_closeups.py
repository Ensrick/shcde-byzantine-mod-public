"""Camera-only close-ups of the saved torso/native-cloth candidate."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/torso_closeups_r1'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,anim_cookbook as ac,render_sprites as rs
source=Path(bpy.data.filepath);source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
assert source.name=='cataphract_varangian_native_cloak_PROOF.blend'
torso=bpy.data.objects['Cataphract_Varangian_Torso_R1'];tt=bpy.data.objects['Review_Turntable']
native=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
assert not native.modifiers['Native_Blender_Cloth_no_wind'].show_render
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False
scene.render.use_border=False
OUT.mkdir(parents=True,exist_ok=True);(OUT/'frames').mkdir(exist_ok=True)
baseline={o.name:hashlib.sha256(np.array([list(v.co) for v in o.data.vertices],dtype=np.float64).tobytes()).hexdigest()
          for o in scene.objects if o.type=='MESH'}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
basis=np.array([list(map(list,b.matrix_basis)) for b in rig.pose.bones])
tt_saved=tt.rotation_euler.copy();visibility={o.name:o.hide_render for o in scene.objects}
cam=gk.ensure_camera('Cataphract_Armor_Closeups')
def draw(name,label,facing,objects,hide=(),elevation=10):
 for n,state in visibility.items():bpy.data.objects[n].hide_render=state
 for n in hide:bpy.data.objects[n].hide_render=True
 tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 points=np.concatenate([ac.world_mesh(o)[0] for o in objects]);assert len(points)>100
 if objects==[torso]:
  # The donor's disconnected hidden/tiny geometry extends well below its
  # chest. Identify the inspected torso band from actual anatomical joints,
  # rather than framing every vertex in the object by its name alone.
  lo=(rig.matrix_world@rig.pose.bones['pelvis'].head).z-.10
  hi=(rig.matrix_world@rig.pose.bones['spine_03'].tail).z+.10
  points=points[(points[:,2]>=lo)&(points[:,2]<=hi)]
  assert len(points)>500,('Empty anatomical chest band',lo,hi)
 angle=math.radians(elevation);direction=Vector((0,math.cos(angle),-math.sin(angle)))
 right=Vector((1,0,0));up=Vector((0,math.sin(angle),math.cos(angle)))
 # Center the requested actual surface in camera coordinates, with 15% margins.
 xp=points@np.array(right);yp=points@np.array(up);depth=points@np.array(direction)
 target=right*((xp.max()+xp.min())*.5)+up*((yp.max()+yp.min())*.5)+direction*float(depth.mean())
 ortho=float(max(np.ptp(xp),np.ptp(yp))*1.16)
 gk.aim_camera(cam,target,direction,ortho);bpy.context.view_layer.update()
 path=OUT/'frames'/f'{name}.png';gk.render_png(cam,path,(1200,1200))
 print('## close-up',name,'surface vertices',len(points),'ortho',ortho,flush=True)
 return {'name':name,'label':label,'facing':facing,'camera_elevation_degrees':elevation,
         'ortho_m':ortho,'target_m':list(target),'inspection_hidden_objects':list(hide),'surface_vertices':len(points)}
shield='Cataphract_Shield';cloak=native.name
views=[]
views.append(draw('cataphract_chest_front','Chest, shoulder plates and gold belt',3,[torso]))
views.append(draw('cataphract_chest_three_quarter','Three-quarter armor / shield hidden',4,[torso],(shield,)))
views.append(draw('cataphract_chest_side','Side fit / shield and cloak hidden',5,[torso],(shield,cloak)))
views.append(draw('cataphract_chest_back','Back armor / cloak hidden',7,[torso],(cloak,)))
flanks=bpy.data.objects['Cataphract_R3_Full_Croup_Flanks_Tail_Split']
views.append(draw('cataphract_horse_flank_armor','Existing horse barding / cloak hidden',5,[flanks],(cloak,shield),15))
head=[bpy.data.objects[n] for n in ('Cataphract_R3_Full_Neck_Scale_Hood','Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor')]
views.append(draw('cataphract_horse_head_armor','Existing horse head and neck armor',4,head,(shield,),15))
tt.rotation_euler=tt_saved
for name,state in visibility.items():bpy.data.objects[name].hide_render=state
bpy.context.view_layer.update()
assert np.array_equal(basis,np.array([list(map(list,b.matrix_basis)) for b in rig.pose.bones]))
for name,sha in baseline.items():
 assert hashlib.sha256(np.array([list(v.co) for v in bpy.data.objects[name].data.vertices],dtype=np.float64).tobytes()).hexdigest()==sha,name
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_sha
report={'source_scene':str(source.relative_to(R)),'source_sha256':source_sha,
 'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'render':{'engine':'CYCLES','samples':32,'pixels':[1200,1200],
 'lighting':cfg['lighting']['preset'],'denoise':scene.cycles.use_denoising},'views':views,
 'unchanged':{'source_file':True,'original_vertex_hashes':len(baseline),'rider_pose_bases':True,'materials':True},
 'scope':'Camera-only still close-ups; temporary visibility changes noted by view; no scene saved, no model or game edits',
 'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2))
print('## armor close-ups complete',flush=True)
