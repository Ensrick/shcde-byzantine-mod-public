"""Independent frozen-output and complete sampled motion checks for R87."""
import json,hashlib
from pathlib import Path
from PIL import Image
OUT=Path(__file__).resolve().parents[2]/'review/riding_front_left_r87'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text());assert r['checks_pass'] and not r['installed']
    for p,h in r['source_hashes'].items():assert sha(Path(p))==h,p
    assert len(r['checks'])==165 and len(r['frames'])==240 and r['native_fps']==30 and r['native_output_count']==120
    assert r['shot_seconds']==3.6 and r['horse_cycle_seconds']==.8 and r['duration_seconds']==4.0
    for p,h in r['frames'].items():
        assert sha(OUT/p)==h,p
        with Image.open(OUT/p) as im:assert im.mode=='RGBA' and im.size==(672,672) and im.getchannel('A').getbbox() is not None
    for x in r['checks']:
        assert not x['failures'],(x['horse_offset_s'],x['index'])
        assert x['seat']['evaluated_world_position_error_mm']<.1 and x['seat']['evaluated_world_rotation_error_deg']<.01
        for k in ('original_fist_error_m','lower_body_error','upper_transport_error','limb_length_error_m'):assert x[k]<5e-6
        assert x['hand_target_error']<5e-6 and x['finger_local_error']<5e-6 and x['turn_lower_error']<5e-6
        assert 0<=x['torso_yaw_deg']<=45.00001 and x['common_reach_correction_m']<=.06
        assert x['extra_aim_deg']==0 and x['common_reach_correction_m']==0
        assert max(x['wrist_bend_deg'].values())<=35 and abs(x['forearm']['forearm_axial_roll_deg'])<=85 and abs(x['forearm']['physical_wrist']['twist_deg'])<=70
        assert abs(x['bow']['string_error_m'])<3e-6 and x['bow']['centreline_length_error_m']<3e-6 and x['bow']['grip_vertex_error_m']==0
        assert x['forearm']['elbow_hinge_error_deg']<.1 and x['forearm']['forearm_off_axis_swing_deg']<.1
        if x['horse_offset_s']==0:assert max(x['step_deg'].values(),default=0)<=22
        for side in 'lr':
            e=x['elbow_contacts'][side];assert e['elbow_triangles']>20 and e['torso_triangles']>100 and e['torso_hull_planes']>20
            assert e['elbow_torso_pairs']==0 and e['elbow_capsule_clearance_m']>=0
        assert x['shield_contacts']['bow']==0 and x['shield_contacts']['string']==0 and x['shield_contacts']['arrow']==0 and x['shield_contacts']['horse']==0
        if .82<=x['time_s']<=3.0:assert x['shield_contacts']['torso']==0
    baseline_path=OUT.parent/'riding_shot_r80/pose_probe.json'
    baseline={(x['horse_offset_s'],x['index']):x for x in json.loads(baseline_path.read_text(encoding='utf-8'))}
    for x in r['checks']:
        previous=baseline[x['horse_offset_s'],x['index']]
        assert x['shield_contacts']['torso']<=previous['shield_contacts']['torso'],'New shield/torso crossing exceeds inherited fitting observations'
    media=json.loads((OUT/'media_receipt.json').read_text());assert media['source_receipt_sha256']==sha(receipt) and not media['bitmap_interpolation']
    for p,h in media['media_sha256'].items():assert sha(OUT/p)==h
    assert media['video_decode_verified'] and media['video_frames']==360 and media['gif_duration_ms']==4000
    loop=json.loads((OUT/'loop_probe.json').read_text())
    for p,h in loop['source_hashes'].items():assert sha(Path(p))==h
    assert len(loop['checks'])==5 and not any(x['failures'] for x in loop['checks'])
    assert max(loop['loop_pose_error'],loop['loop_horse_error'],loop['loop_weapon_error'])<5e-6 and loop['max_near_seam_step_deg']<=22
    stats=dict(checked_poses=165,complete_primary_samples=120,additional_offset_samples_each=15,horse_phase_offsets_s=[0,.2,.4,.6],native_frames=240,source_hashes_verified=True,media_hashes_verified=True,author_review='pending',installed=False,
        max_hand_target_error=max(x['hand_target_error'] for x in r['checks']),max_original_finger_local_error=max(x['finger_local_error'] for x in r['checks']),
        max_torso_turn_deg=max(abs(x['torso_yaw_deg']) for x in r['checks']),max_common_reach_correction_m=max(x['common_reach_correction_m'] for x in r['checks']),
        shield_torso_baseline_path=str(baseline_path),shield_torso_baseline_sha256=sha(baseline_path),shield_torso_contact_regression_pass=True,
        max_seat_position_error_mm=max(x['seat']['evaluated_world_position_error_mm'] for x in r['checks']),max_seat_rotation_error_deg=max(x['seat']['evaluated_world_rotation_error_deg'] for x in r['checks']),
        max_source_fist_error_m=max(x['original_fist_error_m'] for x in r['checks']),max_upper_transport_error=max(x['upper_transport_error'] for x in r['checks']),
        max_string_length_error_m=max(abs(x['bow']['string_error_m']) for x in r['checks']),max_bow_centreline_length_error_m=max(x['bow']['centreline_length_error_m'] for x in r['checks']),
        max_forearm_axial_roll_deg=max(abs(x['forearm']['forearm_axial_roll_deg']) for x in r['checks']),max_wrist_twist_deg=max(abs(x['forearm']['physical_wrist']['twist_deg']) for x in r['checks']),
        max_wrist_bend_deg={side:max(x['wrist_bend_deg'][side] for x in r['checks']) for side in 'lr'},
        max_shield_contacts={k:max(x['shield_contacts'][k] for x in r['checks']) for k in r['checks'][0]['shield_contacts']},
        max_native_step_deg=max(max(x['step_deg'].values(),default=0) for x in r['checks'] if x['horse_offset_s']==0),
        extra_loop_samples=5,loop_pose_error=loop['loop_pose_error'],loop_horse_error=loop['loop_horse_error'],loop_weapon_error=loop['loop_weapon_error'],max_near_seam_step_deg=loop['max_near_seam_step_deg'])
    (OUT/'verification_metrics.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
