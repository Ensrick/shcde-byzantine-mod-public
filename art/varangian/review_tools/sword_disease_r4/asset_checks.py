"""Full original-asset semantic comparison, allowing only two new cloth objects."""
import bpy,hashlib,importlib.util,json,array
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r4'
spec=importlib.util.spec_from_file_location('preserve',ROOT/'art/reference_workflow/checks/compare_preservation.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));source=ROOT/r['source_body_r7'];candidate=OUT/r['candidate']
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
before={f.relative_to(ROOT).as_posix():sha(f) for f in (source,candidate)}
assert before[source.relative_to(ROOT).as_posix()]==r['source_body_r7_sha256']
assert sha(candidate)==r['candidate_sha256']
def snapshot():
 data,unsupported=p.snapshot('Shared_Humanoid_CC0_Rig')
 covered=set()
 for name,im in data['images'].items():
  if im['packed_sha256']:continue
  image=bpy.data.images[name];file=Path(bpy.path.abspath(image.filepath,library=image.library))
  assert image.source=='FILE' and file.is_file(),('External image missing',name)
  pixels=array.array('f',image.pixels[:]);assert len(pixels)>0 and all(n>0 for n in image.size),('No decoded texture pixels',name)
  im['external_file_sha256']=sha(file);im['decoded_float_pixel_sha256']=hashlib.sha256(pixels.tobytes()).hexdigest();im['decoded_pixel_components']=len(pixels)
  covered.add('images/'+name)
 unsupported=[x for x in unsupported if not (x['path'] in covered and x['reason']=='unpacked_or_generated_image_pixels_not_hashed')]
 return data,unsupported
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);a,ua=snapshot()
prior=json.loads((ROOT/'art/varangian/review_tools/sword_celebrate_r1/asset_checks.json').read_text(encoding='utf-8'))['external_image_checks']
assert prior
for n,im in prior.items():
 assert a['images'][n]['external_file_sha256']==im['external_file_sha256'] and a['images'][n]['decoded_float_pixel_sha256']==im['decoded_float_pixel_sha256'],('Original external texture changed',n)
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);b,ub=snapshot()
added=set(b['meshes'])-set(a['meshes'])
assert added=={'Sword Disease R4 cloak | Shoulder wrap','Sword Disease R4 cloak | Back mantle'},added
for category in ('meshes','object_hierarchy'):
 for n in added:b[category].pop(n)
for n in r['original_equipment_states']: b['object_hierarchy'][n]=a['object_hierarchy'][n]
differences,count=p.field_differences(a,b)
assert isinstance(count,int) and isinstance(differences,list)
after={f.relative_to(ROOT).as_posix():sha(f) for f in (source,candidate)}
rec={'candidate_sha256':sha(candidate),'source_sha256':sha(source),'difference_count':count,'differences':differences,'source_unsupported':ua,'candidate_unsupported':ub,'permitted_added_cloth_objects':sorted(added),'original_mesh_count':len(a['meshes']),'native_bone_count':len(a['rig']['bones']),'original_material_count':len(a['materials']),'external_image_checks':{n:{k:v for k,v in im.items() if k in ('external_file_sha256','decoded_float_pixel_sha256','decoded_pixel_components','size','source')} for n,im in a['images'].items() if 'external_file_sha256' in im},'input_files_unchanged':before==after,'all_passed':count==0 and not ua and not ub and before==after,'coverage':'Original mesh topology/coordinates/UVs/weights/material bindings/shape keys, materials/images, object hierarchy and native rig rest/modes. Two unpacked textures additionally compare real file bytes and nonempty decoded pixels. Intentional action/timing/posed transforms and two new frozen cloth layers excluded. No actual deformation/contact/render certification.'}
(OUT/'asset_checks.json').write_text(json.dumps(rec,indent=2));print('ASSET_CHECKS',count,len(ua),len(ub),flush=True)
assert rec['all_passed']
print('ALL_ASSET_CHECKS_PASS',r['candidate_sha256'],flush=True)
