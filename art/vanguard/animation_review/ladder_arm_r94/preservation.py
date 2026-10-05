"""Saved exact appearance/rest-rig preservation versus reviewed R93 ladder."""
import bpy,json,sys,gc
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/reference_workflow/checks')]
import common as h,compare_preservation as cp
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(m['scene'])==m['sha256'] and h.sha(m['source_scene'])==m['source_sha256'];cats={};counts={}
for label,path in [('candidate',m['scene']),('source',m['source_scene'])]:
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path);snap,issues=cp.snapshot('Shared_Humanoid_CC0_Rig')
 assert all(i['path']=='images/Render Result' and i['reason']=='unpacked_or_generated_image_pixels_not_hashed' for i in issues),issues
 cats[label]={n:cp.digest(snap[n]) for n in ('meshes','materials','rig','object_hierarchy')};cats[label]['authored_images']=cp.digest({n:v for n,v in snap['images'].items() if n!='Render Result'});counts[label]=dict(meshes=len(snap['meshes']),materials=len(snap['materials']),authored_images=len(snap['images'])-int('Render Result' in snap['images']),native_bones=len(snap['rig']['bones']));del snap;gc.collect()
assert cats['candidate']==cats['source'],cats
report=dict(sha256=m['sha256'],source_sha256=m['source_sha256'],protected_categories_equal=True,category_hashes=cats,counts=counts,scope='Exact all saved meshes/UVs/weights, authored materials/images, native rest rig and object hierarchy against R93, including the derived shield and guide. Pose/action and visible contacts checked separately; no universal anatomical certification.')
(HERE/'scoped_preservation.json').write_text(json.dumps(report,indent=2)+'\n');print('## R94 protected assets and mounts exact',counts,flush=True)
