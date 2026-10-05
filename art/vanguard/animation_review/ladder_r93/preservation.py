"""Exact original authored-data comparison, excluding explicit derived additions."""
import bpy,json,sys,gc
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/reference_workflow/checks')]
import common as h,compare_preservation as cp
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(m['scene'])==m['sha256'] and h.sha(m['source_scene'])==m['source_sha256'];cats={};hierarchies={};counts={};unsupported={}
for label,path in [('candidate',m['scene']),('source',m['source_scene'])]:
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path);snap,issues=cp.snapshot('Shared_Humanoid_CC0_Rig');unsupported[label]=issues
 assert all(i['path']=='images/Render Result' and i['reason']=='unpacked_or_generated_image_pixels_not_hashed' for i in issues),issues
 if label=='candidate':
  assert snap['meshes'].pop('R93_Ladder_Guide')['data_name']=='R93_Ladder_Guide_Mesh';snap['materials'].pop('R93_Ladder_Guide_Wood')
  assert snap['meshes'].pop(m['stowed_shield'])['data_name']=='Vanguard_Stowed_Kite_Shield_R93_Mesh'
  for n in ('R93_Ladder_Guide','R93_Ladder_Lean',m['stowed_shield']):snap['object_hierarchy'].pop(n)
 cats[label]={n:cp.digest(snap[n]) for n in ('meshes','materials','rig')};cats[label]['authored_images']=cp.digest({n:v for n,v in snap['images'].items() if n!='Render Result'});hierarchies[label]=snap['object_hierarchy'];counts[label]=dict(meshes=len(snap['meshes']),materials=len(snap['materials']),authored_images=len(snap['images'])-int('Render Result' in snap['images']),native_bones=len(snap['rig']['bones']));del snap;gc.collect()
assert cats['candidate']==cats['source'],cats
diffs,count=cp.field_differences(hierarchies['source'],hierarchies['candidate']);allowed=['/'+m['rig']+'/parent']
assert count==len(diffs) and all(any(d['path'].startswith(p) for p in allowed) for d in diffs),diffs
assert h.sha(m['source_scene'])==m['source_sha256'] and h.sha(m['scene'])==m['sha256']
report=dict(sha256=m['sha256'],source_sha256=m['source_sha256'],protected_categories_equal=True,category_hashes=cats,counts=counts,allowed_hierarchy_differences=diffs,unsupported_features=unsupported,excluded_preview_additions=['R93_Ladder_Guide mesh/object/material','R93_Ladder_Lean empty'],excluded_derived_equipment=[m['stowed_shield']],scope='Exact original saved unit meshes/UVs/weights, authored materials/images and original native rest rig. New back shield is checked by its separate manifest geometry hash; review guide excluded. Only review-rig parenting differs among original hierarchy records. Generated Render Result is not an authored texture. Modifiers/anatomy/motion require separate checks.')
(HERE/'scoped_preservation.json').write_text(json.dumps(report,indent=2)+'\n');print('## R93 protected unit assets/native rig exact',counts,flush=True)
