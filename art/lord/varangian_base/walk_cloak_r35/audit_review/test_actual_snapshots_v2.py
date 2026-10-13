"""Provenance-pinned clone of actual snapshot refusal probes; v1 retained."""
import copy
import hashlib
import json
import sys
from pathlib import Path

OWN = Path(__file__).resolve().parent
sys.path.insert(0,str(OWN))
import guard

PARTIAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/native_recovered_v1')
PARTIAL_SHA = '9d03ebf8ce6977ed7ef29d68839b2b15574d72516869d69a5953fb6c0e49550e'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def main():
    out = PARTIAL.parent/'actual_snapshot_probes_v2'
    out.mkdir(exist_ok=False)
    assert sha(PARTIAL/'PARTIAL_TIMEOUT.json') == PARTIAL_SHA
    partial = json.loads((PARTIAL/'PARTIAL_TIMEOUT.json').read_text())
    for name in ['state.json','candidate_extra.json','source_extra.json']:
        assert sha(PARTIAL/name) == partial['artifacts_sha256'][name]
    build_path = PARTIAL.parents[1]/'recovered_v1/build.json'
    assert sha(build_path) == partial['build_sha256'], 'Probe names must follow the pinned build metadata'
    build = json.loads(build_path.read_text())
    names = {'object':build['replay_object'],'mesh':build['replay_mesh'],
             'key':build['replay_shape_keys'],'action':build['replay_action']}
    base = PARTIAL.parents[1]/'source'
    receipt = json.loads((base/'receipt.json').read_text())
    assert sha(base/'state.json') == receipt['state_sha256']
    source = json.loads((base/'state.json').read_text())
    candidate = json.loads((PARTIAL/'state.json').read_text())
    static = guard.protect_state(source,candidate,names)
    probes = []
    for label,category,name,part in [
        ('original trousers raw geometry','meshes','Male_Peasant_Legs','co'),
        ('source elbow skin','meshes','Lord_R32_Elbow_Underlay_l','weights'),
        ('hidden old garment keys','meshes','Broad shoulder drape and clasp fronts','shape_keys'),
        ('weapon grasp binding','bindings','Lord_Mace','parent_bone')
    ]:
        trial = copy.deepcopy(candidate)
        trial['signature'][category][name][part] = 'INTENTIONAL DAMAGING SNAPSHOT CHANGE'
        try:
            guard.protect_state(source,trial,names)
        except AssertionError:
            probes.append({'probe':label,'result':'REJECTED'})
        else:
            raise AssertionError(('Damaging snapshot accepted',label))
        print('## Actual snapshot probe rejected:',label,flush=True)
    del source,candidate,trial
    source_extra = json.loads((PARTIAL/'source_extra.json').read_text())
    candidate_extra = json.loads((PARTIAL/'candidate_extra.json').read_text())
    extra = guard.protect_extra(source_extra,candidate_extra,names)
    for label,edit in [
        ('wrong new private mesh',lambda t:t['objects'][names['object']].update(data='Lord_Mace_Mesh')),
        ('detached new Key action',lambda t:t['animation'].__setitem__('Key:'+names['key'],None)),
        ('new object actor clock',lambda t:t['animation'].__setitem__('Object:'+names['object'],{'action':'forbidden'})),
        ('undeclared second actor',lambda t:t['inventory']['objects'].append('Unapproved second cloak'))
    ]:
        trial = copy.deepcopy(candidate_extra);edit(trial)
        try:
            guard.protect_extra(source_extra,trial,names)
        except AssertionError:
            probes.append({'probe':label,'result':'REJECTED'})
        else:
            raise AssertionError(('Damaging snapshot accepted',label))
        print('## Actual snapshot probe rejected:',label,flush=True)
    result = {'status':'ACTUAL PRESERVED SNAPSHOT GUARDS AND 8 REFUSAL PROBES PASS',
              'partial_sha256':PARTIAL_SHA,'build_sha256':sha(build_path),'static':static,'extra':extra,
              'probes':probes,'guard_sha256':sha(OWN/'guard.py'),
              'recipe_sha256':sha(__file__),'native_writes':0,
              'limits':'Pure copied snapshot mutations. Does not establish pending native post-state or add collision/loop/export approval.'}
    p = out/'result.json';p.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps({'status':result['status'],'result':str(p),'sha256':sha(p)}),flush=True)


if __name__ == '__main__':
    main()
