"""Run only the first authored second to isolate the helmet clearance change."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import narrow_trial
import trial


SUFFIX = 'margin3-probe-retry'
PRIVATE = narrow_trial.PRIVATE.with_name(f'lord-greeting-contact-20261209-{SUFFIX}')
CASE = narrow_trial.CASE.with_name('cloth_contact4_margin3_retry_20261209')
ACTION = 'greeting_cape_r43_contact4_margin3_retry'
NATIVE = narrow_trial.NATIVE.with_name(ACTION)
TRANSFORM_SHA = '825b9498cdf11269f759283c9ef4def346dd1c7904f56dbe5e3b2035fd97ef6a'


def rebind(text):
    return (narrow_trial.narrower(text)
            .replace('lord-greeting-contact-20261209-narrow', PRIVATE.name)
            .replace('cloth_contact3_20261209', CASE.name)
            .replace(narrow_trial.ACTION, ACTION))


def bind():
    trial.require(trial.sha(HERE / 'localized_probe.py') == TRANSFORM_SHA,
                  'Exact tested probe transform required')
    from localized_probe import adapt

    fast, reuse, _ = narrow_trial.bind_base()
    fast.PRIVATE, fast.CASE, fast.ACTION, fast.NATIVE = PRIVATE, CASE, ACTION, NATIVE
    fast.CANDIDATE = NATIVE / f'Lord_R39_{ACTION}_Cape.blend'
    reuse.CASE, reuse.NATIVE, reuse.ACTION = CASE, NATIVE, ACTION
    trial.HELMET_MARGIN = .003
    configure = fast.configure

    def configure_probe():
        configure()
        full_source = trial.solve_source
        original_contract = trial.contract
        trial.solve_source = lambda source: adapt(full_source(source), 'margin3_normal')

        def contract():
            common, definitions = original_contract()
            originals = definitions.dependencies

            def dependencies():
                files, colliders = originals()
                for name in ('probe_trial.py', 'localized_probe.py'):
                    path = HERE / name
                    files[str(path)] = trial.sha(path)
                return files, colliders

            definitions.dependencies = dependencies
            return common, definitions

        trial.contract = contract

    fast.configure = configure_probe
    return fast


def native_main():
    import native_worker

    fast = bind()
    fast.configure()
    apply_result = '''    probe_result = trial.read(trial.NATIVE / 'PROBE_RESULT.json')
    trial.require(probe_result['mode'] == 'margin3_normal' and probe_result['native_save_count'] == 0,
                  'Expected the no-save helmet margin probe')
    trial.require(not list(trial.NATIVE.glob('*.blend')), 'Probe unexpectedly wrote a Blender scene')
'''

    def adjust(source):
        start = source.index('    result = completed_output.solve(')
        finish = source.index('\n\ndef main():', start)
        return source[:start] + apply_result + source[finish:]

    worker = narrow_trial.derived('fast_worker', adjust)
    native_worker.solve = worker.solve
    plan_path = Path(sys.argv[sys.argv.index('--plan') + 1])
    trial.require(trial.read(plan_path)['stage'] == 'solve', 'Only the diagnostic solve stage is permitted')
    native_worker.main()


def transport_main(arguments):
    bind()

    def adjust(source):
        source = rebind(source)
        source = trial.replace_once(source, "'native_worker.py', 'fast_bootstrap.py'", "'native_worker.py', 'probe_trial.py'")
        return trial.replace_once(source, "fast.HERE / 'fast_bootstrap.py'", "fast.HERE / 'probe_trial.py'")

    trial.require(not any(value.startswith('--stage') for value in arguments), 'Only the diagnostic solve stage is permitted')
    sys.argv = [sys.argv[0], '--stage', 'solve', *arguments]
    narrow_trial.derived('fast_transport', adjust).main()


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['prepare']:
        fast = bind()
        sys.argv = [sys.argv[0], '--stage', 'solve']
        fast.main()
    elif args[:1] == ['transport']:
        transport_main(args[1:])
    else:
        native_main()
