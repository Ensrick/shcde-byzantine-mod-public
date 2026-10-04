"""Verify actual native directional coverage and media, without Blender."""
import json,hashlib,math
from pathlib import Path
from PIL import Image
OUT=Path(__file__).resolve().parents[2]/'review/rear_turn_r76'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text())
    assert r['checks_pass'] and r['author_review']=='pending' and not r['installed']
    assert len(r['checks'])==32 and len(r['frames'])==64
    expected={(n,p) for n,d in [('rear',180)] for p in range(1,33)}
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
        for side in 'lr':
            e=x['elbow_contacts'][side]
            assert e['elbow_triangles']>20 and e['torso_triangles']>100 and e['torso_hull_planes']>20
            assert e['elbow_torso_pairs']==0 and e['elbow_capsule_clearance_m']>=0
        if x['phase']==32:assert x['loop_pose_error']<5e-6
    assert all(d==dict(r['unchanged_aims'])[n] for n,d in r['aims'] if n!='rear')
    media=json.loads((OUT/'media_receipt.json').read_text());assert media['source_receipt_sha256']==sha(receipt)
    for name,g in media['gifs'].items():
        assert sha(OUT/name)==g['sha256']
        with Image.open(OUT/name) as im:
            duration=0
            for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
            assert duration==1950
    stats=dict(checked_aim_phase_pairs=32,horse_facings=1,native_source_phase_count=32,aim_count=1,
        min_elbow_margin_m={s:min(x['elbow_contacts'][s]['elbow_capsule_clearance_m'] for x in r['checks']) for s in 'lr'},
        max_wrist_bend_deg={s:max(x['wrist_bend_deg'][s] for x in r['checks']) for s in 'lr'},
        max_palm_error_m=max(x['right_palm_error_m'] for x in r['checks']),
        max_fist_error_m=max(x['original_fist_error_m'] for x in r['checks']),
        max_common_bow_translation_m=max(math.sqrt(sum(v*v for v in x['common_weapon_translation_m'])) for x in r['checks']),
        max_step_deg={n:max(x['step_deg'].get(n,0) for x in r['checks']) for n in ('spine_01','spine_02','spine_03','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')},
        max_observed_shield_contacts={k:max(x['shield_contacts'][k] for x in r['checks']) for k in r['checks'][0]['shield_contacts']},shield_visible_clearance='R74 fitting previously accepted; new R76 rear path has bow/shield overlap and is pending author review',motion_changed=True,no_generated_intermediate_frames=True,installed=False,author_review='pending')
    (OUT/'verification_metrics.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
