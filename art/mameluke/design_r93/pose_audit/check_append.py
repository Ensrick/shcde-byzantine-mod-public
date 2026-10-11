"""Exercise the authored-face append on reopened rejected baseline, no native saves."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H)];import append_authored_neck as a
S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());rows=[]
for floor in [1.50,1.49,1.47]:
 bpy.ops.wm.open_mainfile(filepath=S['scene']);h=bpy.data.objects['CC0_Head_Only']
 for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):h.data.vertices[i].co=p
 h.data.update();bpy.context.view_layer.update();row=a.apply(h,floor);rows.append(row);print('## append exercise',json.dumps(row),flush=True)
 e=h.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();co=np.array([v.co[:] for v in m.vertices]);assert np.isfinite(co).all();row['evaluated_vertices']=len(m.vertices);row['evaluated_polygons']=len(m.polygons);e.to_mesh_clear()
assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['scene_sha256'];O=H/'append_exercise_anatomical_encoded_normals_v6.json';assert not O.exists();O.write_text(json.dumps(dict(rows=rows,source_native_unchanged=True,scope='In-memory central-neck append only. Numeric preservation evidence, no fit/motion acceptance. Stale scalpMask remainsenabled, so addedfaces arehidden inthischeck; separatelabeledsourceproof usescompletegeometry.'),indent=2))
