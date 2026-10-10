"""Seal actual saved actions, raw simulations, audits and published native media."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def validate(records):
    assert records['baseline']['clear'] is False
    for kind in ('quiet','inspection'):
        r = records[kind]
        audit, catch, frozen, bake = [r[n] for n in ('audit','catch','frozen','bake')]
        assert audit['candidate_sha256'] == catch['source_sha256'] == frozen['candidate_sha256'] == bake['candidate_sha256']
        assert audit['joint_phases'] == 481 and audit['geometry_phases'] == 25
        assert audit['source_assets_preserved'] and audit['native_limits_preserved']
        assert audit['max_mount_error'] < 3e-5 and audit['max_half_frame_step'] < 3
        assert audit['body_loop_endpoint_degrees'] < .01
        assert catch['clear'] and len(catch['phases']) == 121 and not any(catch['maxima'].values())
        assert audit['raw_keys_exact'] and not audit['final_live_physics'] and not frozen['enabled_physics']
        assert bake['final_live_physics'] == 0 and not bake['postfilter'] and not bake['postprojection']
        assert len(audit['negative_tests']) == 2 and all(x['rejected'] and x['rollback_exact'] for x in audit['negative_tests'])
        assert r['media']['candidate_sha256'] == bake['candidate_sha256']
        assert r['media']['encoded_duration_ms'] == 8120 and len(r['media']['panels']) == 1452
        assert len(r['compact']) == 2 and all(x['bytes'] < 5_000_000 and x['decoded_pixels_verified'] for x in r['compact'])
    assert records['quiet']['audit']['quiet_fixed_limbs_degrees'] < .01
    assert records['inspection']['catch']['active_action_preservation']['exact_active_action_curves']


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a = p.parse_args()
    records = dict(baseline=load(a.root/'catch_baseline.json'))
    paths = []
    for kind,cloth in (('quiet','quiet_cloth_b'),('inspection','inspection_cloth_a')):
        audit = 'quiet_audit_b.json' if kind == 'quiet' else 'inspection_audit_a.json'
        catch = 'catch_quiet_b.json' if kind == 'quiet' else 'catch_inspection.json'
        frozen = 'frozen_quiet_b.json' if kind == 'quiet' else 'frozen_inspection.json'
        fields = dict(bake=a.root/cloth/'bake.json',audit=a.root/audit,catch=a.root/catch,
            frozen=a.root/frozen,media=a.root/(kind+'_media')/'media.json',compact=a.root/(kind+'_media')/'compact.json')
        records[kind] = {name:load(path) for name,path in fields.items()}
        paths.extend(fields.values())
    validate(records)
    media = []
    for kind in ('quiet','inspection'):
        r = records[kind]
        for file in r['media']['files']+r['compact']:
            assert sha(file['path']) == file['sha256'] == sha(file['published'])
            media.append(dict(kind=kind,**file))
    summary = {}
    for kind in ('quiet','inspection'):
        r = records[kind]
        audit = r['audit']
        summary[kind] = dict(candidate=r['bake']['candidate'],sha256=r['bake']['candidate_sha256'],
            action=r['bake']['action'],duration_seconds=8,start=r['bake']['start'],end=r['bake']['end'],
            joint_phases=audit['joint_phases'],surface_phases=audit['geometry_phases'],
            published_phase_catch_tests=len(r['catch']['phases']),catch_maxima=r['catch']['maxima'],
            native_mount_max_error=audit['max_mount_error'],body_loop_degrees=audit['body_loop_endpoint_degrees'],
            protected_counts=audit['protected_counts'],protected_actions=audit['source_actions_preserved'],
            native_limits_preserved=True,raw_native_keys_exact=True,final_live_physics=0,
            contact_debt={role:max(row['garments'][role]['body'] for row in audit['geometry']) for role in ('mantle','cloak')},
            cloth_loop_local=audit['cloth_loop_local'])
    summary['inspection']['approved_active_action_exact'] = records['inspection']['catch']['active_action_preservation']
    summary['quiet']['fixed_limb_quaternions_error_degrees'] = records['quiet']['audit']['quiet_fixed_limbs_degrees']
    record = dict(issue='X-ORDERS-03',status='PROPOSED; author quiet idle and corrected cloth review pending',
        author_request='Very slow head turn, little body movement; fix cloak snag on hand/sword.',
        date='2026-10-10',actions=summary,media=media,
        evidence=[dict(path=str(path),sha256=sha(path)) for path in [a.root/'catch_baseline.json',*paths]],
        installation='NONE; no sprites/runtime/config/game/desktop',
        review='Self-audit; actual decoded full chronology must be recorded separately. Numeric results are not author acceptance or clinical ROM.',
        remaining=['Author visual verdict','Body/cloth/layer contact debt and exact cloth loop','Other shields and complete one-handed bank','Rights/export/runtime/game'])
    a.out.write_text(json.dumps(record,indent=2)+'\n')
    print('SEALED ACTUAL R14 EVIDENCE',a.out)


if __name__ == '__main__':
    main()
