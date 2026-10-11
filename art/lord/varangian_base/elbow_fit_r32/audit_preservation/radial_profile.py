"""Frozen source-derived new-patch radial prescription, no Blender imports.

The numerical recipe deliberately uses raw source co and frozen rig-rest chain
heads directly. It does not normalize/alter the source binding or skeleton.
Source local binding is nearly identity; those exact binding floats stay held.
"""
import numpy as np
from elbow_guard import SOURCE_SHA, exact, require

PROFILE = {
    'mode': 'R32_NEW_PATCH_RAW_SOURCE_CO_REST_HEAD_CHAIN_RADIAL_V1',
    'source_sha256': SOURCE_SHA,
    'baseline_receipt_sha256': 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5',
    'source_object': 'Lord_R26_Original_Quaternius_Arms',
    'source_rig': 'Lord_R26_Original_Quaternius_Arm_Rig',
    'radial_factor': 0.72,
    'coordinates': 'Raw original source mesh co and source rig-rest head_local arrays; numerical recipe uses these arrays directly, no implicit binding/world transform',
    'endpoints': 'S=upperarm head_local; E=lowerarm head_local; W=hand head_local',
    'branch': 'dot(q-E,normalize(W-E))<0 means upper; zero or positive means lower',
    'center': 'A+dot(q-A,normalize(B-A))*normalize(B-A); projection is never clamped',
    'prescription': 'center+0.72*(q-center)',
    'precision': 'float64 arithmetic from frozen JSON; one final float32 coordinate cast',
    'axis_protection': 'Original source rig/rest/action/control/bind fields remain exact; radial-only new geometry, no axial scale or source-body edit'
}


def validate_profile(profile, baseline):
    require(exact(profile, PROFILE), 'Changed radial factor/source/branch/projection/precision profile')
    require(baseline['receipt_sha256'] == PROFILE['baseline_receipt_sha256']
            and baseline['capture']['source_sha256'] == SOURCE_SHA,
            'Radial prescription requires independently frozen R31 authority')
    return profile


def derive(row, baseline, profile):
    validate_profile(profile, baseline)
    source = baseline['capture']['objects'][PROFILE['source_object']]['state']
    ids = row['source_vertex_ids']
    require(ids and all(type(i) is int and 0 <= i < len(source['co']) for i in ids), 'Invalid radial source IDs')
    side = row['mesh_name'].removesuffix('_Mesh')[-1]
    require(side in {'l', 'r'}, 'Unknown source-arm patch side')
    bones = baseline['rig_rest'][PROFILE['source_rig']]['bones']
    names = ['upperarm_' + side, 'lowerarm_' + side, 'hand_' + side]
    rest_heads = [bones[n]['head_local'] for n in names]
    source_heads = baseline['capture']['rest_heads_local'][['l', 'r'].index(side)]
    require(exact(rest_heads, source_heads), 'Independent source rest-head captures differ')
    S, E, W = np.asarray(rest_heads, dtype=np.float64)
    upper_axis, lower_axis = E-S, W-E
    upper_length, lower_length = float(np.linalg.norm(upper_axis)), float(np.linalg.norm(lower_axis))
    require(upper_length > 1e-6 and lower_length > 1e-6, 'Empty source chain axis')
    upper_axis, lower_axis = upper_axis/upper_length, lower_axis/lower_length
    q = np.asarray([source['co'][i] for i in ids], dtype=np.float64)
    upper = ((q-E) @ lower_axis) < 0
    axes = np.where(upper[:, None], upper_axis, lower_axis)
    anchors = np.where(upper[:, None], S, E)
    axial = np.sum((q-anchors)*axes, axis=1)
    centers = anchors + axial[:, None]*axes
    prescribed64 = centers + profile['radial_factor']*(q-centers)
    prescribed32 = prescribed64.astype(np.float32)
    # Cast precision is reported separately; the source bones and axis lengths
    # themselves are protected by complete exact rest/native checks.
    axial_error = np.abs(np.sum((prescribed32.astype(np.float64)-anchors)*axes, axis=1)-axial)
    require(float(axial_error.max()) <= 1e-6, 'Radial float32 prescription changed axial projection beyond inherited bound')
    return {'source_co': q.tolist(), 'expected_co': prescribed32.tolist(),
            'branches': ['upper' if flag else 'lower' for flag in upper],
            'axes': axes.tolist(), 'centers': centers.tolist(), 'axial': axial.tolist(),
            'rest_heads': rest_heads, 'radial_factor': profile['radial_factor'],
            'rest_shoulder': rest_heads[0], 'rest_elbow': rest_heads[1], 'rest_wrist': rest_heads[2],
            'part_by_vertex': [0 if flag else 1 for flag in upper],
            'centerline_by_vertex': centers.tolist(), 'axis_by_vertex': axes.tolist(),
            'axial_coordinate_by_vertex': axial.tolist(),
            'maximum_displacement_m': float(np.linalg.norm(prescribed32.astype(np.float64)-q, axis=1).max()),
            'max_float32_axial_projection_error_m': float(axial_error.max()),
            'source_chain_lengths_m': [upper_length, lower_length]}
