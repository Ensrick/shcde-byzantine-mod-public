"""Bounded metadata/retry regression; synthetic boundaries, never native replay.

The preserved old _prepare tail and inventory statements are captured unchanged
by AST. Current _pending_index/_recovery_inventory and the unchanged copy loop
run over owned tiny files, using the real transaction hashing/read-share closure.
_verify is an explicit test double. This does not validate native pages, original
provenance, the complete _prepare planner, a production cache, or installation.
"""
import argparse
import ast
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import traceback
import types
from unittest.mock import patch


CAP = 64 * 1024 ** 2


def require(value, message):
    if not value:
        raise AssertionError(message)


def captured(path, **injected):
    module = types.ModuleType('_cache_metadata_' + path.stem)
    module.__dict__.update(__file__=str(path), **injected)
    exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
    return module


def refusal(call, text, exception=RuntimeError):
    try:
        call()
    except exception as error:
        require(text in str(error), 'unexpected refusal: ' + str(error))
        return str(error)
    raise AssertionError('expected refusal: ' + text)


def extraction(module, name, parameters, statements, suffix=()):
    """Add only a callable wrapper; selected production statements are unchanged."""
    node = ast.FunctionDef(name=name, args=ast.arguments(posonlyargs=[],
        args=[ast.arg(arg=value) for value in parameters], vararg=None,
        kwonlyargs=[], kw_defaults=[], kwarg=None, defaults=[]),
        body=copy.deepcopy(list(statements) + list(suffix)), decorator_list=[],
        returns=None, type_comment=None, type_params=[])
    tree = ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))
    namespace = dict(module.__dict__, unit=1024 ** 2)
    exec(compile(tree, module.__file__, 'exec'), namespace)
    return namespace[name]


def prepare_tree(module):
    return next(node for node in ast.parse(Path(module.__file__).read_bytes()).body
                if isinstance(node, ast.FunctionDef) and node.name == '_prepare')


def copy_statement(tree):
    return next(node for node in tree.body if isinstance(node, ast.For)
                and isinstance(node.target, ast.Tuple)
                and [value.id for value in node.target.elts] == ['target', 'declaration'])


def main(args):
    output = Path(args.out).resolve()
    output.mkdir(parents=True, exist_ok=False)
    paths = [Path(args.helper).resolve(), Path(args.previous_helper).resolve(),
             Path(args.transaction).resolve(), Path(__file__).resolve()]
    source = output / 'source'
    source.mkdir()
    before = {}
    for number, path in enumerate(paths):
        raw = path.read_bytes()
        before[str(path)] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
        (source / (str(number) + '-' + path.name)).write_bytes(raw)
    t = captured(paths[2])
    current, old = captured(paths[0], t=t), captured(paths[1], t=t)
    old_tree, new_tree = prepare_tree(old), prepare_tree(current)
    tail_start = next(number for number, node in enumerate(old_tree.body)
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == 'results')
    old_tail = extraction(old, '_old_pending_tail',
        ['output', 'baseline', 'index', 'checkpoint', 'reserve'], old_tree.body[tail_start:])
    recovery_branch = next(node for node in old_tree.body if isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name)
        and node.test.left.id == 'recovery' and node.orelse)
    inventory_end = next(number for number, node in enumerate(recovery_branch.orelse)
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == 'additional')
    return_inventory = ast.parse('return observed_files, observed_dirs').body
    old_inventory = extraction(old, '_old_inventory',
        ['output', 'declarations', 'supplementary', 'directories'],
        recovery_branch.orelse[:inventory_end], return_inventory)
    old_copy, new_copy = copy_statement(old_tree), copy_statement(new_tree)
    require(ast.dump(old_copy, include_attributes=False) == ast.dump(new_copy, include_attributes=False),
            'copy loop changed; this fixture requires exact inherited statements')
    copy_files = extraction(current, '_copy_files',
        ['output', 'declarations', 'recovery', 'reserve'], [new_copy])
    checks, number = [], 0

    def case(label):
        nonlocal number
        number += 1
        root = output / ('case-' + str(number) + '-' + label)
        root.mkdir()
        return root

    def passed(label, **details):
        checks.append(dict(name=label, passed=True, **details))
        print(json.dumps(checks[-1], separators=(',', ':')), flush=True)

    verify_calls = []

    def verified(*unused, **options):
        verify_calls.append(options)
        if options.get('progress') is not None:
            options['progress']({'event': 'colour-cache-page-verified', 'completedPages': 1, 'totalPages': 1})
        return {'synthetic-page': {'frameVisits': 7}}

    try:
        # A sub-MiB compact file reproduces the real old >64-MiB pretty tail.
        nested = [{'x': 0}] * 100000
        for unused in range(120):
            nested = {'nest': nested}
        fixture = {'payload': nested, 'unicode': '\u00e9\n\"'}
        baseline_index = copy.deepcopy(fixture)
        old_tail.__globals__['_verify'] = verified
        root = case('old-pretty-red')
        refusal(lambda: old_tail(root, root, baseline_index, {}, 0), 'metadata cap')
        require(len(verify_calls) == 1, 'old failure must occur after verification')
        require(not (root / old.INDEX_SOURCE).exists() and not (root / (old.PREFIX + '/index.pending.json')).exists(),
                'old failure wrote an index')
        pretty_bytes = len(json.dumps(baseline_index, indent=2).encode()) + 1
        require(pretty_bytes > CAP, 'baseline fixture did not reproduce >64-MiB pretty metadata')
        passed('old-unmodified-tail-RED', prettyBytes=pretty_bytes, verifyCalls=1)
        root = case('compact-green')
        index = copy.deepcopy(fixture)
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(current, '_verify', verified), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            with t.codec_immutable_closure():
                pending, binding = current._pending_index(root, root, index, {}, 0)
                expected = current._index_bytes(index)
                require(pending.read_bytes() == expected, 'pending file differs from checked compact bytes')
                require(t.codec_read(pending) == index, 'actual codec_read semantic roundtrip differs')
                require(binding['bytes'] == len(expected) < 1024 ** 2
                    and binding['sha256'] == hashlib.sha256(expected).hexdigest(), 'pending binding differs')
        require(not stdout.getvalue() and not stderr.getvalue(), 'default helpers emitted output')
        passed('actual-compact-pending-GREEN', compactBytes=len(expected), codecReadRoundtrip=True, defaultSilent=True)
        del fixture, nested, baseline_index, index, expected

        # Actual 64-MiB values stay in memory; no 64-MiB physical fixture file.
        exact = {'x': 'a' * (CAP - 9)}
        raw = current._index_bytes(exact)
        require(len(raw) == CAP, 'exact fixed cap was not accepted')
        del raw
        oversize = {'x': exact['x'] + 'a'}
        refusal(lambda: current._index_bytes(oversize), 'metadata cap')
        root = case('early-cap')
        verify_calls.clear()
        with patch.object(current, '_verify', verified):
            refusal(lambda: current._pending_index(root, root, oversize, {}, 0), 'metadata cap')
        require(not verify_calls and not list(root.rglob('*')), 'preflight did not stop before verification/write')
        del oversize
        root = case('final-cap')
        with patch.object(current, '_verify', verified):
            refusal(lambda: current._pending_index(root, root, exact, {}, 0), 'metadata cap')
        require(len(verify_calls) == 1 and not list(root.rglob('*')), 'final nativeReplay addition escaped cap')
        del exact
        passed('fixed-cap-exact-plus-one-preflight-and-final', maximumBytes=CAP, largePhysicalFiles=0)

        # Actual inventory admission and unchanged production copy loop.
        for state in ('none', 'partial', 'all'):
            root = case('inventory-' + state)
            src, dst = root / 'sources', root / 'output'
            src.mkdir()
            dst.mkdir()
            declarations = {}
            targets = [current.PREFIX + '/inputs/' + value + '.bin' for value in ('A', 'B', 'C')]
            for target, content in zip(targets, (b'original-A', b'sidecar-B', b'sidecar-C')):
                path = src / Path(target).name
                path.write_bytes(content)
                declarations[target] = dict(path=path, source=target, sha256=t.sha(path), bytes=len(content))
            supplementary = set(targets[1:])
            directories = {parent.as_posix() for target in targets for parent in Path(target).parents if parent != Path('.')}
            present = targets[:{'none': 1, 'partial': 2, 'all': 3}[state]]
            for target in present:
                destination = dst / target
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(declarations[target]['path'], destination)
            before_files = {target: (dst / target).read_bytes() for target in present}
            with t.codec_immutable_closure():
                if state == 'none':
                    require(old_inventory(dst, declarations, supplementary, directories)[0] == set(present), 'old original-only inventory differs')
                else:
                    refusal(lambda: old_inventory(dst, declarations, supplementary, directories), 'membership differs')
            copied, hashed = [], []
            real_copy, real_sha = current.shutil.copyfileobj, t.sha

            def track_copy(source_stream, destination_stream, length):
                copied.append(Path(destination_stream.name).relative_to(dst).as_posix())
                return real_copy(source_stream, destination_stream, length)

            def track_sha(path):
                hashed.append(str(Path(path).resolve()))
                return real_sha(path)

            with patch.object(t, 'sha', track_sha), patch.object(current.shutil, 'copyfileobj', track_copy):
                with t.codec_immutable_closure():
                    observed_files, observed_dirs = current._recovery_inventory(dst, declarations, supplementary, directories)
                    require(observed_files == set(present) and observed_dirs <= directories, 'current inventory differs')
                    for target in present:
                        require(hashed.count(str((dst / target).resolve())) == 1, 'observed file was not actually rehashed')
                    copy_files(dst, declarations, {'syntheticRecovery': True}, 0)
            require(set(copied) == set(targets) - set(present), 'copy loop repeated a present copy or missed a missing one')
            require(all((dst / target).read_bytes() == raw for target, raw in before_files.items()), 'existing bytes changed')
            require(all(t.sha(dst / target) == declarations[target]['sha256'] for target in targets), 'completed copies differ')
            passed('recovery-' + state + '-supplementary', originalObserved=len(present), copiedOnlyMissing=sorted(copied), allObservedRehashed=True)

        for negative in ('missing-original', 'extra-file', 'extra-directory', 'wrong-size', 'wrong-sha'):
            root = case('refuse-' + negative)
            dst = root / 'output'
            dst.mkdir()
            targets = [current.PREFIX + '/inputs/' + value + '.bin' for value in ('A', 'B')]
            declarations = {}
            for target, raw in zip(targets, (b'original', b'sidecarB')):
                path = dst / target
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                declarations[target] = {'sha256': t.sha(path), 'bytes': len(raw)}
            directories = {parent.as_posix() for target in targets for parent in Path(target).parents if parent != Path('.')}
            if negative == 'missing-original':
                (dst / targets[0]).unlink()
            elif negative == 'extra-file':
                (dst / 'undeclared.bin').write_bytes(b'extra')
            elif negative == 'extra-directory':
                (dst / 'undeclared-empty').mkdir()
            elif negative == 'wrong-size':
                (dst / targets[1]).write_bytes(b'short')
            else:
                (dst / targets[1]).write_bytes(b'XXXXXXXX')
            with t.codec_immutable_closure():
                refusal(lambda: current._recovery_inventory(dst, declarations, {targets[1]}, directories),
                        'Failed cache reuse' if negative.startswith('wrong-') else 'membership differs')
            require(not (dst / current.INDEX_SOURCE).exists(), 'inventory refusal published index')
            passed('recovery-refuses-' + negative)

        # Real public prepare closure/publication, with the planner replaced by
        # the actual pending helper; native verification remains a named double.
        for lifecycle in ('success', 'verify-failure', 'close-failure'):
            root = case('publication-' + lifecycle)

            def planner(spec_path, output_path, reuse_failed_path=None, progress=None):
                return current._pending_index(Path(output_path), root, {'synthetic': True}, {}, 0, progress)

            def fail_verify(*unused, **options):
                raise RuntimeError('synthetic verification failure')

            real_close = t.CodecClosure.close

            def fail_close(closure):
                real_close(closure)
                raise RuntimeError('synthetic post-real-close failure')

            with patch.object(current, '_prepare', planner), patch.object(current, '_verify',
                    fail_verify if lifecycle == 'verify-failure' else verified):
                if lifecycle == 'close-failure':
                    with patch.object(t.CodecClosure, 'close', fail_close):
                        refusal(lambda: current.prepare('synthetic-spec', root), 'post-real-close failure')
                elif lifecycle == 'verify-failure':
                    refusal(lambda: current.prepare('synthetic-spec', root), 'verification failure')
                else:
                    binding = current.prepare('synthetic-spec', root)
                    require(t.codec_read(root / current.INDEX_SOURCE)['nativeReplay']['frameVisits'] == 7, 'successful publication differs')
                    require(t.sha(root / current.INDEX_SOURCE) == binding['sha256'], 'published binding differs')
            final, pending = root / current.INDEX_SOURCE, root / (current.PREFIX + '/index.pending.json')
            require(final.exists() == (lifecycle == 'success'), 'publication crossed verification/closure failure')
            require(pending.exists() == (lifecycle == 'close-failure'), 'unexpected pending retention at lifecycle boundary')
            require(t._codec_closure is None, 'real closure remained active')
            passed('prepare-' + lifecycle, finalPublished=final.exists(), pendingRetained=pending.exists())

        root = case('progress')
        events = []
        with patch.object(current, '_verify', verified), t.codec_immutable_closure():
            current._pending_index(root, root, {'synthetic': True}, {}, 0, events.append)
        require([row['event'] for row in events] == ['colour-cache-index-preflight', 'colour-cache-page-verified'],
                'progress callback was not passed through')
        require(all(len(json.dumps(row, separators=(',', ':')).encode()) <= 160 for row in events)
            and events[0]['maximumBytes'] == CAP and events[1]['completedPages'] == 1, 'progress metadata exceeded bound')
        cli_counts = []

        def cli_prepare(spec, out, *, reuse_failed_path=None, progress=None):
            if progress is not None:
                for row in events:
                    progress(row)
            return {'syntheticBinding': True}

        for enabled in (False, True):
            stdout = io.StringIO()
            argv = ['colour_cache.py', 'prepare', '--spec', 'synthetic', '--out', 'synthetic'] + (['--progress'] if enabled else [])
            with patch.object(current, 'prepare', cli_prepare), patch.object(sys, 'argv', argv), contextlib.redirect_stdout(stdout):
                current.main()
            lines = [json.loads(line) for line in stdout.getvalue().splitlines()]
            require(lines == (events if enabled else []) + [{'syntheticBinding': True}], 'CLI default/opt-in JSONL differs')
            cli_counts.append(len(lines))
        passed('progress-opt-in-bounded-and-default-quiet', eventCount=len(events), maximumEventBytes=160,
               defaultCliLines=cli_counts[0], progressCliLines=cli_counts[1], pageReplayBoundary='explicit _verify double')
        require(all({'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}
                    == before[str(path)] for path in paths), 'declared source changed during run')
        result = {'schema': 'colour_cache_metadata_focused_tests/1', 'passed': True,
            'checks': checks, 'sourcesBeforeAndAfter': before,
            'boundaries': ['old _prepare tail and inventory AST statements unchanged',
                'actual current metadata/recovery helpers and unchanged copy loop',
                'real Windows transaction closure/hash/fsync/codec_read',
                '_verify is synthetic; public prepare planner replaced with actual pending helper',
                'CLI prepare stub; actual native page progress placement source-reviewed only'],
            'nativeReplayAccepted': False, 'productionCacheRead': False, 'largePhysicalTestFiles': 0}
        (output / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'passed': True, 'checks': len(checks)}, separators=(',', ':')), flush=True)
    except BaseException:
        (output / 'FAILED.json').write_text(json.dumps({'passed': False, 'checks': checks,
            'traceback': traceback.format_exc(), 'sources': before}, indent=2) + '\n', encoding='utf-8')
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--helper', required=True)
    parser.add_argument('--previous-helper', required=True)
    parser.add_argument('--transaction', required=True)
    parser.add_argument('--out', required=True)
    main(parser.parse_args())
