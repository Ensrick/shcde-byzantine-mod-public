"""Stream original asset/action fingerprints; allow only new belt-loop geometry."""
import bpy,sys,json,hashlib,importlib.util,numpy as np,gc
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from carry import LOOP,RIG
spec=importlib.util.spec_from_file_location('semantic',R/'art/reference_workflow/checks/compare_preservation.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);meshes={}
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name==LOOP:continue
        h=hashlib.sha256();m=o.data
        a=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',a);h.update(a.tobytes())
        h.update(str([(tuple(v.vertices),v.material_index,v.use_smooth) for v in m.polygons]).encode())
        h.update(str([(g.name,g.index) for g in o.vertex_groups]).encode());h.update(str([[(g.group,g.weight) for g in v.groups] for v in m.vertices]).encode())
        for u in m.uv_layers:
            a=np.empty(len(u.data)*2,dtype=np.float32);u.data.foreach_get('uv',a);h.update(a.tobytes())
        h.update(str([v.name if v else None for v in m.materials]).encode())
        if m.shape_keys:
            for k in m.shape_keys.key_blocks:
                a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get('co',a);h.update(k.name.encode());h.update(a.tobytes())
        meshes[o.name]=h.hexdigest()
    actions={}
    for action in bpy.data.actions:
        h=hashlib.sha256()
        for fc in p.action_curves(action):
            h.update(str((fc.data_path,fc.array_index,fc.extrapolation)).encode())
            h.update(str([(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points]).encode())
        actions[action.name]=h.hexdigest()
    unsupported=[];materials={m.name:digest(dict(properties=p.rna_payload(m,'material/'+m.name,unsupported,{'node_tree','animation_data','texture_paint_images','texture_paint_slots'}),nodes=p.node_tree_payload(m.node_tree,unsupported))) for m in bpy.data.materials}
    images={}
    for im in bpy.data.images:
        packed=[hashlib.sha256(bytes(v.packed_file.data)).hexdigest() for v in im.packed_files]
        if not packed and im.packed_file:packed=[hashlib.sha256(bytes(im.packed_file.data)).hexdigest()]
        images[im.name]=dict(size=list(im.size),source=im.source,color=im.colorspace_settings.name,packed=packed)
        if not packed:unsupported.append(dict(image=im.name,reason='unpacked/generated pixels not hashed'))
    rig=bpy.data.objects[RIG];rest={b.name:dict(parent=b.parent.name if b.parent else None,matrix=[list(v) for v in b.matrix_local],length=b.length) for b in rig.data.bones}
    return dict(meshes=meshes,actions=actions,materials=materials,images=images,rest=rest),unsupported
x=json.loads((S/'manifest.json').read_text());a,au=capture(SOURCE);b,bu=capture(x['candidate']);differences={n:[k for k in set(a[n])|set(b[n]) if a[n].get(k)!=b[n].get(k)] for n in a}
record('asset_checks.json',dict(candidate_sha256=x['candidate_sha256'],source_sha256=SOURCE_SHA,differences=differences,counts={n:len(v) for n,v in a.items()},source_unsupported=au,candidate_unsupported=bu,passed=all(not v for v in differences.values()),limits='Excludes only edited loop mesh; all other coordinates/UVs/weights/shapes/material bindings, native curve keys, material graphs, packed images and rest rig compared. Does not certify modifiers/arbitrary attributes or unhandled image pixels.'))
assert all(not v for v in differences.values()),differences
print('ORIGINAL_BODY_ASSETS_CURVES_UNCHANGED',flush=True)
