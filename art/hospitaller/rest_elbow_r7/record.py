"""Bind actual native/surface/render receipts; refuse incomplete static evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def gate(fit, preservation, contacts, renders, publication):
    identity=fit['candidate_sha256']
    assert preservation['candidate_sha256']==contacts['candidate_sha256']==identity
    assert all(r['source_sha256']==identity for r in renders)
    assert preservation['baseline_RED'] and fit['r7_baseline_rejection']
    assert set(preservation['changed_pose_bones'])=={'mixamorig:Right'+n for n in ('Arm','ForeArm','Hand')}
    assert preservation['preserved_meshes_and_weights']>=102
    assert preservation['preserved_rest_bones']==78 and preservation['preserved_action_curve_sets']>=103
    samples=preservation['constant_pose_samples']
    assert len(samples)==5
    for m in samples:
        assert all(math.isfinite(v) for k,v in m.items())
        assert 5<=m['signed_flex']<=140 and m['socket_gap']<2e-5
        assert max(m['hinge_error'],m['forearm_off_axis_error'])<=8
        assert abs(m['upper_twist'])<=75 and abs(m['forearm_twist'])<=70
        assert abs(m['wrist_twist'])<=75 and m['wrist_bend']<=35
    assert fit['r7_native_clamp_delta']<1e-6
    assert fit['r7_native_profile']['mute'] is False and fit['r7_native_profile']['influence']==1
    assert len(fit['r7_native_negative_tests'])==3
    assert all(r.get('rejected',False) or (r.get('rejections')==8 and r.get('exact_rollback')) for r in fit['r7_native_negative_tests'])
    assert contacts['rigid_mount_max_error']<2e-5 and contacts['sword_lowest_z']>.03
    assert contacts['contacts']['shield_helmet']==contacts['contacts']['shield_body']==0
    assert min(contacts['contacts']['front_and_game_oblique_high_shield_gaps'])>.08
    assert len(contacts['sword_contacts'])==4
    assert all(r['grip_expected'] or (r['body']==0 and r['glove']==0) for r in contacts['sword_contacts'].values())
    assert all(r['forearm_torso_crossings']==0 and r['vertices']>0 and r['triangles']>0 for r in contacts['forearm_torso_selectors'].values())
    assert len(contacts['garment_surfaces'])==2
    assert all(r['shield_crossings']==0 and not r['live_cloth'] for r in contacts['garment_surfaces'].values())
    assert renders[0]['views']==['front','right','front_left','left','back']
    assert renders[1]['views']==['front','right','oblique']
    assert all(r['renderer']=='CYCLES' and r['samples']==32 for r in renders)
    assert len(publication['published'])==3 and len(publication['panels'])==11
    assert all(r['alpha_identical'] and r['margin']>=8 and r['nonblank_pixels']>1000 for r in publication['panels'])


def main():
    parser=argparse.ArgumentParser()
    for name in ('candidate','preservation','contacts','probe','views','diagnostic','publication','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    fit=json.loads((args.candidate.parent/'fit.json').read_text())
    assert sha(args.candidate)==fit['candidate_sha256']
    preservation=json.loads(args.preservation.read_text())
    contacts=json.loads(args.contacts.read_text())
    renders=[json.loads((d/'render.json').read_text()) for d in (args.views,args.diagnostic)]
    publication=json.loads(args.publication.read_text())
    gate(fit,preservation,contacts,renders,publication)
    for row in publication['panels']:
        directory=args.views if row['folder']==args.views.name else args.diagnostic
        assert sha(directory/f"neutral_{row['view']}_270.png")==row['neutral_sha256']
        assert sha(directory/f"mask_{row['view']}_270.png")==row['mask_sha256']
    probe=json.loads(args.probe.read_text())
    assert probe['source_sha256']==fit['r7_source_sha256']
    record=dict(status='PROPOSED static right-elbow correction; author pending; X-ORDERS-03 OPEN',
        issue='X-ORDERS-03',failed_r6_commit='3d3cd48807',failed_r6_sha256=fit['r7_source_sha256'],
        candidate_sha256=fit['candidate_sha256'],source_inventory=probe,
        author_report='I thought we had some IK/FK constraints, angle limits and degrees of freedom restrictions to not allow the elbow to become inverted like it is on the right arm. Other than that, the model is looking ok at fist glance',
        fit=fit,preservation=preservation,contacts=contacts,renders=renders,publication=publication,
        source_recipe_hashes={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
        reused_r6_recipe_hashes={p.name:sha(p) for p in (Path(__file__).parent.parent/'rest_pose_r6').glob('*.py') if p.name in ('audit.py','render.py')},
        limitations=['No new garment physics or clean garment/body claim',
                    'Static conservative limits, not clinical ROM or full-action acceptance',
                    'No source material/size/action change, sprites, runtime, install, game or desktop use'])
    assert not args.out.exists(), 'Refuse receipt overwrite'
    args.out.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(candidate_sha256=fit['candidate_sha256'],status=record['status'],published=publication['published'])))


if __name__=='__main__':
    main()
