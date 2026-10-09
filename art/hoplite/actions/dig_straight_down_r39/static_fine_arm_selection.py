"""Bounded cold static selection on one unchanged target and physical policy.

This supplements the released solver's 5-degree cold sampling. It neither
changes a guard nor applies a pose; the released transactional apply is final.
"""
import math
from mathutils import Matrix, Vector
from native_both_arm_solver import ArmFitError, wrist_decomp


def select_static_fine(solver, side, Mh, guide, step_deg=.25):
    if step_deg != .25:
        raise ValueError('This probe seals a 0.25-degree static sampling step')
    solver._verify()
    if side in solver._committed_rows:
        raise ArmFitError('Cold fine selector cannot reseed a committed side')
    Mh, guide = Matrix(Mh), Vector(guide)
    S, Wr = solver._shoulder(side), Mh.translation
    C, radius, axis = solver._circle(side, S, Wr)
    v = guide-C
    v -= axis*v.dot(axis)
    if v.length < 1e-8:
        v = axis.cross(Vector((0,0,1)))
    if v.length < 1e-8:
        v = axis.cross(Vector((1,0,0)))
    v.normalize(); w = axis.cross(v).normalized()
    shaft = (Mh.to_3x3() @ solver.grip_rel_inv[side].col[2].xyz).normalized()
    P = solver.guard.policy
    cap_rows = [('supination','forearm_supination_abs_deg',True),
                ('wrist_ellipse','wrist_ellipse_max',False),
                ('native_lowerarm_axial_deg','native_lowerarm_axial_abs_deg',True),
                ('native_hand_axial_deg','native_hand_axial_abs_deg',True),
                ('native_split_twist_sum_deg','native_split_twist_sum_abs_deg',True),
                ('native_split_twist_difference_deg','native_split_twist_difference_abs_deg',True),
                ('humerus_elevation_from_torso_down_deg','humerus_elevation_from_torso_down_max_deg',False),
                ('humerus_neutral_transported_roll_deg','humerus_neutral_transported_roll_abs_deg',True),
                ('clavicle_elevation_excursion_from_native_rest_deg','clavicle_elevation_excursion_from_native_rest_abs_deg',True),
                ('clavicle_protraction_excursion_from_native_rest_deg','clavicle_protraction_excursion_from_native_rest_abs_deg',True),
                ('clavicle_source_relative_rotation_deg','clavicle_source_relative_rotation_max_deg',False)]
    report = {'step_deg':step_deg,'sample_count':1440,'valid_count':0,
              'selection_only':True,'policy_sha256':solver.guard.policy_receipt()['policy_sha256'],
              'rejections':{},'minimum_normalized_violation':None}
    best = None; prior = solver._active_target
    solver._active_target = (Mh,None)
    try:
        for i in range(1440):
            phi=i*step_deg
            E=C+radius*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
            dc=wrist_decomp(side,S,E,Wr,Mh.to_3x3(),solver.axes[side],shaft)
            if dc is None:
                report['rejections']['singular_wrist']=report['rejections'].get('singular_wrist',0)+1
                continue
            pred=solver._predict(side,S,E,Mh)
            native_reasons,metrics=solver._physical(side,S,E,Mh,pred)
            reasons=[]; violations={}
            for n in ('supination','extension','deviation_radial'):
                lo,hi=solver.bounds[side][n]
                violation=max(0,lo-dc[n],dc[n]-hi)/max(abs(lo),abs(hi))
                violations['pre_'+n]=violation
                if violation>0:reasons.append('pre_'+n)
            if dc['thumb_to_blade']<.2:
                reasons.append('thumb_direction')
                violations['thumb_direction']=(.2-dc['thumb_to_blade'])/.2
            for n,cap,absolute in cap_rows:
                value=abs(metrics[n]) if absolute else metrics[n]
                tol=P['ellipse_numeric_tolerance'] if n=='wrist_ellipse' else P['angle_numeric_tolerance_deg']
                violations[n]=max(0,value-P[cap]-tol)/P[cap]
            reasons += ['native_'+r for r in native_reasons]
            normalized=max(violations.values())
            if report['minimum_normalized_violation'] is None or normalized<report['minimum_normalized_violation']['value']:
                report['minimum_normalized_violation']={'value':normalized,'phi_deg':phi,'E':list(E),
                    'native_metrics':metrics,'violations':violations,'reasons':reasons}
            if not reasons:
                distances,extra,reason=solver._clearance_row(side,S,E,Wr)
                if reason:reasons.append(reason)
            if reasons:
                for reason in set(reasons):report['rejections'][reason]=report['rejections'].get(reason,0)+1
                continue
            report['valid_count']+=1
            cost=(E-guide).length_squared
            if best is None or cost<best[0]:best=(cost,E.copy(),phi,metrics)
        if best is None:return None,None,report
        _,E,phi,metrics=best
        row=solver._record(side,Mh,E,None,{'static_fine_selection':True,'static_fine_phi_deg':phi,
            'candidate_count':1440,'elbow_guide':list(guide),'native_physical':metrics})
        report['selected_phi_deg']=phi;report['selected_E']=list(E);report['selected_metrics']=metrics
        return E,row,report
    finally:
        solver._active_target=prior
