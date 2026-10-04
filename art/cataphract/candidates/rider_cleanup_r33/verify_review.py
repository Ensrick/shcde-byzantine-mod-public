"""Reopen repair, verify its scope and mount the approved R31 shield for review."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/rider_cleanup_r33'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
receipt=json.loads((OUT/'receipt.json').read_text());source=R/receipt['source'];candidate=R/receipt['candidate']
def geometry(o):
 return c.digest({'co':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'uv':{u.name:[list(v.uv) for v in u.data] for u in o.data.uv_layers},'weights':[[[o.vertex_groups[g.group].name,g.weight] for g in v.groups if o.vertex_groups[g.group].name!='Varangian_Armour_Shown'] for v in o.data.vertices]})
bpy.ops.wm.open_mainfile(filepath=str(source));src={o.name:geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
srcmat={m.name:c.material_hash(m) for m in bpy.data.materials if m.name not in ['Cataphract_Helmet_Steel','Cataphract_Helmet_Scales']}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];srcpose={b.name:c.matrix(b.matrix_basis) for b in rig.pose.bones};rest={b.name:c.matrix(b.matrix_local) for b in rig.data.bones}
bpy.ops.wm.open_mainfile(filepath=str(candidate));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hands=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
assert c.sha(source)==receipt['source_sha256']
assert all(geometry(bpy.data.objects[name])==h for name,h in src.items())
material_changes=[name for name,h in srcmat.items() if name in bpy.data.materials and c.material_hash(bpy.data.materials[name])!=h]
assert not material_changes,material_changes
assert all(c.matrix(rig.data.bones[name].matrix_local)==m for name,m in rest.items())
assert all(c.matrix(rig.pose.bones[name].matrix_basis)==m for name,m in srcpose.items() if name not in receipt['reset_digit_bases'])
assert bpy.data.objects['Byzantine_Mail_Gorget'].hide_render
assert not bpy.data.objects['Byzantine_Mail_Front_Slit_Liner'].hide_render
names={g.index:g.name for g in hands.vertex_groups};vg=hands.vertex_groups['Varangian_Armour_Shown'];mask=next(m for m in hands.modifiers if m.type=='MASK')
region={v.index for v in hands.data.vertices if any(g.weight>.02 and names[g.group].endswith('_l') and names[g.group].startswith(('hand','index','middle','ring','pinky','thumb','lowerarm')) for g in v.groups)}
assert region
assert all(any(g.group==vg.index and g.weight>mask.threshold for g in hands.data.vertices[i].groups) for i in region)
# All original skinning/geometry survives. Only the mask eligibility changes.
checks={'original_source_hash_unchanged':True,'all_original_mesh_geometry_uv_skin_weights_unchanged':True,'retained_nonhelmet_materials_unchanged':True,'save_pruned_unused_original_materials':[name for name in srcmat if name not in bpy.data.materials],'rig_rest_unchanged':True,'arm_wrist_and_right_hand_pose_unchanged':True,'native_left_digit_basis_identity':all(max(abs(b.matrix_basis[i][j]-float(i==j)) for i in range(4) for j in range(4))<1e-6 for b in rig.pose.bones if b.name in receipt['reset_digit_bases']),'left_visible_region_vertices':len(region),'restored_mask_vertices':len(receipt['added_mask_vertices']),'neck_patch_hidden_only':True,'lower_mail_slit_liner_retained':True,'coverage':'Static equipped candidate. Visual multi-angle proof; no animation or game claim.'}
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,18);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R33_Review');views=[]
def render(label,center,direction,size,res=680):
 gk.aim_camera(cam,Vector(center),direction,size);p=OUT/(label+'.png');gk.render_png(cam,p,(res,res));views.append({'label':label,'path':str(p.relative_to(R)),'sha256':c.sha(p)});print('## review',label,flush=True)
# Diagnostic whole arm, shield and decoration both hidden. No body/pose changes.
hidden=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','four_discs','long_kite'])]
for o in hidden:o.hide_render=True
center=rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['hand_l'].tail)*.5)
for label,d in [('arm_front',(0,1,-.1)),('arm_side',(-1,0,-.1)),('arm_quarter',(-.75,.66,-.1))]:render(label,center,d,.85,600)
for o in hidden:o.hide_render=False
# Current accepted smaller kite, unchanged library geometry/materials.
manifest=json.loads((R/'art/cataphract/review/shield_local_fillet_r31/manifest.json').read_text());entry=next(v for v in manifest['variants'] if v['key']=='almond_kite/chi_rho_gold');library=R/entry['library'];assert c.sha(library)==entry['library_sha256']
for name in ['Cataphract_No_Boss_Shield_R20','Cataphract_long_kite_Four_Discs_R25']:bpy.data.objects[name].hide_render=True;bpy.data.objects[name].hide_viewport=True
with bpy.data.libraries.load(str(library),link=False) as (a,b):b.objects=list(entry['objects'].values())
loaded=b.objects
for o in loaded:
 if o and o.name not in bpy.context.scene.objects:bpy.context.scene.collection.objects.link(o)
anchor=next(o for o in loaded if o.name.startswith('Cataphract_Shield_Anchor'));anchor.parent=bpy.data.objects['Cataphract_Shield'];anchor.matrix_parent_inverse=Matrix.Identity(4);anchor.matrix_basis=Matrix.Identity(4)
mounted=OUT/'_work/cataphract_rider_cleanup_r33_mounted.blend';bpy.ops.wm.save_as_mainfile(filepath=str(mounted))
for label,d in [('mounted_front',(0,1,-.24)),('mounted_quarter',(-.72,.7,-.24)),('mounted_side',(-1,0,-.2)),('mounted_back',(0,-1,-.22))]:render(label,(0,-.02,1.27),d,3.3)
render('native_size_material',(0,-.02,1.27),(-.72,.7,-.65),3.3,160)
checks['approved_shield_library_unchanged']=c.sha(library)==entry['library_sha256']
(OUT/'verified.json').write_text(json.dumps({'checks':checks,'base_candidate':str(candidate.relative_to(R)),'mounted_candidate':str(mounted.relative_to(R)),'mounted_sha256':c.sha(mounted),'shield':entry,'views':views,'author_review':'pending'},indent=2));print('## R33 independent static checks',checks,flush=True)
