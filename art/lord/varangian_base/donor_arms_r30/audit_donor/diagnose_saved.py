"""Diagnose failed preservation comparison from independent fresh native inputs."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(repo/'art/lord/varangian_base/skirt_restore_r29'))
from model_signature import signature
inputs={'original':Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend'),'candidate':Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_donor/arm_v1/Lord_R30_Donor_Arms_Prototype.blend')}
data={};states={}
for key,p in inputs.items():
 bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
 data[key]=signature();states[key]={}
 for o in bpy.data.objects:
  if o.type=='MESH' and o.data.shape_keys:
   states[key][o.name]=dict(raw=np.array([v.co[:] for v in o.data.vertices]),basis=np.array([v.co[:] for v in o.data.shape_keys.key_blocks[0].data]),values=[(k.name,k.value) for k in o.data.shape_keys.key_blocks])
 print('## Fresh saved diagnosis captured',key,flush=True)
report={}
for category,old in data['original'].items():
 for name,row in old.items():
  new=data['candidate'][category].get(name)
  if row!=new:
   fields=[k for k in row if row[k]!=new.get(k)] if isinstance(row,dict) and new else []
   d=dict(fields=fields)
   if category=='meshes' and name in states['original']:
    a,b=states['original'][name],states['candidate'][name];d.update(raw_delta_max_m=float(np.abs(a['raw']-b['raw']).max()),basis_delta_max_m=float(np.abs(a['basis']-b['basis']).max()),shape_values_identical=a['values']==b['values'],original_raw_to_basis_max_m=float(np.abs(a['raw']-a['basis']).max()),candidate_raw_to_basis_max_m=float(np.abs(b['raw']-b['basis']).max()))
   report.setdefault(category,{})[name]=d
(out/'diagnosis.json').write_text(json.dumps(report,indent=2));(out/'fresh_original_signature.json').write_text(json.dumps(data['original'],indent=2));print('## Saved diagnosis',json.dumps(report),flush=True)
