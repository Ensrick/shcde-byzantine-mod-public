"""Fresh-reopen preservation check for each material-only R49 candidate."""
import json,sys
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import render_preview as review
import idle_padded_r6

manifest=json.loads((review.WORK/'manifest.json').read_text(encoding='utf-8'))
scene=Path(bpy.data.filepath)
entry=next(row for row in manifest['coats'] if row.get('candidate_scene')==str(scene))
assert review.sha(scene)==entry['candidate_sha256']
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
for name,digest in manifest['protected_mesh_sha256'].items():assert review.mesh(bpy.data.objects[name])==digest,name
assert review.pose()==manifest['protected_rig_pose_sha256']
for name,digest in manifest['protected_material_sha256'].items():assert idle_padded_r6.material_signature(bpy.data.materials[name])==digest,name
for path,digest in manifest['original_coat_files_sha256'].items():assert review.sha(path)==digest,path
body=bpy.data.objects[review.coats.original.BODY]
assert body.data.materials[0].get('r49_coat')==entry['coat']
for name in ('R49_Horse_HairZone','R49_Horse_MuzzleZone','R49_Horse_HoofZone'):
    attr=body.data.attributes[name];assert len(attr.data)==7422 and sum(v.value>.25 for v in attr.data)>10,name
assert review.sha(manifest['source_scene'])==manifest['source_sha256']
result={'coat':entry['coat'],'candidate_sha256':entry['candidate_sha256'],
    'protected_meshes':len(manifest['protected_mesh_sha256']),'protected_rigs':len(manifest['protected_rig_pose_sha256']),
    'protected_materials':len(manifest['protected_material_sha256']),'semantic_attributes_nonempty':True,
    'original_files_unchanged':True,'author_review':'pending','scope':'Fresh-reopen static pose and material preservation; not continuous motion validation.'}
(review.WORK/(entry['coat']+'_saved_checks.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
print('## R49 saved-scene checks',entry['coat'],result['protected_meshes'],'meshes',flush=True)
