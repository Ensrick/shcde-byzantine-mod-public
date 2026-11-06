"""Pure protocol and existing-guard integration; no Git/native child launched."""
import ast
import hashlib
import io
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import git_batch_reader as candidate

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / '.git').exists())
FAST = ROOT / 'runtime/cataphract-fast-export-20261102'
REF = '1' * 40


def oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\x00' + raw).hexdigest().encode()


class Protocol:
    def __init__(self, blobs):
        self.blobs, self.calls, self.metadata, self.content = blobs, [], None, None

    def __call__(self, argv, request, **bounds):
        self.calls.append((argv, request, bounds))
        if argv[-1] == '--batch-check':
            expected = ('\n'.join([REF] + [REF + ':' + p for p in sorted(self.blobs)]) + '\n').encode()
            assert request == expected
            raw = REF.encode() + b' commit 200\n' + b''.join(
                oid(data) + b' blob ' + str(len(data)).encode() + b'\n'
                for _, data in sorted(self.blobs.items()))
            return self.metadata(raw) if self.metadata else raw
        expected = b''.join(oid(data) + b'\n' for _, data in sorted(self.blobs.items()))
        assert request == expected
        raw = b''.join(oid(data) + b' blob ' + str(len(data)).encode() + b'\n' + data + b'\n'
            for _, data in sorted(self.blobs.items()))
        return self.content(raw) if self.content else raw


def definitions(path, names, namespace):
    tree = ast.parse(path.read_bytes())
    body = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    assert {node.name for node in body} == names
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='git-batch-pure-', dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.blobs = {'a space.py': b'line1\nline2\n', 'empty.py': b'', 'nested/b.py': b'\x00\xff\n blob\n'}
        self.paths = [self.root / p for p in self.blobs]
        self.protocol = Protocol(self.blobs)

    def reader(self): return candidate.GitBatchReader(self.root, REF, self.paths, run=self.protocol)

    def pin_function(self):
        return definitions(FAST / 'hybrid_batch_probe.py', {'pin_sources'},
            dict(ROOT=self.root, re=re, subprocess=subprocess, hashlib=hashlib))['pin_sources']

    def write(self, paths=None):
        for name, raw in (self.blobs if paths is None else paths).items():
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(raw)

    def test_binary_empty_spaces_two_fixed_children_and_lifetime(self):
        with self.reader() as read:
            for path, raw in self.blobs.items(): self.assertEqual(read(path), raw)
            with self.assertRaises(RuntimeError): read('empty.py')
            with self.assertRaises(RuntimeError): read('undeclared.py')
        with self.assertRaises(RuntimeError): read('a space.py')
        self.assertEqual(len(self.protocol.calls), 2)
        for argv, _, limits in self.protocol.calls:
            self.assertEqual(argv[:-1], ['git', '-C', str(self.root), 'cat-file'])
            self.assertGreater(limits['timeout'], 0)
            self.assertLessEqual(limits['timeout'], 20)
            self.assertGreater(limits['max_output'], 0)

    def test_empty_set_uses_no_child(self):
        with candidate.GitBatchReader(self.root, REF, [], run=self.protocol) as read:
            with self.assertRaises(RuntimeError): read('empty.py')
        self.assertEqual(self.protocol.calls, [])

    def test_invalid_ref_paths_and_count_refuse_before_child(self):
        for ref in ('HEAD', 'f' * 39, 'F' * 40, None, True):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                candidate.GitBatchReader(self.root, ref, self.paths, run=self.protocol)
        for name in ('bad\n.py', 'bad\r.py', 'bad\x00.py', '../outside.py', 'bad:stream.py'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                candidate.GitBatchReader(self.root, REF, [self.root / name], run=self.protocol)
        with patch.object(candidate.GitBatchReader, 'MAX_FILES', 1), self.assertRaises(ValueError): self.reader()
        with patch.object(candidate.GitBatchReader, 'MAX_PATH_BYTES', 2), self.assertRaises(ValueError): self.reader()
        self.assertEqual(self.protocol.calls, [])

    def test_missing_wrong_type_wrong_commit_and_truncated_metadata(self):
        changes = [lambda raw: raw.replace(b' blob ', b' tree ', 1),
            lambda raw: raw.replace(REF.encode(), b'2' * 40, 1),
            lambda raw: raw.replace(b' commit ', b' blob ', 1),
            lambda raw: raw[:-1], lambda raw: raw + b'junk\n',
            lambda raw: REF.encode() + b':missing missing\n',
            lambda raw: raw.replace(b'\n', b'\r\n')]
        for change in changes:
            self.protocol.calls.clear(); self.protocol.metadata = change
            with self.subTest(change=change), self.assertRaises(RuntimeError): self.reader()
            self.assertEqual(len(self.protocol.calls), 1)

    def test_per_blob_and_aggregate_bound_refuse_before_content_child(self):
        for name in ('MAX_BLOB_BYTES', 'MAX_TOTAL_BYTES'):
            self.protocol.calls.clear()
            with self.subTest(name=name), patch.object(candidate.GitBatchReader, name, 1), self.assertRaises(RuntimeError):
                self.reader()
            self.assertEqual(len(self.protocol.calls), 1)

    def test_content_header_hash_size_separator_order_and_eof(self):
        changes = [lambda raw: raw.replace(b' blob ', b' tree ', 1),
            lambda raw: b'2' + raw[1:], lambda raw: raw[:-1], lambda raw: raw + b'junk',
            lambda raw: raw.replace(b'line1', b'xxxxx'),
            lambda raw: raw.replace(b'line1\nline2\n\n', b'line1\nline2\n!'),
            lambda raw: raw.replace(b' blob 12\n', b' blob 13\n', 1)]
        for change in changes:
            self.protocol.calls.clear(); self.protocol.content = change
            with self.subTest(change=change), self.assertRaises(RuntimeError): self.reader()
            self.assertEqual(len(self.protocol.calls), 2)

    def test_runner_timeout_failure_or_oversize_has_no_fallback(self):
        for failure in (subprocess.TimeoutExpired(['git'], 20), RuntimeError('exit 128')):
            def refuse(*a, **kw): raise failure
            with self.subTest(failure=failure), self.assertRaises(type(failure)):
                candidate.GitBatchReader(self.root, REF, self.paths, run=refuse)
        with self.assertRaises(RuntimeError):
            candidate.GitBatchReader(self.root, REF, self.paths, run=lambda *a, **kw: b'x' * (kw['max_output'] + 1))

    def test_real_runner_control_flow_with_fake_pipes_bounds_exit_and_timeout_cleanup(self):
        class Process:
            def __init__(self, out=b'ok', err=b'', code=0, timeout=False):
                self.stdin, self.stdout, self.stderr = io.BytesIO(), io.BytesIO(out), io.BytesIO(err)
                self.returncode, self.code, self.timeout, self.killed = None, code, timeout, False
                self.wait_calls = []
            def wait(self, timeout=None):
                self.wait_calls.append(timeout)
                if self.timeout and not self.killed: raise subprocess.TimeoutExpired(['git'], timeout)
                if self.returncode is None: self.returncode = self.code
                return self.returncode
            def poll(self): return self.returncode
            def kill(self): self.killed = True; self.returncode = -9
        for process, error in ((Process(out=b'123'), RuntimeError),
                (Process(err=b'x' * 65537), RuntimeError), (Process(code=128), RuntimeError),
                (Process(timeout=True), subprocess.TimeoutExpired)):
            with self.subTest(process=process), patch.object(candidate.subprocess, 'Popen', return_value=process), self.assertRaises(error):
                candidate._run_git(['git'], b'query\n', max_output=2, timeout=1)
            self.assertTrue(process.stdin.closed and process.stdout.closed and process.stderr.closed)
            self.assertTrue(all(type(value) in (int, float) and value > 0 for value in process.wait_calls))
            if process.timeout: self.assertTrue(process.killed)
        process = Process()
        with patch.object(candidate.subprocess, 'Popen', return_value=process):
            self.assertEqual(candidate._run_git(['git'], b'query\n', max_output=2, timeout=1), b'ok')

    def test_stalled_retirement_is_bounded_and_refused_after_timeout(self):
        class Stalled:
            def __init__(self):
                self.stdin, self.stdout, self.stderr = io.BytesIO(), io.BytesIO(), io.BytesIO()
                self.wait_calls, self.killed, self.returncode = [], False, None
            def wait(self, timeout=None):
                self.wait_calls.append(timeout)
                if timeout is None: raise AssertionError('Unbounded retirement wait')
                raise subprocess.TimeoutExpired(['git'], timeout)
            def poll(self): return None
            def kill(self): self.killed = True
        process = Stalled()
        with patch.object(candidate.subprocess, 'Popen', return_value=process), self.assertRaisesRegex(RuntimeError, 'retirement'):
            candidate._run_git(['git'], b'query\n', max_output=2, timeout=1)
        self.assertEqual(process.wait_calls, [1, 2])
        self.assertTrue(process.killed)
        self.assertTrue(process.stdin.closed and process.stdout.closed and process.stderr.closed)

    def test_existing_pin_sources_identical_frames_raw_digests_and_crlf(self):
        self.write(); path = self.root / 'a space.py'; path.write_bytes(b'line1\r\nline2\r\n')
        pin = self.pin_function()
        before = pin(REF, self.paths, root=self.root, read_git=self.blobs.__getitem__)
        with self.reader() as reader:
            after = pin(REF, self.paths + self.paths, root=self.root, read_git=reader)
        self.assertEqual(after, before)
        self.assertEqual(after['a space.py']['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_fresh_mutable_bytes_dirty_change_is_not_cached(self):
        self.write(); pin = self.pin_function()
        with self.reader() as reader: first = pin(REF, self.paths, root=self.root, read_git=reader)
        (self.root / 'a space.py').write_bytes(b'dirty\n')
        with self.reader() as reader, self.assertRaisesRegex(RuntimeError, 'Uncommitted'):
            pin(REF, self.paths, root=self.root, read_git=reader)
        self.assertEqual(first['a space.py']['bytes'], len(self.blobs['a space.py']))

    def test_changed_after_prefetch_still_rejected_by_original_fresh_read(self):
        self.write()
        with self.reader() as reader:
            (self.root / 'empty.py').write_bytes(b'late change')
            with self.assertRaisesRegex(RuntimeError, 'Uncommitted'):
                self.pin_function()(REF, self.paths, root=self.root, read_git=reader)

    def test_dynamic_helper_growth_and_existing_pin_immutability_unchanged(self):
        self.write(); pin = self.pin_function()
        scope = definitions(FAST / 'action_export.py', {'need', 'ExecutedHelperWitness'}, {})
        witness = scope['ExecutedHelperWitness']({})
        for stage in ('before-construction', 'after-construction'):
            with self.reader() as reader: actual = pin(REF, self.paths, root=self.root, read_git=reader)
            proof = witness.verify(stage, actual)
            self.assertEqual(proof['source_files'], actual)
        actual['new.py'] = dict(bytes=1, sha256='x')
        with self.assertRaisesRegex(RuntimeError, 'set changed'): witness.verify('before-close', actual)
        actual.pop('new.py'); actual['empty.py'] = dict(bytes=1, sha256='x')
        with self.assertRaisesRegex(RuntimeError, 'bytes changed'): witness.verify('final-close', actual)


if __name__ == '__main__': unittest.main()
