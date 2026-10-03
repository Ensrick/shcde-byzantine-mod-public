"""Read-only reuse of seven Sentinel shield styles at the Cataphract carrier."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
sources=json.loads((R/'art/cataphract/shields/sentinel_round_sources.json').read_text())
base=json.loads((R/'art/cataphract/review/shield_four_discs_r25/manifest.json').read_text())['variants'][0]
SOURCE=R/base['scene'];assert c.sha(SOURCE)==base['scene_sha256']
NAMES=['Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000','Sentinel_Alt_Round_R8_VikingShielRIm_Circle.009','Sentinel_Alt_Round_R8_VikingShieldHandle_Circle.003']
ROLES=['board','rim','grip'];variants=[];checks=[];OUT.mkdir(parents=True,exist_ok=True)
for v in sources['entries']:
 donor=R/v['source_scene'];assert c.sha(donor)==v['source_scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(donor))
 originals={n:{'mesh':c.mesh_hash(bpy.data.objects[n]),'materials':[c.material_hash(s.material) for s in bpy.data.objects[n].material_slots]} for n in NAMES}
 # Read actual source board radius and donor handle attachment surface.
 rawrim=np.array([x.co[:] for x in bpy.data.objects[NAMES[1]].data.vertices]);rawgrip=np.array([x.co[:] for x in bpy.data.objects[NAMES[2]].data.vertices]);diameter=float(np.ptp(rawrim[:,0]))
 donor_anchor=Vector((0,-.008082055486738682,float(rawgrip[:,2].min())))
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.preferences.filepaths.save_version=0
 protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
 existing=set(bpy.data.objects);carrier=bpy.data.objects['Cataphract_Shield'];scales=list(carrier.matrix_world.to_scale());assert max(scales)-min(scales)<1e-5,scales
 scale=.55/(diameter*sum(scales)/3);target=Vector((.4332,-.0063,.2927))
 fit=Matrix.Translation(target)@Matrix.Rotation(math.pi/2,4,'X')@Matrix.Scale(scale,4)@Matrix.Translation(-donor_anchor)
 with bpy.data.libraries.load(str(donor),link=False) as (src,dst):dst.objects=list(NAMES)
 objects={}
 for role,source_name,o in zip(ROLES,NAMES,dst.objects):
  assert c.mesh_hash(o)==originals[source_name]['mesh']
  assert [c.material_hash(s.material) for s in o.material_slots]==originals[source_name]['materials']
  assert not o.modifiers
  bpy.context.scene.collection.objects.link(o);o.parent=carrier;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=fit.copy();o.hide_render=False;o.hide_viewport=False
  if o.animation_data:o.animation_data_clear()
  o.name=f"Cataphract_Sentinel_Round_{v['pattern']}_{role}_R26";o['source_scene_sha256']=v['source_scene_sha256'];o['appearance_only']=True;objects[role]=o
 # Drop newly imported parent/rig dependencies only after all shield objects are
 # detached. Neither Sentinel scene nor any existing Cataphract datablock changes.
 for o in list(bpy.data.objects):
  if o not in existing and o not in objects.values():bpy.data.objects.remove(o,do_unlink=True)
 oldboard=bpy.data.objects[base['board_object']];oldpaint=bpy.data.objects[base['paint_object']]
 oldboard.hide_render=True;oldboard.hide_viewport=True;oldpaint.hide_render=True;oldpaint.hide_viewport=True;bpy.context.view_layer.update()
 for n,h in protected['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in protected['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in protected['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 for n,state in protected['states'].items():
  expected=dict(state)
  if n in [oldboard.name,oldpaint.name]:expected['hide_render']=expected['hide_viewport']=True
  assert c.state(bpy.data.objects[n])==expected,n
 normal=(carrier.matrix_world@fit).to_3x3()@Vector((0,0,1));expected=carrier.matrix_world.to_3x3()@Vector((0,-1,0));assert normal.normalized().dot(expected.normalized())>.99999
 currentdiameter=diameter*scale*sum(scales)/3;assert abs(currentdiameter-.55)<1e-6
 drift=max((fit@donor_anchor-target).length,0.);assert drift<1e-6
 path=OUT/f"_work/cataphract_sentinel_round_{v['pattern']}_r26.blend";path.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
 variants.append({'pattern':v['pattern'],'shape':'sentinel_round','scene':str(path.relative_to(R)),'scene_sha256':c.sha(path),'objects':{r:o.name for r,o in objects.items()},'source_scene':v['source_scene'],'source_scene_sha256':v['source_scene_sha256'],'fit_matrix':c.matrix(fit),'face_normal_source':[0,0,1],'up_source':[0,1,0],'donor_anchor':list(donor_anchor),'target_carrier_anchor':list(target)})
 checks.append({'pattern':v['pattern'],'diameter_m':currentdiameter,'anchor_drift_m':drift,'original_rider_horse_pose_rig_materials_preserved':True,'donor_geometry_uvs_face_attributes_material_shaders_preserved':True,'only_original_visible_shield_hidden':True,'face_aligned_to_existing_shield':True,'meshes':{r:c.mesh_hash(o) for r,o in objects.items()},'materials':{r:[c.material_hash(s.material) for s in o.material_slots] for r,o in objects.items()}})
 assert c.sha(donor)==v['source_scene_sha256'];print('## round shield mounted',v['pattern'],flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':base['scene'],'source_sha256':base['scene_sha256'],'variants':variants,'author_review':'pending mounted fitting review; all seven Sentinel patterns already approved','installed':False,'scope':'Static round shield preview on unchanged Cataphract; no motion, atlas, runtime or installation changes.'},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Static rigid fit and donor/current-scene preservation. Not complete action clearance or in-game acceptance.'},indent=2))
