"""Scoped static-edit guards; visual anatomy acceptance remains separate."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
import fit
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
g=fit.g
json_copy=lambda v:json.loads(json.dumps(v))
EDITED={fit.HEAD,fit.HELMET,fit.WRAP}

def invariant_mesh(o):
    me=o.data
    return g.digest(dict(edges=[list(e.vertices) for e in me.edges],
        faces=[list(p.vertices) for p in me.polygons],
        material_indices=[p.material_index for p in me.polygons],
        uvs={u.name:[list(v.uv) for v in u.data] for u in me.uv_layers},
        groups=[q.name for q in o.vertex_groups],
        weights=[[[q.group,q.weight] for q in v.groups] for v in me.vertices],
        custom_normal=[list(v.value) for v in me.attributes['custom_normal'].data] if 'custom_normal' in me.attributes else None))

def pose(r):return {q.name:[list(z) for z in q.matrix_basis] for q in r.pose.bones}

def snapshot():
    s=bpy.context.scene
    return dict(geometry={o.name:g.geo(o) for o in s.objects if o.type=='MESH'},
        invariant_kit={n:invariant_mesh(bpy.data.objects[n]) for n in [fit.HELMET,fit.WRAP]},
        head_final_topology_uv_skin_packed_normals=invariant_mesh(bpy.data.objects[fit.HEAD]),
        states=json_copy({o.name:c.state(o) for o in s.objects}),
        poses={o.name:pose(o) for o in s.objects if o.type=='ARMATURE'},
        rest={o.name:g.rest(o) for o in s.objects if o.type=='ARMATURE'},
        rig_world={o.name:[list(z) for z in o.matrix_world] for o in s.objects if o.type=='ARMATURE'},
        actions=g.actions(),materials={m.name:c.material_hash(m) for m in bpy.data.materials},
        packed_images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file})

def check_scope(before):
    after=snapshot()
    assert set(before['geometry'])==set(after['geometry']), 'Unexpected mesh object addition/removal'
    fixed=set(before['geometry'])-EDITED
    assert len(fixed)>100
    for n in fixed:assert before['geometry'][n]==after['geometry'][n],n
    assert before['invariant_kit']==after['invariant_kit'], 'Helmet/wrap topology, UVs, weights or packed normals changed'
    assert before['rest']==after['rest'] and before['rig_world']==after['rig_world']
    actor=fit.SOURCE['assembly']['actor_rig']
    for n,pp in before['poses'].items():
        for b,mat in pp.items():
            if n==actor and b in ['neck_01','Head']:continue
            assert mat==after['poses'][n][b],(n,b,'Unscoped joint edit')
    assert before['actions']==after['actions'], 'Original action bank changed'
    assert before['materials']==after['materials'], 'Material graph/color drift'
    assert before['packed_images']==after['packed_images'], 'Packed texture bytes drift'
    expected=json_copy(before['states'])
    # This historically destructive mask remains named for incident evidence,
    # but cannot remove any actual skull surface in the replacement native.
    for m in expected[fit.HEAD]['modifiers']:
        if m[0]=='Hide_scalp_covered_by_helmet_R26':m[2]=False;m[3]=False
    assert expected==after['states'], 'Unscoped mount, visibility, material binding or modifier edit'
    return after,dict(unchanged_other_meshes=len(fixed),original_mesh_count=len(before['geometry']),
        helmet_wrap_topology_uv_weights_packed_normals_exact=True,
        original_rest_rigs_and_world_transforms_exact=len(before['rest']),
        original_joint_basis_exact_except_native_neck_and_head=True,
        original_actions_exact=len(before['actions']),original_material_graphs_exact=len(before['materials']),
        original_packed_images_exact=len(before['packed_images']),
        original_attachment_states_exact_except_disabled_scalp_mask=len(before['states']))

def check_reopened(expected):
    actual=snapshot()
    for key in expected:assert expected[key]==actual[key],('Saved/reopened preservation',key)
    return True
