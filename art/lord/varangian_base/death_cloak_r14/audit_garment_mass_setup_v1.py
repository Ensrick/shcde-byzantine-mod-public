"""Saved baseline/candidate regression for the single mass-setting change."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
candidate=Path(bpy.data.filepath);folder=candidate.parent
baseline=folder.parent/'single_outward_v2/Lord_Death_Unified_NATIVE_SETUP.blend'
def properties(rna):
    result={}
    for p in rna.bl_rna.properties:
        if p.identifier=='rna_type' or p.is_readonly:continue
        value=getattr(rna,p.identifier)
        if p.type in ['BOOLEAN','INT','FLOAT','STRING','ENUM']:
            result[p.identifier]=list(value) if p.is_array else value
        elif p.type=='POINTER':result[p.identifier]=value.name if value is not None and hasattr(value,'name') else None
    return result
def snapshot():
    cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
    targets=np.array([[tuple(p.co) for p in key.data] for key in cloth.data.shape_keys.key_blocks],dtype=np.float32)
    colliders={o.name:properties(o.collision) for o in cl.collision_settings.collection.objects if any(m.type=='COLLISION' for m in o.modifiers)}
    return dict(settings=properties(cl.settings),contact=properties(cl.collision_settings),effectors=properties(cl.settings.effector_weights),
                colliders=colliders,targets_sha256=hashlib.sha256(targets.tobytes()).hexdigest(),
                rest_rig=hashlib.sha256(json.dumps([(b.name,list(b.matrix_local),b.parent.name if b.parent else None) for b in bpy.data.objects['Shared_Humanoid_CC0_Rig'].data.bones],default=list).encode()).hexdigest())
B=snapshot();bpy.ops.wm.open_mainfile(filepath=str(baseline));A=snapshot()
differences={key:[name for name in set(A[key])|set(B[key]) if A[key].get(name)!=B[key].get(name)] for key in ['settings','contact','effectors','colliders']}
assert differences==dict(settings=['mass'],contact=[],effectors=[],colliders=[]),differences
assert A['targets_sha256']==B['targets_sha256'] and A['rest_rig']==B['rest_rig']
assert abs(A['settings']['mass']-.05)<1e-8 and abs(B['settings']['mass']-.001)<1e-9
receipt=dict(baseline_setup_sha256=hashlib.sha256(baseline.read_bytes()).hexdigest(),candidate_setup_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
    actual_setting_differences=differences,target_mesh_keys_exact=True,rest_rig_exact=True,
    baseline_vertex_mass_kg=A['settings']['mass'],candidate_vertex_mass_kg=B['settings']['mass'],pass_setup=True,
    scope='Reopened real baseline and candidate native settings, effector weights, all active private collider properties, complete target shape-key arrays and rest rig. Only mass changes. Does not establish cloth/body/visual acceptance.')
(folder/'mass_setup_audit.json').write_text(json.dumps(receipt,indent=2));print('## Saved mass-only setup verified',flush=True)
