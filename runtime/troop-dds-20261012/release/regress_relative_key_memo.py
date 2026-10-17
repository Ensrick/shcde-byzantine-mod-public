"""Source-extracted pure relative-key regression; no native/entry acceptance.

Root alone may run after reviewing exact inputs. Only genuine expected-key
expressions and the candidate helper are compiled from pinned production text.
The original anchor constructor, observe filesystem body and native guards are
not executed here; unchanged Windows A/B and focused-entry gates remain separate.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import textwrap
import time
from types import CodeType, MethodType, SimpleNamespace

LIMIT = 128 * 1024
BASELINE_SHA = 'f804bfa81216588b8f5c74854101e613727a4f0e28fc3082834cc6aaee0d69cc'


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def boundary():
    require(time.monotonic() < DEADLINE, 'Pure regression24-second work boundary reached; root30s remains authoritative')


def capture(row):
    raw = Path(row['path']).read_bytes()
    require(len(raw) == row['bytes'] and digest(raw) == row['sha256'], 'Pinned source capture differs')
    return raw.decode('utf-8')


def extract_expected(source, filename, candidate=False):
    tree = ast.parse(source, filename=filename)
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == '_RetainedCopyAnchor']
    require(len(classes) == 1, 'Exact retained anchor class required')
    methods = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == 'observe']
    require(len(methods) == 1, 'Exact production observe method required')
    body = methods[0].body
    indexes = [index for index, node in enumerate(body) if isinstance(node, ast.Assign)
        and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == 'expected_files']
    require(len(indexes) == 1, 'Exact expected-files assignment required')
    selected = body[indexes[0]:indexes[0] + 3]
    require(len(selected) == 3 and isinstance(selected[1], ast.Expr)
        and isinstance(selected[1].value, ast.Call)
        and isinstance(selected[1].value.func, ast.Attribute)
        and isinstance(selected[1].value.func.value, ast.Name)
        and selected[1].value.func.value.id == 'expected_files'
        and selected[1].value.func.attr == 'add'
        and isinstance(selected[2], ast.Assign)
        and len(selected[2].targets) == 1 and isinstance(selected[2].targets[0], ast.Name)
        and selected[2].targets[0].id == 'expected_dirs', 'Exact three original membership statements required')
    lines = source.splitlines(keepends=True)
    blocks = ''.join(textwrap.dedent(''.join(lines[node.lineno - 1:node.end_lineno])) for node in selected)
    wrapper = ('def expected(self):\n    l = self.ledger\n' + textwrap.indent(blocks, '    ')
        + '    return expected_files, expected_dirs\n')
    namespace = {}
    exec(compile(wrapper, filename + '::pure_expected_boundary', 'exec'), namespace)
    helper = None
    if candidate:
        helpers = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == '_relative_key']
        require(len(helpers) == 1, 'Exact candidate production helper required')
        helper_source = textwrap.dedent(''.join(lines[helpers[0].lineno - 1:helpers[0].end_lineno]))
        helper_namespace = {}
        exec(compile(helper_source, filename + '::pure_helper_boundary', 'exec'), helper_namespace)
        helper = helper_namespace['_relative_key']
    return namespace['expected'], helper


def make_anchor(root, helper=None):
    history = root / 'history'
    value = SimpleNamespace(ledger=SimpleNamespace(root=root, path=root / 'RESOURCE_LEDGER.jsonl'),
        history=history, files={root / 'seed' / 'f0000.bin': None, root / 'seed' / 'f0001.bin': None},
        dirs={root: None, root / 'seed': None, root.parent: None},
        _relative_path_type=type(history), _relative_keys={})
    if helper is not None:
        value._relative_key = MethodType(helper, value)
    return value


def outcome(function, anchor):
    try:
        files, directories = function(anchor)
        return {'returned': True, 'files': sorted(files), 'directories': sorted(directories)}
    except Exception as error:
        return {'returned': False, 'errorType': type(error).__name__, 'error': str(error)}


def run(baseline_source, candidate_source, source_rows):
    baseline, unused = extract_expected(baseline_source, source_rows['baseline']['path'])
    candidate, helper = extract_expected(candidate_source, source_rows['candidate']['path'], True)
    root = Path(r'C:\relative-key-pure-fixture')
    require(root.is_absolute(), 'Pure lexical fixture must be absolute')
    def code_tree(code):
        values = {code}
        for value in code.co_consts:
            if isinstance(value, CodeType):
                values.update(code_tree(value))
        return values

    selected_codes = code_tree(baseline.__code__) | {helper.__code__}
    counter = {'calls': 0}
    original_relative = Path.relative_to
    had_direct = 'relative_to' in Path.__dict__
    prior_direct = Path.__dict__.get('relative_to')

    def counted(path, *args, **kwargs):
        if sys._getframe(1).f_code in selected_codes:
            counter['calls'] += 1
        return original_relative(path, *args, **kwargs)

    Path.relative_to = counted
    rows = []

    def compare(name, old, new):
        boundary()
        before = outcome(baseline, old)
        after = outcome(candidate, new)
        require(before == after, 'Pure functional/failure parity differs: ' + name)
        rows.append({'case': name, 'outcome': before})
        return before

    try:
        old, new = make_anchor(root), make_anchor(root, helper)
        start = counter['calls']
        old_results = [outcome(baseline, old) for unused in range(8)]
        old_calls = counter['calls'] - start
        start = counter['calls']
        new_results = [outcome(candidate, new) for unused in range(8)]
        new_calls = counter['calls'] - start
        require(old_results == new_results and all(row['returned'] for row in old_results),
            'Repeated genuine membership-expression parity differs')
        unique_pairs = 4  # Two file paths, the ledger path and one included directory.
        require(old_calls == 8 * unique_pairs and old_calls > unique_pairs and new_calls == unique_pairs,
            'Expected baseline repeated-work RED and candidate once-per-key GREEN')
        work = {'rounds': 8, 'uniqueExactLexicalPairs': unique_pairs,
            'baselineForwardedTargetRelativeToCalls': old_calls,
            'candidateForwardedTargetRelativeToCalls': new_calls,
            'baselineOldRed': old_calls > unique_pairs, 'candidateNewGreen': new_calls == unique_pairs}
        compare('unchanged-map-cache-hit', old, new)
        removed = root / 'seed' / 'f0000.bin'
        old.files.pop(removed); new.files.pop(removed)
        compare('current-map-removal', old, new)
        replacement = root / 'seed' / 'F0000.bin'
        old.files[replacement] = None; new.files[replacement] = None
        compare('remove-readd-with-different-suffix-case', old, new)
        addition = root / 'history' / 'new.bin'
        old.files[addition] = None; new.files[addition] = None
        old.dirs[root / 'history'] = None; new.dirs[root / 'history'] = None
        compare('current-map-file-directory-addition', old, new)
        old.dirs.pop(root / 'history'); new.dirs.pop(root / 'history')
        old.dirs[root / 'HISTORY'] = None; new.dirs[root / 'HISTORY'] = None
        compare('current-directory-map-case-replacement', old, new)
        old.ledger.path = root / 'resource_ledger.jsonl'
        new.ledger.path = root / 'resource_ledger.jsonl'
        compare('ledger-path-spelling-change', old, new)
        prior_cache = len(new._relative_keys)
        spelled_root = Path(str(root).swapcase())
        require(str(spelled_root) != str(root) and spelled_root == root, 'Actual Windows lexical case distinction required')
        old.ledger.root = spelled_root; new.ledger.root = spelled_root
        compare('root-spelling-change-recomputes', old, new)
        require(len(new._relative_keys) > prior_cache, 'Changed exact root spelling did not populate separate keys')
        old.history = object(); new.history = object()
        compare('original-concrete-type-binding-survives-history-field-replacement', old, new)
        old.ledger.root = str(root); new.ledger.root = str(root)
        prior_cache = len(new._relative_keys)
        compare('string-root-original-expression-fallback', old, new)
        require(len(new._relative_keys) == prior_cache, 'Fallback root was cached')

        old, new = make_anchor(root), make_anchor(root, helper)
        compare('warm-before-failure', old, new)
        prior_cache = len(new._relative_keys)
        old.files = {Path(r'D:\outside-owned-root\outside.bin'): None}
        new.files = {Path(r'D:\outside-owned-root\outside.bin'): None}
        for index in range(2):
            require(not compare('outside-root-failure-' + str(index), old, new)['returned'],
                'Outside-root failure unexpectedly returned')
            require(len(new._relative_keys) == prior_cache, 'Failed relative conversion inserted a cache key')
        spelling = str(root / 'seed' / 'f0000.bin')
        old.files = {spelling: None}; new.files = {spelling: None}
        for index in range(2):
            require(not compare('string-key-cannot-hit-prior-path-cache-' + str(index), old, new)['returned'],
                'Invalid string key unexpectedly returned')
            require(len(new._relative_keys) == prior_cache, 'Invalid key changed successful-only memo')

        class DynamicResult:
            def __init__(self, owner):
                self.owner = owner

            def as_posix(self):
                self.owner.events.append('as_posix')
                if self.owner.fail:
                    raise ValueError('synthetic as_posix failure')
                return 'custom-' + str(self.owner.calls)

        class CustomPath:
            def __init__(self, fail=False):
                self.events, self.calls, self.fail = [], 0, fail

            def __str__(self):
                raise AssertionError('Custom fallback must not stringify')

            def relative_to(self, other):
                self.events.append('relative_to')
                self.calls += 1
                return DynamicResult(self)

        for fail in (False, True):
            old, new = make_anchor(root), make_anchor(root, helper)
            old_key, new_key = CustomPath(fail), CustomPath(fail)
            old.files = {old_key: None}; new.files = {new_key: None}
            for index in range(2):
                compare('custom-path-fallback-' + str(fail) + '-' + str(index), old, new)
                require(old_key.events == new_key.events and old_key.calls == new_key.calls,
                    'Custom fallback call/failure trace changed')
            require(not new._relative_keys if fail else len(new._relative_keys) == 2,
                'Custom path fallback populated a custom cache entry')

        class PathProbe(type(root)):
            def __str__(self):
                if getattr(self, 'watch', False):
                    self.events.append('str')
                return super().__str__()

            def relative_to(self, other):
                self.events.append('relative_to')
                self.calls += 1
                return DynamicResult(self)

        old, new = make_anchor(root), make_anchor(root, helper)
        old_key, new_key = PathProbe(root / 'probe.bin'), PathProbe(root / 'probe.bin')
        for key in (old_key, new_key):
            key.events, key.calls, key.fail, key.watch = [], 0, False, False
        old.files = {old_key: None}; new.files = {new_key: None}
        old_key.events.clear(); new_key.events.clear()
        old_key.watch = new_key.watch = True
        for index in range(2):
            compare('path-subclass-original-expression-fallback-' + str(index), old, new)
            require(old_key.events == new_key.events and 'str' not in new_key.events,
                'Path subclass fallback added str or suppressed original calls')

        class RootLike:
            def __init__(self, path):
                self.path, self.events = path, []

            def __str__(self):
                raise AssertionError('Custom root fallback must not stringify')

            def __fspath__(self):
                self.events.append('fspath')
                return str(self.path)

        old, new = make_anchor(root), make_anchor(root, helper)
        old_root, new_root = RootLike(root), RootLike(root)
        old.ledger.root, new.ledger.root = old_root, new_root
        for index in range(2):
            compare('custom-root-fspath-fallback-' + str(index), old, new)
            require(old_root.events == new_root.events and not new._relative_keys,
                'Custom root fallback trace or cache behavior changed')
        boundary()
        return {'schema': 'retained_copy_relative_key_pure_regression_result/1', 'passed': True,
            'workRegression': work, 'cases': rows,
            'boundary': 'Only source-extracted expected-key expressions and candidate helper; original entry/native guards are not executed.',
            'genuinePathRelativeToForwarded': True, 'filesystemMetadataOrNativeCoverage': False,
            'nativeABOrFocusedEntryAccepted': False, 'fullScalePerformanceOrAdmissionAccepted': False}
    finally:
        if had_direct:
            Path.relative_to = prior_direct
        else:
            del Path.relative_to


def main():
    global DEADLINE
    started = time.monotonic()
    DEADLINE = started + 24
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--inputs-sha256', required=True)
    args = parser.parse_args()
    raw = args.inputs.read_bytes()
    require(digest(raw) == args.inputs_sha256, 'Exact external inputs SHA required')
    inputs = json.loads(raw)
    require(inputs['executionApproved'] is True and os.name == 'nt', 'Root-approved Windows pure regression only')
    require(sys.version_info[:3] == (3, 12, 14) and sys.flags.isolated and sys.flags.no_site
        and sys.dont_write_bytecode, 'NativePython3.12.14 -I -S -B required')
    require(Path(sys.executable) == Path(inputs['runtime']['path'])
        and digest(Path(sys.executable).read_bytes()) == inputs['runtime']['sha256'], 'Exact runtime binding required')
    self_raw = Path(__file__).read_bytes()
    require(inputs['harnessSource']['path'] == str(Path(__file__).absolute())
        and inputs['harnessSource']['bytes'] == len(self_raw)
        and inputs['harnessSource']['sha256'] == digest(self_raw), 'Exact pure regression source binding required')
    require(set(inputs['sources']) == {'baseline', 'candidate'}
        and inputs['sources']['baseline']['sha256'] == BASELINE_SHA, 'Frozen f804 and distinct candidate roles required')
    owner = Path(inputs['output']).absolute()
    require(owner == Path(__file__).absolute().parent / ('pure-relative-key-regression-actual-run-'
        + inputs['sources']['candidate']['sha256'][:12]) and not owner.exists(), 'Fresh owned pure regression result directory required')
    owner.mkdir()
    try:
        sources = {name: capture(row) for name, row in inputs['sources'].items()}
        result = run(sources['baseline'], sources['candidate'], inputs['sources'])
        boundary()
        for name, row in inputs['sources'].items():
            require(capture(row) == sources[name], 'Final source body differs')
    except BaseException as error:
        result = {'schema': 'retained_copy_relative_key_pure_regression_result/1', 'passed': False,
            'errorType': type(error).__name__, 'error': str(error)[:1500],
            'nativeABOrFocusedEntryAccepted': False, 'fullScalePerformanceOrAdmissionAccepted': False}
    result['elapsedSeconds'] = time.monotonic() - started
    result['sourceSHA256'] = {name: row['sha256'] for name, row in inputs['sources'].items()}
    encoded = (json.dumps(result, indent=2, allow_nan=False) + '\n').encode()
    require(len(encoded) <= LIMIT - 2048, 'Pure regression published output cap exceeded')
    with (owner / 'RESULT.json').open('xb') as stream:
        stream.write(encoded)
    print(json.dumps({'passed': result['passed'], 'resultSHA256': digest(encoded),
        'elapsedSeconds': result['elapsedSeconds'], 'nativeAccepted': False}), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
