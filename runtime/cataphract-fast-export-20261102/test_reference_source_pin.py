"""Default production path pins; Git-read boundary is explicitly fake.

Only source bytes are read. No model import, subprocess, native API or GPU.
"""
import hashlib
import unittest
import hybrid_batch_probe as subject


class ReferenceSourcePinTests(unittest.TestCase):
    def test_default_source_paths_include_exact_dynamic_reference(self):
        paths=subject.source_paths()
        reference=subject.HERE.parent/'cataphract-low-memory-pilot-20261029/reference.py'
        self.assertEqual(paths.count(reference),1)
        self.assertEqual(len(paths),len(set(paths)))

    def test_default_pin_sources_pins_reference_and_refuses_changed_committed_bytes(self):
        reference=subject.HERE.parent/'cataphract-low-memory-pilot-20261029/reference.py'
        relative=reference.relative_to(subject.ROOT).as_posix()
        calls=[]
        def committed(path):
            calls.append(path)
            return (subject.ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        result=subject.pin_sources('a'*40,read_git=committed)
        def mismatch(path):
            value=committed(path)
            return value+b'# controlled committed-byte mismatch\n' if path==relative else value
        with self.assertRaisesRegex(RuntimeError,'Uncommitted streamed-pool helper: '+relative):
            subject.pin_sources('a'*40,read_git=mismatch)
        self.assertIn(relative,calls)
        self.assertEqual(result[relative],dict(bytes=reference.stat().st_size,
            sha256=hashlib.sha256(reference.read_bytes()).hexdigest()))


if __name__=='__main__':unittest.main()
