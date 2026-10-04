"""Pronate the shield forearm using original palm landmarks, not finger edits."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/shield_carry_r35';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
source=R/'art/cataphract/review/shield_hand_r34/_work/cataphract_anatomical_wrist_r34.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];lo=rig.pose.bones['lowerarm_l'];hand=rig.pose.bones['hand_l']
elbow=lo.head.copy();wrist=hand.head.copy();old_lo=lo.matrix.copy();old_hand=hand.matrix.copy()
hand_basis=c.matrix(hand.matrix_basis)
protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
rest={b.name:c.matrix(b.matrix_local) for b in rig.data.bones}
poses={b.name:c.matrix(b.matrix_basis) for b in rig.pose.bones}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
shield_world={o.name:c.matrix(o.matrix_world) for o in bpy.context.scene.objects if any(s in o.name.lower() for s in ['shield','variant_board','variant_paint'])}
# Locate the palm side using the authored fingers' curl toward the palm.
# Their source pose is read only; no current finger or hand mesh is edited.
first=set(bpy.data.objects)
data_before={k:set(getattr(bpy.data,k)) for k in ['meshes','armatures','materials','images','actions','collections']}
bpy.ops.import_scene.gltf(filepath=str(R/'art/shared_humanoid/assets/Male_Peasant.gltf'))
imported=set(bpy.data.objects)-first;ref=next(o for o in imported if o.type=='ARMATURE')
ref.animation_data_clear()
tips=['index_03_l','middle_03_l','ring_03_l','pinky_03_l']
unbent={n:ref.pose.bones[n].tail.copy() for n in tips}
guide=json.loads((R/'art/cataphract/review/shield_hand_r34/source_grip.json').read_text())
for n,m in guide['source_digit_bases'].items():ref.pose.bones[n].matrix_basis=Matrix(m)
bpy.context.view_layer.update()
axis=ref.pose.bones['hand_l'].matrix.to_3x3().col[1].normalized()
curl=sum((ref.pose.bones[n].tail-unbent[n] for n in tips),Vector())
palm=(curl-axis*curl.dot(axis)).normalized()
palm_local=ref.pose.bones['hand_l'].matrix.to_3x3().inverted()@palm
for ob in list(imported):bpy.data.objects.remove(ob,do_unlink=True)
# Remove only unused data introduced by this read-only reference import.
# Never purge the working scene's existing variant materials or actions.
for k in ['collections','meshes','armatures','materials','images','actions']:
 collection=getattr(bpy.data,k)
 for block in set(collection)-data_before[k]:
  if block.users==0 or (k=='collections' and not block.all_objects):collection.remove(block)
forearm_axis=(wrist-elbow).normalized()
current=old_hand.to_3x3()@palm_local
current=(current-forearm_axis*current.dot(forearm_axis)).normalized()
# Rider left is +X: carrying palm faces inward, shield faces outward.
target=Vector((-1,0,0));target=(target-forearm_axis*target.dot(forearm_axis)).normalized()
roll=math.atan2(forearm_axis.dot(current.cross(target)),current.dot(target))
turn=Matrix.Rotation(roll,4,forearm_axis)
lo.matrix=Matrix.Translation(elbow)@turn@Matrix.Translation(-elbow)@old_lo
bpy.context.view_layer.update()
assert (lo.head-elbow).length<1e-6 and (hand.head-wrist).length<1e-6
assert c.matrix(hand.matrix_basis)==hand_basis,'Wrist basis changed'
assert all(c.matrix(rig.pose.bones[n].matrix_basis)==m for n,m in poses.items() if n!='lowerarm_l')
assert all(c.matrix(rig.data.bones[n].matrix_local)==m for n,m in rest.items())
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in protected.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
world_error=max(max(abs(bpy.data.objects[n].matrix_world[i][j]-m[i][j]) for i in range(4) for j in range(4)) for n,m in shield_world.items())
assert world_error<1e-6,('Shield moved with forearm roll',world_error)
new_palm=hand.matrix.to_3x3()@palm_local
angle=math.degrees((lo.tail-lo.head).angle(hand.tail-hand.head))
assert angle<5
work=OUT/'_work';work.mkdir(exist_ok=True)
dest=work/'cataphract_shield_carry_r35.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
receipt={'source':str(source.relative_to(R)),'source_sha256':c.sha(source),'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'roll_deg':math.degrees(roll),'reference':'Original CC0 Male_Peasant hand + UAL2 Idle_Shield_Loop frame12 curl landmarks (read only)','palm_local':list(palm_local),'before_palm':list(current),'after_palm':list(new_palm),'target_palm':list(target),'old_forearm_basis':poses['lowerarm_l'],'new_forearm_basis':c.matrix(lo.matrix_basis),'wrist_basis_unchanged':True,'forearm_to_hand_axis_deg':angle,'elbow_error_m':(lo.head-elbow).length,'wrist_error_m':(hand.head-wrist).length,'shield_world_max_error':world_error,'meshes_weights_materials_and_rest_exact':True,'status':'Pending author review; static carry only; no sprite export'}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2))
print('## carry roll',receipt,flush=True)
if '--no-render' in sys.argv:sys.exit(0)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R35_Carry_Review')
def render(label,center,d,size,res=650):
 gk.aim_camera(cam,Vector(center),d,size);gk.render_png(cam,OUT/(label+'.png'),(res,res));print('## render',label,flush=True)
render('mounted',(0,-.02,1.27),(-.72,.7,-.24),3.3,700)
arm_center=rig.matrix_world@((rig.pose.bones['upperarm_l'].head+hand.tail)*.5)
render('shield_on',arm_center,(-.75,.66,-.1),1.15)
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','variant_board','variant_paint','four_discs','long_kite']):o.hide_render=True
for label,d in [('arm_front',(0,1,-.1)),('arm_side',(-1,0,-.1)),('arm_quarter',(-.75,.66,-.1))]:render(label,arm_center,d,1.0)
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render and (o.name.startswith('Cataphract_R') or o.name.startswith('Kenchoo_')):o.hide_render=True
render('hand_inner',rig.matrix_world@((hand.head+hand.tail)*.5),(.85,.45,-.1),.37,700)
