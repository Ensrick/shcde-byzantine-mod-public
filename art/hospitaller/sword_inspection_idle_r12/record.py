"""Bind actual motion, bake, rendered pixels and files; no author verdict inferred."""
import argparse
import hashlib
import json
from pathlib import Path

SOURCE='6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def validate(build,bake,audit,render,media):
    assert build['source_sha256']==audit['source_sha256']==SOURCE
    assert bake['precloth_sha256']==build['candidate_sha256']
    assert bake['candidate_sha256']==audit['candidate_sha256']==render['candidate_sha256']==media['candidate_sha256']
    assert bake['raw_samples_sha256']==audit['raw_cloth_sha256']
    assert (build['start'],build['end'],build['fps'])==(61,301,30)
    assert build['action']==bake['action']
    assert build['protected_counts']==audit['protected_counts']==dict(meshes=126,materials=41,images=82,rig=78)
    assert audit['source_assets_preserved'] and audit['native_limits_preserved']
    assert audit['source_actions_preserved']==len(build['source_action_hashes'])==107
    assert len(audit['joint_samples'])==481
    assert [j['frame'] for j in audit['joint_samples']]==[61+i*.5 for i in range(481)]
    for row in audit['joint_samples']:
        anatomy=row['anatomy']
        assert 5<=anatomy['signed_flex']<=140 and anatomy['hinge_error']<8
        assert abs(anatomy['upper_twist'])<=75 and abs(anatomy['forearm_twist'])<=70
        assert anatomy['wrist_bend']<=35 and abs(anatomy['wrist_twist'])<=75
        assert anatomy['socket_gap']<2e-5
    assert audit['maximum_half_frame_step_degrees']<3
    assert audit['maximum_mount_error']<3e-5 and audit['body_loop_endpoint_degrees']<.01
    assert audit['gaze_hold_max_error_degrees']<1
    assert len(audit['negative_tests'])==2
    assert all(n['rejected'] and n['exact_rollback'] for n in audit['negative_tests'])
    assert len(audit['geometry_samples'])==25
    for row in audit['geometry_samples']:
        assert row['glove_selection']['triangles']>20
        assert row['blade_min_z']>0
        assert not any(row['glove_metal'].values())
        assert row['forearm_torso']==0
        assert all(v==0 for contacts in row['sword'].values() for role,v in contacts.items()
                   if role in ('body','helmet','shield'))
        for arm in row['arms'].values():
            assert arm['selection']['triangles']>50
    assert set(audit['frozen_native_error'])=={'cloak','mantle'}
    for role,rows in audit['frozen_native_precision'].items():
        assert [row['frame'] for row in rows]==[61,121,181,241,301]
        assert all(row['key_error']==0 and row['evaluated_error']<=row['rounding_bound'] for row in rows)
        assert audit['frozen_native_error'][role]==max(row['evaluated_error'] for row in rows)
    assert bake['deterministic'] and bake['final_live_physics']==0
    assert not bake['postfilter'] and not bake['postprojection']
    assert set(g['role'] for g in bake['garments'])=={'cloak','mantle'}
    assert all(g['raw_frames']==301 and g['pin_vertices']>5 for g in bake['garments'])
    assert render['cloth_baked'] and render['matching_rig_equipment'] and not render['live_physics']
    assert render['states']==media['states']==['clothed','bare']
    assert render['views']==media['views']==['front','right','quarter','game','rear','left']
    assert render['frames']==media['frames']==[61+i*2 for i in range(121)]
    assert len(media['panels'])==1452
    assert {(p['state'],p['view'],p['frame']) for p in media['panels']}=={
        (s,v,f) for s in media['states'] for v in media['views'] for f in media['frames']}
    assert all(p['pixels']>700 and p['margin']>=5 and p['helmet']['pixels']>40
               and p['helmet']['mean']>35 and p['helmet']['black_fraction']<.5 for p in media['panels'])
    gifs=[f for f in media['files'] if f['path'].endswith('.gif')]
    assert len(gifs)==2 and all(f['decoded_pixels_verified'] for f in gifs)
    assert len({f['duration_ms'] for f in gifs})==1
    assert media['encoded_duration_ms']==8120 and media['source_duration_ms']==8000
    assert media['rgb']==[.8,.109,.219]
    assert audit['author_status']==media['author_status']=='pending'


def main():
    p=argparse.ArgumentParser()
    for name in ('candidate','audit','return-check','raw','media','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    bake_path=a.candidate.with_name('bake.json')
    bake=json.loads(bake_path.read_text())
    build_path=Path(bake['body_build'])
    paths=[build_path,bake_path,a.audit,a.raw/'render.json',a.media/'media.json']
    build,bake,audit,render,media=[json.loads(path.read_text()) for path in paths]
    validate(build,bake,audit,render,media)
    returns=json.loads(a.return_check.read_text())
    assert returns['candidate_sha256']==bake['candidate_sha256']
    assert len(returns['gaze'])==98 and returns['maximum_saved_gaze_error_degrees']<5
    assert sha(a.candidate)==bake['candidate_sha256'] and sha(build['source'])==SOURCE
    assert sha(build['candidate'])==build['candidate_sha256']
    assert sha(a.candidate.with_name('native_cloth.npz'))==bake['raw_samples_sha256']
    for file in media['files']:
        assert sha(file['path'])==file['sha256']
        if file.get('published'):
            assert sha(file['published'])==file['sha256']
    debt={
        'garment_loop_max_delta':audit['garment_loop_max_delta'],
        'garment_loop_world':returns['cloth_world_loop'],
        'sampled_garment_body_max':{role:max(row['garment_body'][role] for row in audit['geometry_samples']) for role in ('mantle','cloak')},
        'sampled_mantle_arm_max':{side:max(row['arms'][side]['mantle_crossings'] for row in audit['geometry_samples']) for side in ('Right','Left')},
        'sampled_weapon_garment_max':{role:max(v for row in audit['geometry_samples'] for part in row['sword'].values() for k,v in part.items() if k==role) for role in ('mantle','cloak')},
        'coverage':'Sampled actual surfaces, not continuous containment/strap deformation/clinical ROM. Heater1 only; other shield motion coverage pending.',
        'author_motion_review':'pending','complete_bank_and_game':'open',
    }
    result=dict(issue='X-ORDERS-03',status='PROPOSED complete inspection idle; author review pending',
        source=dict(path=build['source'],sha256=SOURCE),
        candidate=dict(path=str(a.candidate),sha256=bake['candidate_sha256']),
        action=build['action'],frames=[61,301],fps=30,duration_seconds=8,
        reference=build['donor'],authored_bones=build['authored_bones'],
        protected_counts=audit['protected_counts'],source_actions_preserved=audit['source_actions_preserved'],
        native_check=dict(joint_phases=481,surface_phases=25,negative_tests=2,
            maximum_half_frame_step_degrees=audit['maximum_half_frame_step_degrees'],
            maximum_mount_error=audit['maximum_mount_error'],frozen_native_error=audit['frozen_native_error'],
            build_pre_turn_eye_gaze_error_degrees=audit['gaze_hold_max_error_degrees'],
            saved_gaze_error_degrees=returns['maximum_saved_gaze_error_degrees'],
            frozen_precision=audit['frozen_native_precision']),
        cloth=dict(garments=bake['garments'],wind=bake['wind'],live_physics=False,postfilter=False,postprojection=False),
        evidence=[dict(path=str(path),sha256=sha(path)) for path in [*paths,a.return_check]],
        media=media['files'],render=dict(views=render['views'],states=render['states'],frames=len(render['frames']),
            images=2904,engine=render['engine'],samples=render['samples'],native_rgb=media['rgb']),
        review_debt=debt,
        deployment='None: no sprites, runtime, config, install, game or desktop changes.')
    assert not a.out.exists()
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print('ACTUAL RECEIPT PASS; author/cloth-contact debt separately open',a.out)


if __name__=='__main__':
    main()
