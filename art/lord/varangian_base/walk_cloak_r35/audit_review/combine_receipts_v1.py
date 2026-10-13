"""Combine actual checked-run/continuation/probe evidence without new Blender."""
import hashlib
import json
from pathlib import Path

ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def main():
    paths = {
        'partial':ROOT/'native_recovered_v1/PARTIAL_TIMEOUT.json',
        'continuation':ROOT/'native_recovered_continue_v1/continuation.json',
        'probes':ROOT/'actual_snapshot_probes_v2/result.json'
    }
    expected = {
        'partial':'9d03ebf8ce6977ed7ef29d68839b2b15574d72516869d69a5953fb6c0e49550e',
        'continuation':'e24ebb1ac20c5373f61c4f12cf4c9bc0a18d88490a71e220208906a29350d875',
        'probes':'e24bdf33aa6f47673b9779a072848781caf63661e992ad49794c6972c95160fb'
    }
    for name,p in paths.items():
        assert sha(p) == expected[name]
    partial,continued,probes = [json.loads(paths[n].read_text()) for n in paths]
    assert continued['partial_receipt_sha256'] == probes['partial_sha256'] == expected['partial']
    assert continued['build_sha256'] == probes['build_sha256'] == partial['build_sha256']
    assert continued['candidate_sha256'] == partial['candidate_sha256']
    assert continued['source_sha256'] == partial['source_sha256']
    assert continued['status'].startswith('NATIVE POSTCHECKS PASS')
    assert len(probes['probes']) == 8 and all(p['result']=='REJECTED' for p in probes['probes'])
    for root,data in [(paths['partial'].parent,partial),(paths['continuation'].parent,continued)]:
        for filename,digest in data['artifacts_sha256'].items():
            assert sha(root/filename) == digest, ('Changed saved evidence',filename)
    assert partial['artifacts_sha256']['state.json'] == continued['artifacts_sha256']['post_state.json']
    assert partial['artifacts_sha256']['candidate_extra.json'] == continued['artifacts_sha256']['post_extra.json']
    assert partial['artifacts_sha256']['replay_motion.npz'] == continued['artifacts_sha256']['replay_motion.npz']
    contacts = partial['contacts']
    free = sum(v['free_cloth_pairs'] for v in contacts['per_target'].values())
    pin = sum(v['pin_adjacent_pairs'] for v in contacts['per_target'].values())
    replay = dict(continued['replay']);replay['contacts'] = contacts
    out = ROOT/'combined_review_v1';out.mkdir(exist_ok=False)
    report = {
        'status':'PRESERVATION/REPLAY CHECKS COMPLETE ACROSS CHECKED RUN AND CONTINUATION; CLOAK QUALITY REJECTED/UNFINISHED',
        'source_sha256':partial['source_sha256'],'candidate_sha256':partial['candidate_sha256'],
        'candidate':partial['candidate'],'build_sha256':partial['build_sha256'],
        'receipt_links':{k:{'path':str(p),'sha256':expected[k]} for k,p in paths.items()},
        'initial_timeout':{'seconds':900,'retained':True,'final_postchecks_completed_by':str(paths['continuation'])},
        'existing_native_state':'EXACT in paired immutable source/candidate comparison and exact post-sampling snapshot identity',
        'complete_existing_ID_clock_rig_constraint_inventory':'EXACT in paired comparison and exact post-sampling snapshot identity',
        'original_actor_motion':{
            'phases':241,'phase_step':.5,'frames':[240,360],'visible_meshes':41,'rigs':4,
            'equality':'Original immutable protect_motion returned before replay artifact creation in the frozen dispatched recipe.',
            'actual_phase_hashes_persisted':False,'recaptured_in_continuation':False,
            'limits':'Successful native equality is retained as checked frozen-recipe control-flow evidence; no standalone actual actor_motion.json survived the timeout.'
        },
        'replay':replay,
        'all_integer_contacts_retained':{'phases':121,'targets':contacts['actual_targets'],
            'free_cloth_triangle_pairs':free,'pin_adjacent_triangle_pairs':pin,
            'source':str(paths['partial'].parent/'contacts.json'),
            'limits':partial['contact_limits']},
        'actual_snapshot_negative_probes':probes['probes'],
        'native_saves':0,
        'author_acceptance':False,'loop_export_ready':False,'game_deployed':False,
        'quality_verdict':'28.337cm unrepaired seam plus free-cloth torso/neck/body crossings. Root input/contact rejection remains in force.',
        'recipe_sha256':sha(__file__)
    }
    p = out/'audit.json';p.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps({'status':report['status'],'receipt':str(p),'sha256':sha(p),
                      'free_pairs':free,'pin_adjacent_pairs':pin}))


if __name__ == '__main__':
    main()
