"""Exact provisional G83 paired poses applied in memory; actual arrays checked."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from adapter import OLD,REPO,UNIT,c,load

text = (OLD/'render_eevee.py').read_text()
anchor = '        source_context_before = source_context()'
c.require(text.count(anchor) == 1,'Original capture setup context anchor changed')
text = text.replace(anchor,'        prepare_assigned_pose(spec)\n'+anchor)
m = load('_r41_assigned_original_renderer',OLD/'render_eevee.py',text)
original_guard = m.guard_render_state
STATE = {}


def pose_action_owner(rig,detach=False):
    data = rig.animation_data
    if data is None:
        return {'static_without_animation_data':True,'muted_nla_tracks':0}
    c.require(all(track.mute for track in data.nla_tracks),'Unmuted NLA pose ownership')
    if detach:
        data.action = None
    else:
        c.require(data.action is None,'Assigned pose rig regained an active action')
    return {'static_without_animation_data':False,'muted_nla_tracks':len(data.nla_tracks)}


def apply_pose(phase):
    c.require(float(phase) in STATE['rows'],'Unbound assigned source pose')
    row = STATE['rows'][float(phase)]
    for name,key in (('Shared_Humanoid_CC0_Rig','body'),('Lord_R26_Original_Quaternius_Arm_Rig','arms')):
        rig = bpy.data.objects[name]; values = row['pose_values'][key]
        c.require(set(values) == {p.name for p in rig.pose.bones},'Incomplete captured pose bone inventory')
        pose_action_owner(rig)
        for bone,value in values.items():
            p = rig.pose.bones[bone]
            c.require(value['mode'] != 'AXIS_ANGLE','Uncaptured axis-angle channel refused')
            p.rotation_mode = value['mode']; p.location = value['location']; p.scale = value['scale']
            p.rotation_quaternion = value['q']; p.rotation_euler = value['e']
            # Restore the captured active representation last; never normalize or refit it.
            if value['mode'] == 'QUATERNION': p.rotation_quaternion = value['q']
            else: p.rotation_euler = value['e']
    bpy.context.view_layer.update()


def prepare_assigned_pose(spec):
    c.require(not STATE,'Assigned diagnostic initialized twice')
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
    original = m.source_context()
    STATE.update(rows={float(phase):c.read(path) for phase,path in spec['assigned_checkpoints'].items()},
                 original_context=original,metadata=c.read(spec['assigned_original_metadata']))
    for name in ('Shared_Humanoid_CC0_Rig','Lord_R26_Original_Quaternius_Arm_Rig'):
        rig = bpy.data.objects[name]
        pose_action_owner(rig,detach=True)  # Disposable scene only; original action data remains untouched.
    apply_pose(0.)


def frame_set(phase):
    c.require(float(phase).is_integer(),'Only actual integer fitted poses may be inspected')
    bpy.context.scene.frame_set(int(phase)); apply_pose(phase)
    m.visible_evaluation_parity_check(); guard()


def initialize(spec):
    r26 = m.loaded('_r41_assigned_r26',UNIT.parent/'arm_reset_r26/guard.py')
    r28 = m.loaded('_r41_assigned_r28',UNIT.parent/'carry_skirt_r28/clavicle_guard.py')
    exact = m.loaded('_r41_assigned_material',UNIT/'signature_memory/rest_render_compare_v2/compare_render.py')
    collector = exact.material_collector(UNIT.parent/'skirt_restore_r29/model_signature.py')
    sys.path.insert(0,str(REPO/'art/tools')); import gear_kit as gk
    rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    m.RENDER_GUARDS.update(r26=r26.source_guard,r28=r28.check_clavicles,rig=rig,
        raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],reset=c.read(spec['reset_authority']),
        profile=json.loads(rig['R28_CLAVICLE_PROFILE']),collector=collector,materials=collector(),
        source_context=m.source_context(),anchors={},gk=gk,
        anchor_scope='Actual provisional paired-fit integer poses applied without keys/save; all13geometry surfaces+bothcompletejoint matrices checked within3um; no contact clearance')
    c.require(len([ob for ob in bpy.data.objects if ob.type == 'MESH' and not ob.hide_render]) == 41,
              'Current original41 visible mesh object IDs required; cloak absent')
    guard()


def guard():
    checks = original_guard(); g = m.RENDER_GUARDS
    if g and 'gk' in g:
        phase = float(bpy.context.scene.frame_current_final); row = STATE['rows'][phase]
        maximum = 0.; dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        with np.load(row['geometry'],allow_pickle=False) as arrays:
            for number,name in row['geometry_keys'].items():
                vertices,triangles = g['gk'].world_mesh(bpy.data.objects[name]); expected = arrays['mesh_'+number+'_world']
                c.require(vertices.shape == expected.shape and np.isfinite(vertices).all()
                          and np.array_equal(triangles,np.asarray(STATE['metadata']['raw'][name]['evaluated_triangles'])),
                          'Actual assigned geometry/topology differs:'+name)
                error = float(np.linalg.norm(vertices-expected,axis=1).max()); maximum = max(maximum,error)
        matrix_error = 0.; translation_error = 0.
        for name,expected in row['actual_joints'].items():
            rig = bpy.data.objects[name].evaluated_get(dg)
            c.require(set(expected['pose']) == {p.name for p in rig.pose.bones},'Full original evaluated joints required')
            pairs = [(np.asarray(rig.matrix_world),np.asarray(expected['world']))]
            pairs += [(np.asarray(rig.pose.bones[bone].matrix),np.asarray(value)) for bone,value in expected['pose'].items()]
            for actual,wanted in pairs:
                matrix_error = max(matrix_error,float(np.max(abs(actual-wanted))))
                translation_error = max(translation_error,float(np.linalg.norm(actual[:3,3]-wanted[:3,3])))
        c.require(maximum < 3e-6 and matrix_error < 3e-6 and translation_error < 3e-6,
                  'Actual assigned pose differs from original G83 geometry/joints3um bound')
        c.require(m.source_context()['actions'] == STATE['original_context']['actions'],'Original action data inventory changed')
        checks.update(actual_captured_pose_assigned=True,assigned_13_surface_max_error_m=maximum,
            assigned_joint_matrix_max_error=matrix_error,assigned_joint_translation_max_error_m=translation_error,
            original_action_data_count_preserved=True,provisional_stage1_bound=True)
    return checks


m.prepare_assigned_pose = prepare_assigned_pose
m.frame_set = frame_set
m.initialize_render_guards = initialize
m.guard_render_state = guard
if __name__ == '__main__': m.main()
