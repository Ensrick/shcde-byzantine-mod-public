"""Pinned previous native collector, precise per-slot material-only exception."""
import copy,hashlib,json,sys
from pathlib import Path
OWN=Path(__file__).resolve().parent
REPO=OWN.parents[3]
OLD=REPO/'art/lord/varangian_base/purple_r33'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(OLD/'native_check.py')=='1ad3c1debc7dbeee562bd4364ab548f2625c8995ae332ca71ae5d3d914b17612'
sys.path.insert(0,str(OLD))
import native_check as prior
bpy=prior.bpy;state=prior.state;motion=prior.motion;signature=prior.signature;digest=prior.digest;write=prior.write
SOURCE=Path('C:/CodexArtBackups/lord-varangian/purple_r33/candidate/Lord_R33_Purple_Cloth.blend')
SOURCE_SHA='2602e2088f25c5c585d3ddd71059f4e7004cc5d5b757a3c8af5076e3ddbe1d5f'
def protect(old,new,plan):
    normalized=copy.deepcopy(new)
    for name,row in plan['objects'].items():
        assert old['slots'][name]==row['source_slots'],('source slots',name)
        assert new['slots'][name]==row['candidate_slots'],('candidate slots',name)
        normalized['slots'][name]=old['slots'][name]
    for name in plan['new_materials']:
        for scope in ('materials',):assert name in normalized[scope];del normalized[scope][name]
        assert name in normalized['signature']['materials'];del normalized['signature']['materials'][name]
        assert name in normalized['supplement']['material_image_bindings'];del normalized['supplement']['material_image_bindings'][name]
    assert digest(old)==digest(normalized),'Protected native geometry/material/rig/bind/action fields changed'
    return {'protected_native_fields':'EXACT excluding declared OBJECT slot and new shader only','new_materials':plan['new_materials']}
