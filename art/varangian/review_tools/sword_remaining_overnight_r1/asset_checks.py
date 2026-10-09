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
  assert n in b[section],('Lost source asset',section,n)
  diff,count=p.field_differences(v,b[section][n]);assert not count,(section,n,diff[:5])
assert ai==bi,('Decoded source texture pixels changed',ai,bi)
diff,count=p.field_differences(a['rig'],b['rig']);assert not count,('Original rig rest/modes changed',diff[:5])
report['original_native_bone_count']=len(a['rig']['bones'])
report['passed']=True;report['source_snapshot_unsupported']=au;report['candidate_snapshot_unsupported']=bu
record('asset_checks.json',report);print('ORIGINAL_ASSETS_PRESERVED',len(a['meshes']),len(a['materials']),len(ai),flush=True)
