"""Preserve original mesh topology/bind attributes, material graphs and decoded images."""
import bpy,sys,json,importlib.util,array,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
spec=importlib.util.spec_from_file_location('preserve',ROOT/'art/reference_workflow/checks/compare_preservation.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
r=json.loads((OUT/'manifest.json').read_text());assert sha(r['source'])==r['source_sha256'] and sha(OUT/r['candidate'])==r['candidate_sha256']
def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
 data,unsupported=p.snapshot('Shared_Humanoid_CC0_Rig')
 data['native_actions']={a.name:[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves] for a in bpy.data.actions} if ACTION!='climb' else {}
 decoded={}
 for n,im in bpy.data.images.items():
  if im.source!='FILE':continue
  pixels=array.array('f',im.pixels[:]);assert pixels and all(x>0 for x in im.size),('Missing actual decoded pixels',n)
  decoded[n]=dict(size=list(im.size),sha256=hashlib.sha256(pixels.tobytes()).hexdigest())
 return data,decoded,unsupported
a,ai,au=snapshot(r['source']);b,bi,bu=snapshot(OUT/r['candidate'])
report={'candidate_sha256':r['candidate_sha256'],'original_mesh_names':list(a['meshes']),'original_material_names':list(a['materials']),'original_image_names':list(ai),'differences':{},'limits':'Original snapshot geometry/skin attributes, material graph/settings and actual decoded file images. Object transforms/visibility intentionally differ for the new climb props/cloth. Numerical asset comparison is not visual acceptance.'}
for section in ('meshes','materials'):
 for n,v in a[section].items():
  if section=='meshes' and n.startswith('Overnight melee'):continue  # Intentional melee-only blood removal
  if section=='materials' and n.startswith('Overnight melee') and n not in b[section]:continue
  assert n in b[section],('Lost source asset',section,n)
  diff,count=p.field_differences(v,b[section][n]);assert not count,(section,n,diff[:5])
assert ai==bi,('Decoded source texture pixels changed',ai,bi)
diff,count=p.field_differences(a['rig'],b['rig']);assert not count,('Original rig rest/modes changed',diff[:5])
removed_blood_actions=[]
for n,curves in a['native_actions'].items():
 if n.startswith('OVERLAY Overnight melee') and n not in b['native_actions']:
  removed_blood_actions.append(n);continue
 assert b['native_actions'].get(n)==curves,('Original approved action curves changed',n)
report['original_complete_action_curves_preserved']=len(a['native_actions'])-len(removed_blood_actions)
report['intentional_removed_melee_blood_actions']=removed_blood_actions
report['original_native_bone_count']=len(a['rig']['bones'])
report['intentional_removed_source_objects']=[n for n in a['meshes'] if n.startswith('Overnight melee')];report['passed']=True;report['source_snapshot_unsupported']=au;report['candidate_snapshot_unsupported']=bu
assert sha(OLD)==OLD_SHA
bpy.ops.wm.open_mainfile(filepath=str(OLD),load_ui=False)
original_arrow={n:{'vertices':[list(v.co) for v in bpy.data.objects[n].data.vertices],'faces':[list(p.vertices) for p in bpy.data.objects[n].data.polygons],'material_count':len(bpy.data.objects[n].data.materials)} for n in ('Overnight arrow shaft','Overnight arrow fletching')}
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
candidate_arrow={n:{'vertices':[list(v.co) for v in bpy.data.objects[n].data.vertices],'faces':[list(p.vertices) for p in bpy.data.objects[n].data.polygons],'material_count':len(bpy.data.objects[n].data.materials)} for n in original_arrow}
expected_arrow=json.loads(json.dumps(original_arrow))
if int(REV[1:])>=5:
 for v in expected_arrow['Overnight arrow shaft']['vertices']:v[2]=min(.26,v[2])
 for v in expected_arrow['Overnight arrow shaft']['vertices']:v[2]=array.array('f',[v[2]])[0]
assert expected_arrow==candidate_arrow,'Arrow geometry changed beyond declared nock-end trim'
report['original_arrow_geometry_preserved']=int(REV[1:])<5;report['original_arrow_source_sha256']=OLD_SHA
report['arrow_geometry_change']='Original shaft vertices/topology/radius and all fletching unchanged except nock-end Z capped at0.26m (15mm trim)' if int(REV[1:])>=5 else 'none'
record('asset_checks.json',report);print('ORIGINAL_ASSETS_PRESERVED',len(a['meshes']),len(a['materials']),len(ai),flush=True)
