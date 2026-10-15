"""Add actual successful R48 observer provenance to the unchanged media preparer."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
MEDIA = OWN.parent/'media'
ORIGINAL = MEDIA/'prepare_bank.py'
ORIGINAL_SHA = '4fff5fa37f0f8b6ec212649a44d606cffbebbd0b2bb4f8498ed08587daefe480'
sys.path.insert(0,str(MEDIA))
from adapter import c,load


def collect_observer(args,build,audit,solve,observer_path,observer_sha,wrapper_sha):
    """Return only verified original observer/closure paths, never substitute PASS."""
    observer_path = Path(observer_path).resolve()
    c.require(c.sha(observer_path) == observer_sha, 'Actual saved observer freeze changed')
    observer = c.read(observer_path)
    output = Path(args.audit).resolve().parent
    job = output.parent/(output.name+'_dispatch')
    terminal = job/'COMPLETED.json'; closed = c.read(terminal)
    c.require(observer_path == job/'FREEZE.json' and observer['schema'] == 1
              and Path(observer['out']).resolve() == output
              and Path(observer['solve_freeze']).resolve() == Path(args.solve_freeze).resolve()
              and Path(observer['build']).resolve() == Path(args.build).resolve()
              and Path(observer['raw']).resolve() == Path(args.build).resolve().parent/'native_samples.npz',
              'Observer must bind this exact audit output, solve, native build and raw samples')
    c.require(Path(observer['candidate']).resolve() == Path(build['candidate']).resolve()
              and observer['candidate_sha256'] == build['candidate_sha256'] == audit['candidate_sha256']
              and observer['source_sha256'] == solve['action']['actor_sha256'] == audit['source_sha256']
              and audit['solve_freeze_sha256'] == c.sha(args.solve_freeze)
              and audit['observer_freeze_sha256'] == observer_sha,
              'Actual saved audit/candidate/source/observer identity differs')
    c.require(closed['status'] == 'COMPLETED' and closed['exit_code'] == closed['caller_exit_code'] == 0
              and closed['freeze_sha256'] == observer_sha
              and closed['completed_output']['result_sha256'] == c.sha(args.audit)
              and not any(closed.get(key) for key in ('termination','monitor_failure','exception_cleanup_owned_child_stopped'))
              and closed['memory_samples'] > 0
              and math.isfinite(closed['minimum_available_ram_gib_observed'])
              and closed['minimum_available_ram_gib_observed'] >= 2,
              'Actual clean original observer completion/resource proof required')
    c.require(audit['status'] == 'PASS: actual saved scoped geometry; pixels/author pending',
              'Original saved scoped geometry audit has not passed')
    sources = observer['orchestration_sha256']
    c.require(isinstance(sources,dict) and sources, 'Actual observer orchestration closure required')
    expected = {str(observer_path):observer_sha,str(terminal):c.sha(terminal),str(Path(__file__).resolve()):wrapper_sha}
    for path,digest in sources.items():
        resolved = str(Path(path).resolve())
        c.require(resolved not in expected or expected[resolved] == digest,'Conflicting observer source authority')
        c.require(c.sha(path) == digest,'Actual observer orchestration source changed:'+str(path))
        expected[resolved] = digest
    return expected


def require_bound(expected,bound):
    for path,digest in expected.items():
        c.require(bound.get(path) == digest and c.sha(path) == digest,
                  'Actual observer/wrapper closure was not preserved in media bindings:'+path)


def adapted_source():
    c.require(c.sha(ORIGINAL) == ORIGINAL_SHA,'Frozen original media preparer changed')
    text = ORIGINAL.read_text(encoding='utf-8')
    changes = [('    for filename in CODE:\n',
                '    extra += _R48_COLLECT(a,build,audit,solve)\n    for filename in CODE:\n'),
               ("    for domain in ('dependencies','prepared_sha256'):\n",
                "    _R48_VERIFY_BOUND(bound)\n    for domain in ('dependencies','prepared_sha256'):\n")]
    for old,new in changes:
        c.require(text.count(old) == 1,'Exact original media insertion anchor changed')
        text = text.replace(old,new)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--observer-freeze',type=Path,required=True)
    parser.add_argument('--observer-freeze-sha256',required=True)
    own_args,remaining = parser.parse_known_args()
    wrapper_sha = c.sha(__file__); expected = {}
    text = adapted_source()
    module = load('_r48_actual_observer_bound_media_prepare',ORIGINAL,text)

    def collect(args,build,audit,solve):
        c.require(not expected,'Observer binding initialized twice')
        expected.update(collect_observer(args,build,audit,solve,own_args.observer_freeze,
                                        own_args.observer_freeze_sha256,wrapper_sha))
        return [Path(path) for path in expected]

    module._R48_COLLECT = collect
    module._R48_VERIFY_BOUND = lambda bound: require_bound(expected,bound)
    sys.argv = [str(ORIGINAL),*remaining]
    module.main()
    print(json.dumps(dict(r48_actual_observer_freeze_sha256=own_args.observer_freeze_sha256,
        wrapper_sha256=wrapper_sha,original_preparer_sha256=ORIGINAL_SHA,
        transformed_preparer_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(),
        additional_bound_source_count=len(expected),native_launches=0)))


if __name__ == '__main__': main()
