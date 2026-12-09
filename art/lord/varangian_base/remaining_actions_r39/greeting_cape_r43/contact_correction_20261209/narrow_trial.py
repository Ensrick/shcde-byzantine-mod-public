"""A narrow cape trial with the original fabric spacing and localized fold control."""
import hashlib
import sys
import types
from pathlib import Path

import trial

HERE = Path(__file__).resolve().parent
PRIVATE = trial.REPO / '.codex-tmp/lord-greeting-contact-20261209-narrow'
CASE = trial.BASE.with_name('cloth_contact3_20261209')
ACTION = 'greeting_cape_r43_contact3'
NATIVE = trial.NATIVE.parent / ACTION
CANDIDATE = NATIVE / f'Lord_R39_{ACTION}_Cape.blend'
HEM = HERE / 'HEM_BENDING_NARROW_PROPOSAL.json'
HEM_SHA = 'c9a634c1ceafd2548efe99bd29911ad2049fba6615d4d59788eef7b2d0dfde2f'
ORIGINAL = {
    'fast_trial': '05a600aca5e5eff48d7e0753eaa7d1c8fdfcdb23781836c41d73bcd58d181d86',
    'fast_worker': 'e4df680cf28d651a82c3c69aa023d85b654a89c5171191e128a0a80b5fe6e05a',
    'fast_preview': 'e8186a42938a72d876475696140fa5a7307dac7ced4519276d9fbdd836a440e9',
    'fast_transport': 'b7cf4b50376e33b02b1756dce3585b816199d888403884b9c7a0d472bda518ff',
    'reuse_preparation': '0ef0bfc91e6c3ebf1873d217933d3b6577388633e8102f2133d3d81827542f3f',
    'prepare_fast_preview': 'ff070ec28b90f4e6cc4b56be1f9dd5e2303e400fd7b0eca2b36b549256ce38b1',
}


def derived(name, adjust):
    path = HERE / f'{name}.py'
    source = path.read_bytes()
    trial.require(hashlib.sha256(source).hexdigest() == ORIGINAL[name], 'Frozen fast source changed: ' + name)
    text = adjust(source.decode('utf-8').replace('\r\n', '\n'))
    result = types.ModuleType(name)
    result.__file__ = str(path)
    sys.modules[name] = result
    exec(compile(text, str(path), 'exec'), result.__dict__)
    return result


def narrower(old):
    for before, after in (('lord-greeting-contact-20261209-fast', 'lord-greeting-contact-20261209-narrow'),
                          ('cloth_contact2_20261209', 'cloth_contact3_20261209'),
                          ('greeting_cape_r43_contact2', ACTION)):
        old = old.replace(before, after)
    return old


def bind_base():
    """Retain the exact baseline audit, fit and frozen earlier trial sources."""
    reuse = derived('reuse_preparation', lambda s: trial.replace_once(
        narrower(s), "candidate_profile = dict(origin['profile'], self_distance_min=.003)",
        "candidate_profile = origin['profile']"))
    trial.SELF_DISTANCE = .002
    # The original trial builder checks the intended profile delta. Here the
    # only physical differences live on the invisible clone and local group.
    original_prepare = trial.prepare_plan
    import inspect
    prepare_source = inspect.getsource(original_prepare)
    prepare_source = trial.replace_once(prepare_source, "== {'self_distance_min'},", '== set(),')
    exec(compile(prepare_source, str(trial.__file__), 'exec'), trial.__dict__)

    evidence = trial.read(HEM)
    count = evidence['weighted_vertices']
    trial.require(trial.sha(HEM) == HEM_SHA and count == 39
                  and evidence['controls']['bending_stiffness_max'] == .024,
                  'Exact narrow hem controls required')
    def adjust(source):
        source = narrower(source).replace('HEM_BENDING_PROPOSAL.json', HEM.name)
        source = trial.replace_once(source, '7d08c959fefb6392af7e2596d251afa1b3d2c6a5c7d247efd6cdf8fe3510763b', HEM_SHA)
        source = trial.replace_once(source, '== 59 and', f'== {count} and')
        source = trial.replace_once(source, 'in rows}) == 59,', f'in rows}}) == {count},')
        source = source.replace('.036', '.024')
        return trial.replace_once(source, '    return trial.replace_once(source,',
            '    from lean_checks import adapt\n    source = adapt(source)\n    return trial.replace_once(source,')
    fast = derived('fast_trial', adjust)
    old_configure = fast.configure

    def configure():
        old_configure()
        old = trial.contract

        def contract():
            common, c = old()
            original_deps = c.dependencies

            def dependencies():
                result, colliders = original_deps()
                for name in ('narrow_trial.py', 'narrow_bootstrap.py', 'lean_checks.py', 'narrow_preview.py'):
                    path = HERE / name
                    result[str(path.resolve())] = trial.sha(path)
                return result, colliders

            c.dependencies = dependencies
            return common, c

        trial.contract = contract

    fast.configure = configure
    return fast, reuse, count


def bootstrap():
    fast, _, count = bind_base()
    worker = derived('fast_worker', lambda s: trial.replace_once(
        trial.replace_once(s, "['weighted_vertices'] == 59", f"['weighted_vertices'] == {count}"), '.036', '.024'))
    # Keep one module identity during both Blender render and FFmpeg packaging.
    import narrow_preview
    sys.modules['fast_preview'] = narrow_preview
    worker.main()


def transport_main():
    bind_base()
    def adjust(source):
        source = narrower(source)
        source = trial.replace_once(source, "'native_worker.py', 'fast_bootstrap.py'", "'native_worker.py', 'narrow_bootstrap.py'")
        source = trial.replace_once(source, "fast.HERE / 'fast_bootstrap.py'", "fast.HERE / 'narrow_bootstrap.py'")
        return trial.replace_once(source, '        import fast_preview', '        import narrow_preview as fast_preview')
    derived('fast_transport', adjust).main()


if __name__ == '__main__':
    if sys.argv[1:2] == ['transport']:
        del sys.argv[1]
        transport_main()
    elif sys.argv[1:2] == ['preview-plan']:
        bind_base()
        import narrow_preview
        sys.modules['fast_preview'] = narrow_preview
        derived('prepare_fast_preview', lambda text: text).main()
    else:
        fast_trial, _, _ = bind_base()
        fast_trial.main()
