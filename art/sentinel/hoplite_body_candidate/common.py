import sys,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2];ART=REPO/'art'
SOURCE=ART/'sentinel/Sentinel_Actions.blend'
DONOR=ART/'hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend'
CANDIDATE=HERE/'Sentinel_Hoplite_Body.blend'
BODY=['Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Shared_Humanoid_Rectangular_Buckle','Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Male_Peasant_Feet']
REMOVE=['Byzantine_Mail_Front_Slit_Liner','Byzantine_Mail_Gorget']
RIG='Shared_Humanoid_CC0_Rig'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ART/'hoplite/sprites'),str(ART/'hoplite/actions'),str(ART/'hoplite/gear'),str(REPO/'runtime/preview/tools'),str(ART/'sentinel/gear')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mesh_state(o):
    return {'co':[list(v.co) for v in o.data.vertices],'faces':[[list(p.vertices),p.material_index,p.use_smooth] for p in o.data.polygons], 'uv':[[list(d.uv) for d in u.data] for u in o.data.uv_layers], 'groups':[g.name for g in o.vertex_groups], 'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices], 'basis':list(map(list,o.matrix_basis)),'inverse':list(map(list,o.matrix_parent_inverse)),'bone':o.parent_bone}
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def action_digest():
    import numpy as np
    h=hashlib.sha256()
    for a in sorted(bpy.data.actions,key=lambda x:x.name):
        fc=[]
        if a.is_action_legacy:fc=list(a.fcurves)
        else:
            for layer in a.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:fc.extend(bag.fcurves)
        h.update(a.name.encode())
        for f in fc:
            h.update(json.dumps([f.data_path,f.array_index,len(f.keyframe_points)]).encode())
            for key in ['co','handle_left','handle_right']:
                vals=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(key,vals);h.update(vals.tobytes())
            h.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode())
    return h.hexdigest()
