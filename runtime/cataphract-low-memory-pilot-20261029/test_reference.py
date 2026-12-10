"""Bounded index integrity controls; native equivalence is tested with real packets."""
import hashlib
import importlib.util
import io
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('cat_reference_test', Path(__file__).with_name('reference.py'))
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


class FrozenSourceTests(unittest.TestCase):
    def test_actual_frozen_check_uses_two_git_processes_and_rechecks_worktree_bytes(self):
        catalog = reference.FROZEN / 'inputs.json'
        sources = sorted(reference.FROZEN.glob('*.py'))
        self.assertEqual(len(sources), 23)
        recipe = dict(producer_commit=reference.CORE, input_catalog_sha256=reference.sha(catalog),
                      recipe_sha256={path.name: reference.sha(path) for path in sources})
        batch_path = reference.ROOT / 'runtime/cataphract-fast-export-20261102/git_batch_reader.py'
        batch_spec = importlib.util.spec_from_file_location('git_batch_reader', batch_path)
        batch = importlib.util.module_from_spec(batch_spec)
        batch_spec.loader.exec_module(batch)
        with patch.object(reference, 'committed_reader', batch.GitBatchReader):
            with patch.object(subprocess, 'Popen', wraps=subprocess.Popen) as process:
                reference.frozen_sources(recipe)
            self.assertEqual([call.args[0][-1] for call in process.call_args_list], ['--batch-check', '--batch'])
            real_open = Path.open
            def changed(path, *args, **kwargs):
                if path == sources[0]:
                    with real_open(path, *args, **kwargs) as stream:
                        return io.BytesIO(stream.read() + b'# worktree drift\n' * 1000)
                return real_open(path, *args, **kwargs)
            with patch.object(Path, 'open', changed), self.assertRaisesRegex(AssertionError, sources[0].name):
                reference.frozen_sources(recipe)


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.value = b'CLY1' + b'explicit fixture bytes'
        self.data, self.index = self.root / 'data', self.root / 'index'
        self.data.write_bytes(self.value)
        self.row = struct.pack('<qI', 0, len(self.value)) + hashlib.sha256(self.value).digest()

    def tearDown(self):
        self.temp.cleanup()

    def test_partial_and_closed_return_exact_packet(self):
        for prefix, closed in [(b'', False), (struct.pack('<4sI', b'CIX1', 1), True)]:
            self.index.write_bytes(prefix + self.row)
            self.assertEqual(reference.packet(self.data, self.index, 0, closed=closed), self.value)

    def test_hash_drift_refused(self):
        self.index.write_bytes(self.row)
        self.data.write_bytes(b'CSH1' + self.value[4:])
        with self.assertRaises(AssertionError):
            reference.packet(self.data, self.index, 0, closed=False)

    def test_truncated_index_and_data_refused(self):
        self.index.write_bytes(self.row[:-1])
        with self.assertRaises(AssertionError):
            reference.packet(self.data, self.index, 0, closed=False)
        self.index.write_bytes(self.row)
        self.data.write_bytes(self.value[:-1])
        with self.assertRaises(AssertionError):
            reference.packet(self.data, self.index, 0, closed=False)

    def test_wrong_closed_domain_refused(self):
        self.index.write_bytes(struct.pack('<4sI', b'CIX1', 1) + self.row)
        with self.assertRaises(AssertionError):
            reference.packet(self.data, self.index, 1, closed=True)
        self.index.write_bytes(struct.pack('<4sI', b'BAD1', 1) + self.row)
        with self.assertRaises(AssertionError):
            reference.packet(self.data, self.index, 0, closed=True)


if __name__ == '__main__':
    unittest.main()
