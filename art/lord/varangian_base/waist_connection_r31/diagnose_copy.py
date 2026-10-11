"""Reproduce metadata-only clone failure without fitting or saving a scene."""
import bpy,sys,json,hashlib
from pathlib import Path
own=Path(__file__).parent;sys.path.insert(0,str(own/'audit_preservation'))
from scoped_guard import supplemental_metadata
source=Path(bpy.data.filepath)
assert hashlib.sha256(source.read_bytes()).hexdigest()=='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
before=supplemental_metadata();owners={}
for n in names:
    o=bpy.data.objects[n]
    owners[n]=[x.name for x in bpy.data.objects if x.type=='MESH' and x.data==o.data]
    assert owners[n]==[n]
    o.data=o.data.copy()
after=supplemental_metadata()
added=sorted(set(after['surface_layout'])-set(before['surface_layout']))
assert len(added)==4
assert all(after['surface_layout'][n]==row for n,row in before['surface_layout'].items())
for k in ['shape_key_state','material_image_bindings']:assert before[k]==after[k]
(out/'diagnosis.json').write_text(json.dumps(dict(status='REPRODUCED: four new mesh layouts from unnecessary datablock copies; no shape/image change',
  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),added_layouts=added,
  protected_original_layouts=len(before['surface_layout']),single_object_owners=owners,
  prevention='Fit only weights in place after proving single object ownership; keep full layout guard unchanged.',
  native_saved=False),indent=2))
print('## R31 clone failure reproduced',added,flush=True)
