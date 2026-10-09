"""Bind the saved correction and its actual checks/review files, not approval."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def gate(fit,preservation,contacts,renders,publication):
    identity=fit['candidate_sha256']
    assert preservation['candidate_sha256']==contacts['candidate_sha256']==identity
    assert all(r['source_sha256']==identity for r in renders)
    assert fit['r8_baseline_RED'] and preservation['baseline_RED']
    assert preservation['protected_counts']['meshes']>=102
    assert preservation['protected_rest_bones']==78 and preservation['protected_action_curve_sets']>=104
    assert set(preservation['changed_pose_bones'])=={'mixamorig:Right'+n for n in ('Arm','ForeArm','Hand')}
    samples=preservation['constant_pose_samples']
    assert len(samples)==5
    for row in samples:
        assert all(math.isfinite(v) for k,v in row.items() if isinstance(v,(int,float)))
        assert 5<=row['signed_flex']<=140 and row['socket_gap']<2e-5
        assert max(row['hinge_error'],row['forearm_off_axis_error'])<=8
        assert abs(row['upper_twist'])<=75 and abs(row['forearm_twist'])<=70
        assert abs(row['wrist_twist'])<=15 and row['wrist_bend']<=30
        assert row['blade_direction'][2]<=-.6 and row['blade_forward']>=.2 and abs(row['blade_direction'][0])<=.4
    assert preservation['native_elbow_profile']==fit['r7_native_profile']
    assert len(preservation['wrist_roll_negative_tests'])==2
    assert all(r['rejected'] and r['exact_rollback'] and 'Rest wrist axial roll' in r['reason']
               for r in preservation['wrist_roll_negative_tests'])
    assert len(preservation['sword_garment_contacts'])==4
    assert all(set(row)=={'cloak','mantle'} and not any(row.values()) for row in preservation['sword_garment_contacts'].values())
    assert contacts['rigid_mount_max_error']<2e-5 and contacts['sword_lowest_z']>.03
    assert contacts['contacts']['shield_helmet']==contacts['contacts']['shield_body']==0
    assert min(contacts['contacts']['front_and_game_oblique_high_shield_gaps'])>.08
    assert len(contacts['sword_contacts'])==4
    assert all(r['grip_expected'] or r['body']==r['glove']==0 for r in contacts['sword_contacts'].values())
    assert len(contacts['forearm_torso_selectors'])==2
    assert all(r['vertices']>0 and r['triangles']>0 and r['forearm_torso_crossings']==0 for r in contacts['forearm_torso_selectors'].values())
    assert len(contacts['garment_surfaces'])==2
    assert all(not r['live_cloth'] for r in contacts['garment_surfaces'].values())
    assert renders[0]['views']==['front','right','front_left','left','back']
    assert renders[1]['views']==['front','right','oblique']
    assert all(r['renderer']=='CYCLES' and r['samples']==32 for r in renders)
    assert len(publication['published'])==4 and len(publication['panels'])==13
    assert all(r['alpha_identical'] and r['margin']>=8 and r['nonblank_pixels']>1000 for r in publication['panels'])


def main():
    parser=argparse.ArgumentParser()
    for name in ('candidate','preservation','contacts','views','diagnostic','before','publication','publish','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    fit=json.loads((args.candidate.parent/'fit.json').read_text())
    assert sha(args.candidate)==fit['candidate_sha256']
    preservation=json.loads(args.preservation.read_text())
    contacts=json.loads(args.contacts.read_text())
    renders=[json.loads((d/'render.json').read_text()) for d in (args.views,args.diagnostic)]
    publication=json.loads(args.publication.read_text())
    gate(fit,preservation,contacts,renders,publication)
    directories={p.name:p for p in (args.views,args.diagnostic,args.before)}
    for panel in publication['panels']:
        folder=directories[panel['folder']]
        assert sha(folder/f"neutral_{panel['view']}_270.png")==panel['neutral_sha256']
        assert sha(folder/f"mask_{panel['view']}_270.png")==panel['mask_sha256']
    for row in publication['published']:
        assert sha(args.publish/row['name'])==row['sha256']
    before=json.loads((args.before/'render.json').read_text())
    assert before['source_sha256']==fit['r8_source_sha256']
    root=Path(__file__).parent
    dependencies=[root.parent/'rest_elbow_r7/guard.py',root.parent/'rest_elbow_r7/audit.py',
                  root.parent/'rest_pose_r6/audit.py',root.parent/'rest_pose_r6/render.py',
                  root.parent/'mounted_posture_r14/fit.py',root.parents[1]/'tools/anim_cookbook.py',
                  root.parents[1]/'reference_workflow/checks/compare_preservation.py']
    record=dict(issue='X-ORDERS-03',status='PROPOSED static wrist correction; author pending',
                source_r7_commit='f2ddc3e6d0',source_sha256=fit['r8_source_sha256'],candidate_sha256=fit['candidate_sha256'],
                author_report='Oh, strange. Why is his wrist doing a 180? Looks vaguely humanly possible, but very uncomfortable and it serves no purpose to point the sword behind him',
                fit=fit,preservation=preservation,contacts=contacts,renders=renders,publication=publication,
                recipe_hashes={p.name:sha(p) for p in root.glob('*.py')},
                dependency_hashes={p.relative_to(root.parents[2]).as_posix():sha(p) for p in dependencies},
                opened_views=['front','right','front_left','left','back','diagnostic front/right/oblique','matched R7/R8 right-side comparison'],
                observed='R8 arm hangs relaxed; original fist no longer rolled over; blade goes down-forward rather than behind. Shield and equipment scale unchanged.',
                limitations=['Rest-only style bounds, not universal or clinical ROM',
                             'Pre-key wrist gate, not a new native wrist constraint or complete motion guard',
                             'Inherited static garment contacts remain OPEN; no new cloth simulation',
                             'No full action bank, other shield fits, sprites, runtime, install, game or desktop changes'])
    assert not args.out.exists()
    args.out.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(status=record['status'],candidate_sha256=record['candidate_sha256'],published=publication['published'])))


if __name__=='__main__':
    main()
