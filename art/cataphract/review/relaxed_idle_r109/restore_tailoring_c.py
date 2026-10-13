"""Restore the preserved physical pattern instead of folded display springs."""
from pathlib import Path
import bpy, sys, json, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native import *

mode='head_turn';reference=read(W/f'{mode}_protected.json')['source']
p=R/reference['scene'];assert sha(p)==reference['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
source=bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1']
pattern=source.data.shape_keys.key_blocks['Tailored_flat_rest_pattern']
q=np.array([list(v.co) for v in pattern.data]);assert q.shape==(285,3)
edges=np.array([list(e.vertices) for e in source.data.edges])
uv={x.name:[list(v.uv) for v in x.data] for x in source.data.uv_layers}
expected=c.digest(q.tolist())
old=read(H/'head_turn_setup_receipt_B.json');p=R/old['setup'];assert sha(p)==old['setup_sha256']
dest=W/'head_turn_Native_Setup_C.blend';assert not dest.exists()
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
cape=bpy.data.objects['R109_Current_Idle_Cloth'];cloth=next(m for m in cape.modifiers if m.type=='CLOTH')
assert cloth.settings.rest_shape_key is None,'Baseline RED must reproduce missing pattern'
assert uv=={x.name:[list(v.uv) for v in x.data] for x in cape.data.uv_layers}
assert np.array_equal(edges,np.array([list(e.vertices) for e in cape.data.edges]))
folded=raw(cape)
flat=cape.shape_key_add(name='R109C_Original_Tailored_Flat_Rest_Pattern')
flat.data.foreach_set('co',q.astype(np.float32).ravel());flat.value=0
cloth.settings.rest_shape_key=flat
assert c.digest([list(v.co) for v in flat.data])==expected
a=np.linalg.norm(q[edges[:,0]]-q[edges[:,1]],axis=1)
b=np.linalg.norm(folded[edges[:,0]]-folded[edges[:,1]],axis=1)
assert np.all(a>1e-5)
guard={'baseline_rest_pattern':None,'baseline_result':'RED: native selected no physical tailoring pattern',
       'candidate_rest_pattern':flat.name,'candidate_result':'GREEN: exact preserved R97 physical pattern selected',
       'pattern_sha256':expected,'matched_pattern_vertices':285,'matched_original_edges':len(edges),
       'display_to_pattern_edge_ratio_min_max':[float((b/a).min()),float((b/a).max())],
       'pattern_height_m':float(np.ptp(q[:,2])),
       'scope':'Rest-length setup only; this is not successful physics, motion or contact evidence.'}
(H/'tailoring_regression.json').write_text(json.dumps(guard,indent=2)+'\n',encoding='utf8')
retain();bpy.context.preferences.filepaths.save_version=0;s.frame_set(1);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
rec=dict(old);rec.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='C',
    physical_pattern_sha256=expected,
    cloth_solver='Blender4.4 native Cloth with exact preserved flat tailoring rest pattern. Otherwise probe B settings/input/colliders unchanged. No post-bake output fitting.')
(H/'head_turn_setup_receipt_C.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')
print('## R109 physical flat tailoring restored and edge/topology regression pass',flush=True)
