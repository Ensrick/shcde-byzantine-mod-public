"""One bounded original-camera/material EEVEE view; no source save or cloth solve."""
import json
import numpy as np
import bpy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import OLD,UNIT,c,load,actor_result

m=load('_scan_original_eevee_renderer',OLD/'render_eevee.py')

def initialize(spec):
    result=actor_result(spec)
    r26=m.loaded('_scan_r26',UNIT.parent/'arm_reset_r26/guard.py')
    r28=m.loaded('_scan_r28',UNIT.parent/'carry_skirt_r28/clavicle_guard.py')
    exact=m.loaded('_scan_material_loop',UNIT/'signature_memory/rest_render_compare_v2/compare_render.py')
    collector=exact.material_collector(UNIT.parent/'skirt_restore_r29/model_signature.py')
    rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace']
    c.require(body.animation_data.action.name==result['action'],'New scan action not active')
    bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    m.RENDER_GUARDS.update(r26=r26.source_guard,r28=r28.check_clavicles,rig=rig,
        raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],
        reset=c.read('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
        profile=json.loads(rig['R28_CLAVICLE_PROFILE']),collector=collector,materials=collector(),
        source_context=m.source_context(),anchors={},
        scan_rows={float(row['frame']):row for row in result['rows']},body=body,mace=mace,
        head0=np.asarray(body.matrix_world@body.pose.bones['Head'].matrix)[:3,:3],
        grasp0=np.asarray(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix),
        anchor_scope='Actual new571 saved scan rows plus per-capture full geometry fingerprints; old G46 rest anchors are not applicable')
    m.guard_render_state()

original_guard=m.guard_render_state
def guard():
    checks=original_guard()
    g=m.RENDER_GUARDS
    if g and 'scan_rows' in g:
        phase=float(bpy.context.scene.frame_current_final)
        c.require(phase in g['scan_rows'],'Unbound actual scan phase')
        head=np.asarray(g['body'].matrix_world@g['body'].pose.bones['Head'].matrix)[:3,:3]
        delta=head@np.linalg.inv(g['head0']);yaw=float(np.degrees(np.arctan2(delta[1,0],delta[0,0])))
        c.require(abs(yaw-g['scan_rows'][phase]['head_yaw_deg'])<.001,'Actual saved head motion drift')
        grasp=np.asarray(g['mace'].matrix_world.inverted()@g['rig'].matrix_world@g['rig'].pose.bones['hand_l'].matrix)
        error=float(np.max(abs(grasp-g['grasp0'])))
        c.require(error<2e-5,'Approved paired grasp changed')
        checks.update(scan_phase=phase,actual_head_yaw_deg=yaw,actual_grasp_error=error)
    return checks

m.initialize_render_guards=initialize
m.guard_render_state=guard
if __name__=='__main__':m.main()
