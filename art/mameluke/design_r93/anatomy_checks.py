"""Actual evaluated-surface and original-source predicates for this correction.

These diagnose the three reported defects. They do not certify clinical anatomy,
all animations, a whole-unit acceptance or closed-manifold mouth/neck topology.
"""
from pathlib import Path
import json, bpy, numpy as np
from mathutils import Vector
import fit
H=Path(__file__).resolve().parent
P=json.loads((H/'pose_audit/original_neck_payload.json').read_text())
A=json.loads((H/'head_audit/audit_receipt.json').read_text())

def world_vertices(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    try:
        return np.array([e.matrix_world@v.co for v in me.vertices]),sorted({i for p in me.polygons for i in p.vertices}),len(me.polygons)
    finally:e.to_mesh_clear()

def snapshot_body():
    o=bpy.data.objects[fit.TORSO];co,used,faces=world_vertices(o)
    assert len(co)==len(o.data.vertices)
    changed={v.index for v in o.data.vertices if any(o.vertex_groups[q.group].name in ['neck_01','Head'] and q.weight>0 for q in v.groups)}
    assert changed and len(changed)<len(co)//2
    return dict(co=co,used=used,neck_weighted_original_ids=sorted(changed),face_count=faces)

def evaluate(body_before,neck_fit=None,require_corrected=True):
    h=bpy.data.objects[fit.HEAD];world,used,polys=world_vertices(h)
    assert not any(m.type=='MASK' and (m.show_render or m.show_viewport) for m in h.modifiers), 'Raw/evaluated point-ID identity requires the restored unmasked head'
    raw=np.array([v.co[:] for v in h.data.vertices]);existing=P['validation']['vertex_count'];expected=np.array(P['existing_coords'])
    scalp=set(A['hidden_original_ids']);base_used={i for p in h.data.polygons[:P['validation']['face_count']] for i in p.vertices}
    complete_original=sorted(base_used&set(used));restored_scalp=sorted(scalp&set(used))
    r=bpy.data.objects[fit.SOURCE['assembly']['actor_rig']]
    n,head=r.pose.bones['neck_01'],r.pose.bones['Head']
    nd=(r.matrix_world.to_3x3()@(n.tail-n.head)).normalized();hd=(r.matrix_world.to_3x3()@(head.tail-head.head)).normalized()
    torso,body_used,body_faces=world_vertices(bpy.data.objects[fit.TORSO]);delta=torso-body_before['co']
    allowed=set(body_before['neck_weighted_original_ids']);fixed=sorted(set(body_used)-allowed)
    assert fixed
    unchanged_error=float(np.max(np.abs(delta[fixed])))
    changed_error=float(np.max(np.abs(delta[sorted(allowed)])))
    head_group=h.vertex_groups['Head'].index
    skull=[v.index for v in h.data.vertices[:existing] if any(q.group==head_group and q.weight>.8 for q in v.groups) and v.index in used]
    assert len(skull)>500
    skull_center=world[skull].mean(0);collar_center=torso[sorted(allowed&set(body_used))].mean(0)
    # The exact-source metric is more useful than extending a cut until its
    # closest vertex reaches metal: it detects R92's 65.86mm neck distortion.
    fit_ids=set(neck_fit['allowed_existing_source_vertex_ids']) if neck_fit else set()
    assert not (fit_ids&scalp), 'Collar fitting must never touch the recovered skull'
    fixed_source_ids=sorted(set(range(existing))-fit_ids)
    assert len(fixed_source_ids)>existing//2
    coordinate_error=float(np.max(np.abs(raw[fixed_source_ids]-expected[fixed_source_ids])))
    fitted_error=float(np.max(np.abs(raw[sorted(fit_ids)]-expected[sorted(fit_ids)]))) if fit_ids else 0.
    result=dict(raw_existing_source_vertex_count=existing,protected_source_bind_coordinate_error_m=coordinate_error,
        explicitly_fitted_existing_source_ids=sorted(fit_ids),protected_source_vertex_count=len(fixed_source_ids),
        permitted_lower_neck_max_bind_delta_m=fitted_error,
        original_face_bearing_count=len(base_used),retained_actual_face_bearing_count=len(complete_original),
        original_scalp_expected=len(scalp),actual_restored_scalp_count=len(restored_scalp),
        evaluated_vertices=len(world),evaluated_polygons=polys,
        active_head_masks=[m.name for m in h.modifiers if m.type=='MASK' and (m.show_render or m.show_viewport)],
        skull_semantic_original_ids=skull,skull_center_world_m=skull_center.tolist(),
        neck_weighted_collar_center_world_m=collar_center.tolist(),skull_minus_collar_world_m=(skull_center-collar_center).tolist(),
        neck_world_up_axis=list(nd),head_world_up_axis=list(hd),
        armor_raw_geometry_is_separately_guarded=True,allowed_collar_neck_weighted_original_ids=sorted(allowed),
        armor_non_neck_weighted_world_max_error_m=unchanged_error,allowed_neck_weighted_world_max_delta_m=changed_error,
        finite_actual_surfaces=bool(np.isfinite(world).all() and np.isfinite(torso).all()),
        independent_baseline_red_fixture='review_audit/baseline_preflight.json',
        coverage='Actual production-modifier static surfaces and protected source-coordinate checks. Only the labeled lower-neck transition may fit the actual collar opening. These centroids do not prove collar coverage or animation acceptance.')
    if require_corrected:
        assert coordinate_error==0 and len(restored_scalp)==158 and len(complete_original)==1582
        assert not result['active_head_masks']
        assert result['finite_actual_surfaces']
        assert abs(nd.y)<1e-5 and abs(hd.y)<1e-5
        assert unchanged_error<2e-6,('Armor outside actual neck-weighted region moved',unchanged_error)
        assert len(world)>existing and polys>P['validation']['face_count']
    return result
