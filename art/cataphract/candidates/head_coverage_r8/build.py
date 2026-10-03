import sys,bpy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/head_coverage_r8'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import armor,common as c,gear_kit as gk
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in bpy.context.scene.objects}
rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
mats={m.name:c.material_hash(m) for m in bpy.data.materials}
f=armor.Fitter();new=[f.build_head(),f.build_neck()]
for n in (armor.OLD_HEAD,armor.OLD_NECK):bpy.data.objects[n].hide_render=True;bpy.data.objects[n].hide_viewport=True
bpy.context.view_layer.update();report={}
for ob in new:
 co,tr=gk.world_mesh(ob);tree=gk.world_bvh(ob)
 report[ob.name]={'vertices':len(ob.data.vertices),'faces':len(ob.data.polygons),'evaluated_triangles':len(tr),
  'static_contacts':{n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in [f.horse.name,'Kenchoo_Sphere','Kenchoo_Sphere.001',c.FRONT]}}
report['head_neck_contacts']=len(gk.world_bvh(new[0]).overlap(gk.world_bvh(new[1])))
file=OUT/'_work/cataphract_poll_cheek_throat_r8.blend';file.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
rec={'contract':spec,'scene':str(file.relative_to(R)),'sha256':c.sha(file),'geometry':report,
 'protected_meshes':protected,'protected_states':states,'protected_rigs':rigs,'protected_materials':mats,
 'hidden':[armor.OLD_HEAD,armor.OLD_NECK],'new_objects':[o.name for o in new],
 'coverage':spec['coverage'],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(rec,indent=2));print('## head coverage built',json.dumps(report),flush=True)
