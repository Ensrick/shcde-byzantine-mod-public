"""Prepare human-authored Nordwar scale donor and selected plain round shield."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/mameluke/asset_review_r1'));import preview_assets as base
rows=json.loads((R/'art/mameluke/asset_review_r2/inventory.json').read_text())
rows += json.loads((R/'art/mameluke/asset_review_r1/inventory.json').read_text())
report=[]
for key in ('H9','S2'):
 base.clear();row=dict(next(r for r in rows if r['id']==key))
 if key=='S2':
  # Default FBX image search must not walk the author's entire Downloads tree.
  row['models']=[str(HERE/'_source/S2_source.fbx')]
 prepared=HERE/'_source'/f'{key}_prepared.blend'
 if prepared.exists():
  bpy.ops.wm.open_mainfile(filepath=str(prepared));path=Path(row['models'][0]);fixes=[];missing=[]
 else:path,fixes,missing=base.load(row)
 assert not missing,missing
 frozen={o:o.matrix_world.copy() for o in bpy.data.objects}
 for o in frozen:o.animation_data_clear()
 for o,world in frozen.items():o.matrix_world=world
 meshes=[o for o in bpy.data.objects if o.type=='MESH']
 rec={'id':key,'source':str(path),'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'relinks':fixes,'meshes':[]}
 for o in meshes:
  pts=np.array([o.matrix_world@v.co for v in o.data.vertices])
  rec['meshes'].append({'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()],'matrix':list(map(list,o.matrix_world)),'materials':[m.name for m in o.data.materials],'groups':[g.name for g in o.vertex_groups]})
 base.OUT=HERE/'_work/asset_proof';base.OUT.mkdir(exist_ok=True)
 base.render_group(key,meshes,views=[('front',(0,1,.12)),('side',(1,0,.12))])
 bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
 dest=HERE/'_source'/f'{key}_prepared.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 rec['prepared']=str(dest);rec['prepared_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest();report.append(rec)
(HERE/'asset_inventory.json').write_text(json.dumps(report,indent=2));print('## donor/shield inventory',json.dumps(report),flush=True)
