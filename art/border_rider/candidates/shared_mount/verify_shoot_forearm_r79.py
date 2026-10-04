"""Verify actual native directional coverage and media, without Blender."""
import json,hashlib,math
from pathlib import Path
from PIL import Image
OUT=Path(__file__).resolve().parents[2]/'review/shoot_forearm_r79'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text())
    assert r['checks_pass'] and r['author_review']=='pending' and not r['installed']
    assert len(r['checks'])==108 and len(r['frames'])==216
    expected={(n,p) for n,d in [('rear',180)] for p in range(1,109)}
    assert {(x['aim'],x['phase']) for x in r['checks']}==expected
    for p,h in r['source_hashes'].items():assert sha(Path(p))==h,p
    for p,h in r['frames'].items():
        image=OUT/p;assert sha(image)==h,p
        with Image.open(image) as im:
            assert im.size==(512,512) and im.mode=='RGBA'
            assert im.getchannel('A').getbbox() is not None,'Empty native render: '+p
    for x in r['checks']:
        assert not x['failures']
        assert x['aim']=='rear' and x['aim_degrees']==180 and x['torso_turn_deg']>=0
        assert max(x['arm_target_error_m'].values())<.001 and x['right_palm_error_m']<3e-6
        assert x['original_fist_error_m']<5e-6 and x['lower_body_error']<3e-6 and x['limb_length_error_m']<3e-6
        assert max(x['wrist_bend_deg'].values())<=35
        assert x['shield_contacts']['bow']==0
        assert x['shield_contacts']['string']==0
        if .82<=x['time_s']<=3.0:assert x['shield_contacts']['torso']==0
        arm=x['forearm_review']['after']
        assert abs(arm['forearm_axial_roll_deg'])<=85 and abs(arm['physical_wrist']['twist_deg'])<=70
        assert arm['elbow_hinge_error_deg']<.1 and arm['forearm_off_axis_swing_deg']<.1
        for side in 'lr':
            e=x['elbow_contacts'][side]
            assert e['elbow_triangles']>20 and e['torso_triangles']>100 and e['torso_hull_planes']>20
            assert e['elbow_torso_pairs']==0 and e['elbow_capsule_clearance_m']>=0
        if x['phase']==108:assert x['loop_pose_error']<5e-6
    assert all(d==dict(r['unchanged_aims'])[n] for n,d in r['aims'] if n!='rear')
    media=json.loads((OUT/'media_receipt.json').read_text());assert media['source_receipt_sha256']==sha(receipt)
    for name,g in media['gifs'].items():
        assert sha(OUT/name)==g['sha256']
        with Image.open(OUT/name) as im:
            duration=0
            for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
            assert duration==g['duration_ms']
    video=media['video'];assert video['decode_verified'] and video['fps']==30 and video['frame_count']==324 and video['duration_s']==10.8
    assert sha(OUT/video['path'])==video['sha256'] and sha(Path(video['encoder_path']))==video['encoder_sha256']
    assert r['duration_ms']==3600 and r['native_fps']==30 and len(r['shot_table'])==108
    assert all(max(x['step_deg'].values(),default=0)<=18 for x in r['checks'])
    prior=json.loads((OUT.parent/'rear_turn_r76/verification_metrics.json').read_text());rejected=json.loads((OUT.parent/'rear_smooth_r77/verification_metrics.json').read_text())
    assert max(x['step_deg'].get('spine_03',0) for x in r['checks'])<prior['max_step_deg']['spine_03']
    outgoing=[x for x in r['checks'] if .82<=x['time_s']<=1.82]
    increments=[b['torso_turn_deg']-a['torso_turn_deg'] for a,b in zip(outgoing,outgoing[1:])]
    peak=max(range(len(increments)),key=lambda i:increments[i])
    assert all(b<=a+1e-5 for a,b in zip(increments[peak:],increments[peak+1:])), 'Outgoing torso must decelerate after start-up'
    assert increments[-1]<max(increments)*.05
    stats=dict(baseline_max_forearm_roll_deg=max(abs(x['forearm_review']['before']['forearm_axial_roll_deg']) for x in r['checks']),baseline_max_wrist_twist_deg=max(abs(x['forearm_review']['before']['physical_wrist']['twist_deg']) for x in r['checks']),max_forearm_roll_deg=max(abs(x['forearm_review']['after']['forearm_axial_roll_deg']) for x in r['checks']),max_wrist_twist_deg=max(abs(x['forearm_review']['after']['physical_wrist']['twist_deg']) for x in r['checks']),rejected_r77_max_step_deg=rejected['max_step_deg'],rejected_r77_max_angular_speed_deg_s={n:v*20 for n,v in rejected['max_step_deg'].items()},max_angular_speed_deg_s={n:30*max(x['step_deg'].get(n,0) for x in r['checks']) for n in rejected['max_step_deg']},outgoing_torso_peak_step_deg=max(increments),outgoing_torso_final_step_deg=increments[-1],torso_deceleration_verified=True,prior_r76_spine03_max_step_deg=prior['max_step_deg']['spine_03'],checked_aim_phase_pairs=108,horse_facings=1,native_source_phase_count=32,native_output_pose_count=108,duration_ms=r['duration_ms'],aim_count=1,
        min_elbow_margin_m={s:min(x['elbow_contacts'][s]['elbow_capsule_clearance_m'] for x in r['checks']) for s in 'lr'},
        max_wrist_bend_deg={s:max(x['wrist_bend_deg'][s] for x in r['checks']) for s in 'lr'},
        max_palm_error_m=max(x['right_palm_error_m'] for x in r['checks']),
        max_fist_error_m=max(x['original_fist_error_m'] for x in r['checks']),
        max_common_bow_translation_m=max(math.sqrt(sum(v*v for v in x['common_weapon_translation_m'])) for x in r['checks']),
        max_step_deg={n:max(x['step_deg'].get(n,0) for x in r['checks']) for n in ('spine_01','spine_02','spine_03','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')},
        max_observed_shield_contacts={k:max(x['shield_contacts'][k] for x in r['checks']) for k in r['checks'][0]['shield_contacts']},shield_visible_clearance='Zero sampled bow crossings and zero torso crossings during turn/return; string crossings also zero; retained rest-fitting body observations remain separate',motion_changed=True,native_pose_curves=True,generated_bitmap_intermediates=False,installed=False,author_review='pending')
    (OUT/'verification_metrics.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
