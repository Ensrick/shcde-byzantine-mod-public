"""Canonical replay and failure recovery; real frozen Writer, fake payloads."""
import ast
import gc
import hashlib
import importlib.util
from pathlib import Path
import random
import struct
import tempfile
import unittest
from unittest.mock import patch
import weakref

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('phase_spool_subject', HERE/'phase_spool.py')
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)
WORK = ROOT/'_work/cataphract-fast-export-20261102/phase_spool_source/tests'
FROZEN = ROOT/'art/cataphract/production/full_variants_20261028/export_action.py'
frozen_bytes = FROZEN.read_bytes()
writer_node = next(node for node in ast.parse(frozen_bytes).body
                   if isinstance(node, ast.ClassDef) and node.name == 'Writer')
namespace = dict(struct=struct, hashlib=hashlib)
exec(compile(ast.Module(body=[writer_node], type_ignores=[]), str(FROZEN), 'exec'), namespace)
NativeWriter = namespace['Writer']


def payload(magic=b'CLY1', face=0): return magic+bytes([face])*12


class Writer:
    def __init__(self, key, count=0):
        self.key, self.count, self.rows, self.flushes = key, count, [], 0
    def add(self, slot, packet):
        if slot != self.count: raise RuntimeError('Noncontiguous native slot')
        self.rows.append((slot, packet)); self.count += 1
    def flush(self): self.flushes += 1


class Tests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=WORK)
        self.root = Path(self.temp.name).resolve()
    def tearDown(self):
        self.assertTrue(self.root.is_relative_to(WORK.resolve()))
        self.temp.cleanup()
        self.assertEqual(FROZEN.read_bytes(), frozen_bytes)
    def make(self, *, phase=0, count=2, **options):
        writers = {chr(97+i):Writer(chr(97+i), phase*8) for i in range(count)}
        magic = {key:b'CSH1' if key == 'b' else b'CLY1' for key in writers}
        spool = subject.PhaseSpool(writers, phase, self.root/'phase.spool', magic, **options)
        return spool, writers, magic
    def fill(self, spool, magic, *, reverse=False):
        items = [(key, face) for key in magic for face in range(8)]
        if reverse: items.reverse()
        for key, face in items:
            spool.accept((key, spool.phase, face), payload(magic[key], face), {'opaque':object()})

    def test_scrambled_full80_streams_replay_canonical_faces_in_one_file(self):
        writers = {'key_'+str(i).zfill(2):Writer('key_'+str(i).zfill(2), 16) for i in range(80)}
        magic = {key:b'CSH1' if i >= 74 else b'CLY1' for i,key in enumerate(writers)}
        spool = subject.PhaseSpool(writers, 2, self.root/'phase.spool', magic)
        order = [(key, face) for key in writers for face in range(8)]
        random.Random(724).shuffle(order)
        with spool:
            for key, face in order: spool.accept((key, 2, face), payload(magic[key], face))
            self.assertEqual(list(self.root.iterdir()), [spool.path])
            receipt = spool.finish()
        self.assertTrue(spool.finished and spool.closed)
        self.assertFalse(spool.path.exists())
        self.assertEqual((receipt['streams'], receipt['packets']), (80, 640))
        self.assertEqual(receipt['key_order'], sorted(writers))
        self.assertFalse(receipt['progress_checkpoint_written'] or receipt['info_retained'])
        for key, writer in writers.items():
            self.assertEqual(writer.rows, [(16+face, payload(magic[key], face)) for face in range(8)])
            self.assertEqual((writer.count, writer.flushes), (24, 1))

    def test_constructor_refuses_bad_counts_types_caps_and_existing_file_before_creation(self):
        writer = Writer('a', 1)
        path = self.root/'not-created/phase.spool'
        with self.assertRaises(RuntimeError): subject.PhaseSpool({'a':writer}, 0, path, {'a':b'CLY1'})
        self.assertFalse(path.parent.exists())
        for phase in (False, True, -1, 0x20000000, 0.0):
            with self.assertRaises(ValueError): subject.PhaseSpool({'a':Writer('a')}, phase, path, {'a':b'CLY1'})
        for options in ({'max_spool_bytes':True}, {'max_spool_bytes':subject.MAX_SPOOL+1},
                        {'max_packet_bytes':0}, {'max_packet_bytes':subject.MAX_PACKET+1}):
            with self.assertRaises(ValueError): subject.PhaseSpool({'a':Writer('a')}, 0, path, {'a':b'CLY1'}, **options)
        with self.assertRaises(ValueError): subject.PhaseSpool({'a':Writer('a')}, 0, path, {'wrong':b'CLY1'})
        with self.assertRaises(ValueError): subject.PhaseSpool({'a':Writer('a')}, 0, path, {'a':b'OTHER'})
        with self.assertRaises(ValueError): subject.PhaseSpool({}, 0, path, {})
        path.parent.mkdir(); path.write_bytes(b'protected existing data')
        with self.assertRaises(FileExistsError): subject.PhaseSpool({'a':Writer('a')}, 0, path, {'a':b'CLY1'})
        self.assertEqual(path.read_bytes(), b'protected existing data')

    def test_identity_magic_duplicate_and_byte_caps_refuse_before_spool_write(self):
        spool, writers, magic = self.make(max_packet_bytes=16)
        original = spool.path.read_bytes()
        bad_ids = [('missing', 0, 0), ('a', True, 0), ('a', 1, 0), ('a', 0, False),
                   ('a', 0, -1), ('a', 0, 8), ['a', 0, 0]]
        for identity in bad_ids:
            with self.assertRaises(ValueError): spool.accept(identity, payload())
        for packet in (payload(b'CSH1'), b'CLY1', payload()+b'x', bytearray(payload())):
            with self.assertRaises(ValueError): spool.accept(('a', 0, 0), packet)
        self.assertEqual(spool.path.read_bytes(), original)
        spool.accept(('a', 0, 0), payload())
        before = spool.path.read_bytes()
        with self.assertRaises(ValueError): spool.accept(('a', 0, 0), payload())
        self.assertEqual(spool.path.read_bytes(), before)
        self.assertFalse(any(writer.rows for writer in writers.values()))
        spool.close(); self.assertTrue(spool.closed)
        other = self.root/'small.spool'; cap = subject.HEADER.size+subject.RECORD.size+16
        small = subject.PhaseSpool({'a':Writer('a')}, 0, other, {'a':b'CLY1'}, max_spool_bytes=cap)
        small.accept(('a', 0, 0), payload())
        with self.assertRaises(ValueError): small.accept(('a', 0, 1), payload())
        self.assertEqual(other.stat().st_size, cap); small.close()

    def test_missing_phase_and_context_body_failures_close_and_preserve(self):
        spool, writers, magic = self.make()
        spool.accept(('a', 0, 0), payload())
        with self.assertRaisesRegex(RuntimeError, 'incomplete'): spool.finish()
        self.assertTrue(spool.closed and spool.path.exists()); self.assertFalse(spool.finished)
        self.assertFalse(any(writer.rows for writer in writers.values()))
        path = self.root/'context.spool'
        incomplete = subject.PhaseSpool({'a':Writer('a')}, 0, path, {'a':b'CLY1'})
        with self.assertRaisesRegex(RuntimeError, 'without successful finish'):
            with incomplete: pass
        failed = subject.PhaseSpool({'a':Writer('a')}, 0, self.root/'body.spool', {'a':b'CLY1'})
        with self.assertRaisesRegex(KeyError, 'original body'):
            with failed: raise KeyError('original body')
        self.assertTrue(incomplete.closed and failed.closed)

    def test_late_payload_or_record_corruption_preflights_whole_phase_before_any_add(self):
        for kind in ('payload', 'record'):
            folder = self.root/kind; folder.mkdir()
            writers = {key:Writer(key) for key in ('a', 'b')}
            magic = {key:b'CLY1' for key in writers}
            spool = subject.PhaseSpool(writers, 0, folder/'phase.spool', magic)
            self.fill(spool, magic)
            offset, length, _ = spool._index['b', 7]
            position = offset+length-1 if kind == 'payload' else offset-subject.RECORD.size
            with spool.path.open('r+b') as stream:
                stream.seek(position); value = stream.read(1); stream.seek(position); stream.write(bytes([value[0]^1]))
            with self.assertRaises(RuntimeError): spool.finish()
            self.assertFalse(any(writer.rows for writer in writers.values()))
            self.assertTrue(spool.closed and spool.path.exists()); self.assertFalse(spool.finished)

    def test_writer_flush_and_delete_failures_preserve_spool_without_success(self):
        spool, writers, magic = self.make(); self.fill(spool, magic)
        def fail_flush(): raise OSError('injected flush')
        writers['b'].flush = fail_flush
        with self.assertRaisesRegex(OSError, 'injected flush'): spool.finish()
        self.assertTrue(spool.closed and spool.path.exists()); self.assertFalse(spool.finished)
        other = subject.PhaseSpool({'a':Writer('a')}, 0, self.root/'delete.spool', {'a':b'CLY1'})
        self.fill(other, {'a':b'CLY1'})
        original_unlink = Path.unlink
        def fail_unlink(path, *args, **kwargs):
            if path == other.path: raise OSError('injected delete')
            return original_unlink(path, *args, **kwargs)
        with patch.object(Path, 'unlink', fail_unlink), self.assertRaisesRegex(OSError, 'injected delete'):
            other.finish()
        self.assertTrue(other.closed and other.path.exists()); self.assertFalse(other.finished)

    def test_replaced_physical_spool_is_never_deleted(self):
        spool, writers, magic = self.make(count=1); self.fill(spool, magic)
        backup = self.root/'original-retained.spool'
        def replace_on_flush():
            spool.close(); spool.path.rename(backup); spool.path.write_bytes(b'foreign replacement')
        writers['a'].flush = replace_on_flush
        with self.assertRaisesRegex(RuntimeError, 'identity changed'): spool.finish()
        self.assertEqual(spool.path.read_bytes(), b'foreign replacement')
        self.assertTrue(backup.exists() and spool.closed); self.assertFalse(spool.finished)

    def test_opaque_info_is_not_retained_and_finished_spool_cannot_append(self):
        class Info: pass
        spool, writers, magic = self.make(count=1)
        info = Info(); reference = weakref.ref(info)
        spool.accept(('a', 0, 0), payload(), info)
        del info; gc.collect(); self.assertIsNone(reference())
        for face in range(1, 8): spool.accept(('a', 0, face), payload(face=face))
        spool.finish()
        with self.assertRaises(RuntimeError): spool.accept(('a', 0, 0), payload())
        with self.assertRaises(RuntimeError): spool.finish()

    def test_real_frozen_writer_resume_trims_failed_uncheckpointed_tail_preserving_prefix(self):
        # Actual Writer class body; only Blender imports/renderer are excluded.
        writers = {key:NativeWriter(self.root, key, 0) for key in ('a', 'b')}
        for writer in writers.values():
            for face in range(8): writer.add(face, payload(face=face))
            writer.flush()
        prefixes = {key:(writer.path.read_bytes(), writer.index.read_bytes()) for key,writer in writers.items()}
        spool = subject.PhaseSpool(writers, 1, self.root/'resume.spool', {key:b'CLY1' for key in writers})
        self.fill(spool, {key:b'CLY1' for key in writers}, reverse=True)
        original_add = writers['b'].add
        def fail_after_add(slot, packet): original_add(slot, packet); raise OSError('injected writer failure')
        writers['b'].add = fail_after_add
        try:
            with self.assertRaisesRegex(OSError, 'writer failure'): spool.finish()
            self.assertTrue(spool.closed and spool.path.exists()); self.assertFalse(spool.finished)
        finally:
            for writer in writers.values(): writer.close()
        for key in writers:
            resumed = NativeWriter(self.root, key, 8)
            try:
                self.assertEqual(resumed.count, 8)
                self.assertGreater(resumed.tail['discarded_data_bytes'], 0)
                self.assertEqual((resumed.path.read_bytes(), resumed.index.read_bytes()), prefixes[key])
            finally: resumed.close()


if __name__ == '__main__': unittest.main(verbosity=2)
