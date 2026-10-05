"""Additional leg contacts and scoped appearance check with memory-safe reset."""
import bpy,json,sys,hashlib,gc
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks')]
import common as h,gear_kit as gk,compare_preservation as cp
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);rows=[]
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v) and len(t);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
for i in range(1):
 f=1+i*.5;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();legs=tree('Male_Peasant_Legs');props={n:tree(n) for n in ('Vanguard_Kite_Shield','Vanguard_Sword')};hits={n:len(t.overlap(legs)) for n,t in props.items()};rows.append({'frame':f,'leg_surface_hits':{n:v for n,v in hits.items() if v},'sword_shield_surface_pairs':len(props['Vanguard_Sword'].overlap(props['Vanguard_Kite_Shield']))})
r={'sha256':m['sha256'],'samples':1,'rows':rows,'scope':'Actual current pants/upper-leg mesh versus shield and sword, and sword versus shield; surface sampling, not containment or continuous collision certification.'};(HERE/'leg_contact_checks.json').write_text(json.dumps(r,indent=2)+'\n');assert all(not row['leg_surface_hits'] and not row['sword_shield_surface_pairs'] for row in rows),[row for row in rows if row['leg_surface_hits'] or row['sword_shield_surface_pairs']]
# Hash all protected authored data using the unchanged workbench snapshotter.
# Reset between files and release the large payload to avoid duplicate-scene RAM.
before=h.sha(m['source_scene']);categories={};issues={};hierarchies={};counts={}
for label,scene_path in [('candidate',m['scene']),('source',m['source_scene'])]:
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=scene_path)
 snap,unsupported=cp.snapshot('Shared_Humanoid_CC0_Rig');issues[label]=unsupported
 assert all(row['path']=='images/Render Result' and row['reason']=='unpacked_or_generated_image_pixels_not_hashed' for row in unsupported),unsupported
 categories[label]={k:cp.digest(snap[k]) for k in ('meshes','materials','rig')}
 categories[label]['authored_images']=cp.digest({n:v for n,v in snap['images'].items() if n!='Render Result'})
 hierarchies[label]=snap['object_hierarchy'];counts[label]={'meshes':len(snap['meshes']),'materials':len(snap['materials']),'authored_images':len(snap['images'])-int('Render Result' in snap['images']),'native_bones':len(snap['rig']['bones'])};del snap;gc.collect()
assert categories['source']==categories['candidate'],categories
diffs,count=cp.field_differences(hierarchies['source'],hierarchies['candidate'])
allowed=[f'/{name}/static_transforms' for name in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_Kite_Shield','Vanguard_Sword')]
assert count==len(diffs) and all(any(d['path'].startswith(prefix) for prefix in allowed) for d in diffs),diffs
assert h.sha(m['source_scene'])==before==m['source_sha256'] and h.sha(m['scene'])==m['sha256']
r={'sha256':m['sha256'],'source_sha256':before,'protected_categories_equal':True,'category_hashes':categories,'counts':counts,'allowed_action_specific_mount_and_hidden_prop_track_differences':diffs,'excluded_nonasset_buffer':'Render Result: generated scene render buffer, not an authored texture; pixels not hashed. No other unsupported asset fields accepted.','unsupported_features':issues,'source_files_unchanged':True,'full_generic_comparator_pass':False,'scope':'Exact workbench semantic hashes of all saved authored meshes, UVs, weights, materials, packed asset images and original native rig. Hierarchy differences restricted to explicit action-specific mount/hidden-track transformations. Does not validate modifiers, constraints, motion, anatomy or author approval.'};(HERE/'scoped_preservation.json').write_text(json.dumps(r,indent=2)+'\n');print('## R89 static legs clear; protected authored meshes/materials/images/native rig exact',counts,flush=True)

