"""Two default-adapter controls; Git/native boundaries remain fake."""
import ast
import hashlib
from pathlib import Path
import re
import subprocess
import unittest

import git_batch_reader as candidate
import test_git_batch_reader as fixtures


class DefaultIntegration(unittest.TestCase):
    setUp = fixtures.Tests.setUp
    write = fixtures.Tests.write
    pin_function = fixtures.Tests.pin_function

    def integrated(self):
        self.readers = []; owner = self
        def reader(root, ref, paths):
            value = candidate.GitBatchReader(root, ref, paths, run=owner.protocol)
            owner.readers.append(value)
            return value
        scope = dict(ROOT=self.root, re=re, subprocess=subprocess, hashlib=hashlib,
            source_paths=lambda:iter(self.paths), GitBatchReader=reader)
        return fixtures.definitions(Path(__file__).with_name('hybrid_batch_probe.py'),
            {'pin_sources'}, scope)['pin_sources']

    def test_default_generator_and_source_set_pins_match_legacy_explicit_reader(self):
        self.write(); expected = self.pin_function()(fixtures.REF, self.paths,
            root=self.root, read_git=self.blobs.__getitem__)
        pin = self.integrated()
        self.assertEqual(pin(fixtures.REF, (path for path in self.paths), root=self.root), expected)
        self.assertEqual(len(self.protocol.calls), 2)
        self.assertTrue(self.readers[0]._closed)
        self.assertEqual(self.readers[0]._blobs, {})
        self.assertEqual(pin(fixtures.REF, root=self.root), expected)
        self.protocol.calls.clear()
        self.assertEqual(pin(fixtures.REF, self.paths, root=self.root,
            read_git=self.blobs.__getitem__), expected)
        self.assertEqual(self.protocol.calls, [])
        tree = ast.parse(Path(__file__).with_name('hybrid_batch_probe.py').read_bytes())
        value = next(node.value for node in tree.body if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == 'RUNTIME_HELPERS' for target in node.targets))
        self.assertEqual(ast.literal_eval(value).count('git_batch_reader.py'), 1)

    def test_invalid_reference_and_fresh_dirty_file_refuse_without_fallback(self):
        self.write(); pin = self.integrated()
        with self.assertRaises(ValueError): pin('HEAD', self.paths, root=self.root)
        self.assertEqual(self.protocol.calls, [])
        (self.root / 'empty.py').write_bytes(b'dirty')
        with self.assertRaisesRegex(RuntimeError, 'Uncommitted'):
            pin(fixtures.REF, self.paths, root=self.root)
        self.assertTrue(self.readers[0]._closed)
        self.assertEqual(self.readers[0]._blobs, {})


if __name__ == '__main__': unittest.main()
