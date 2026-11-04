"""Real queue/spool/codec/projector/Writer; fake Blender and shadow-service IO.

No GPU, native service, renderer, source bank or installed game is opened.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import struct
import sys
import tempfile
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from native_packet import encode
from phase_export import PhaseExporter
import phase_export as subject
from assembly_probe import shadow_catalog

FROZEN = ROOT/"art/cataphract/production/full_variants_20261028/export_action.py"
frozen_bytes = FROZEN.read_bytes()
writer = next(node for node in ast.parse(frozen_bytes).body if isinstance(node, ast.ClassDef) and node.name == "Writer")
namespace = dict(struct=struct, hashlib=hashlib)
exec(compile(ast.Module(body=[writer], type_ignores=[]), str(FROZEN), "exec"), namespace)
Writer = namespace["Writer"]
tree = ast.parse((HERE/"hybrid_batch.py").read_bytes())
defaults = next(node for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "DEFAULT_CASES" for target in node.targets))
inventory = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "inventory_cases")
hybrid = ModuleType("hybrid_batch")
hybrid.__dict__.update(json=json, FROZEN=FROZEN.parent)
exec(compile(ast.Module(body=[defaults, inventory], type_ignores=[]), "actual_inventory", "exec"), hybrid.__dict__)
KEYS = hybrid.inventory_cases()
EXTRA, SHADOWS = shadow_catalog()
WORK = ROOT/"_work/cataphract-fast-export-20261102/phase_export_source/tests"


class Matrix:
    @staticmethod
    def Rotation(angle, dimensions, axis):
        assert (dimensions,axis) == (4,"Z")
        result = np.eye(4)
        result[:2,:2] = [[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]]
        return result


def raw_fields(key, face):
    rank = KEYS.index(key)+1
    rgba = np.zeros((4,4,4), np.float32)
    rgba[1:3,1:3] = [rank/150, .25+face/40, .2, 1.]
    depth = np.full((4,4), np.float32(2.375+rank/100+face/1000))
    team = rgba[:,:,3]*np.float32(.25)
    return rgba, depth, team, (2,3)


class Capture:
    def __init__(self):
        self.render_keys, self.phase, self.snapshots, self.closed = KEYS, None, [], False
        self.cases = {key:dict(objects={"body","Cataphract_Lance_fixture","Blood_fixture"}) for key in (*KEYS,*EXTRA)}
        self.base_cases = {key:self.cases[key] for key in KEYS}
        self.entry_views = {key+str(face):(key,face) for key in KEYS for face in range(8)}
        self.native_cfg = dict(canvas=dict(width=8,height=8), ground_z=0., shadow=dict(shear=[.1,-.2]))
        self.points = dict(body=np.array([[0.,0.,0.],[.5,0.,0.],[0.,.5,0.]]),
            Cataphract_Lance_fixture=np.full((3,3), 1000.), Blood_fixture=np.full((3,3), 1000.))
        self.triangles = {key:np.array([[0,1,2]], dtype="<i4") for key in self.points}
        self.cam = NS(to_px=lambda points:np.column_stack((points[:,0]*2+8, 8-points[:,1]*2)))
        self.mutate_after_copy, self.fail_at, self.failure = True, None, RuntimeError("injected raw stream failure")
        self.bad_metadata = False
    def snapshot(self, frame): self.snapshots.append(frame); self.phase = frame
    def stream_fields(self, consume, *, mode):
        assert mode == "pbr2x"
        pairs = list(self.entry_views.values()); random.Random(901).shuffle(pairs)
        for index,(key,face) in enumerate(pairs):
            if index == self.fail_at: raise self.failure
            rgba,depth,team,origin = raw_fields(key, face)
            values = tuple(value.view() for value in (rgba,depth,team))
            for value in values: value.flags.writeable = False
            metadata = dict(case=key, phase=self.phase, facing=face, scale=2, origin=list(origin), representation="pbr2x")
            if self.bad_metadata: metadata["phase"] += 1
            consume((key,self.phase,face), *values, origin, metadata)
            if self.mutate_after_copy: rgba[:] = 0; depth[:] = 0; team[:] = 0
        return dict(views=len(pairs))
    def close(self): self.closed = True


def csh(index, face):
    raw = bytes([index+face])*64
    compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
    return struct.pack("<4s2H", b"CSH1", 8, 8)+compressor.compress(raw)+compressor.flush()


class Client:
    def __init__(self): self.calls, self.closed, self.fail_at = [], False, None
    def render(self, groups, width, height):
        face = len(self.calls)%8
        self.calls.append((width,height,[(mask,points.copy(),triangles.copy()) for mask,points,triangles in groups]))
        if face == self.fail_at: raise RuntimeError("injected shadow service failure")
        return tuple(csh(index,face) for index in range(6))
    def close(self): self.closed = True


class Tests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=WORK)
        self.root = Path(self.temp.name).resolve()
        self.capture, self.client = Capture(), Client()
        self.writers = {key:Writer(self.root,key,0) for key in (*KEYS,*SHADOWS)}
        self.patches = patch.dict(sys.modules, {"hybrid_batch":hybrid, "mathutils":NS(Matrix=Matrix)})
        self.patches.start()
    def tearDown(self):
        self.patches.stop()
        for writer in self.writers.values():
            if not writer.data.closed: writer.close()
        self.assertEqual(FROZEN.read_bytes(), frozen_bytes)
        self.assertTrue(self.root.is_relative_to(WORK.resolve())); self.temp.cleanup()
    def exporter(self, **kwargs):
        return PhaseExporter(self.capture,self.writers,self.client,self.root/"spool", **kwargs)
    def packets(self, writer):
        writer.flush()
        raw, rows = writer.path.read_bytes(), writer.index.read_bytes()
        result, end = [], 0
        for offset in range(0,len(rows),44):
            start,length = struct.unpack("<qI", rows[offset:offset+12])
            self.assertEqual(start,end)
            packet = raw[start:start+length]
            self.assertEqual(hashlib.sha256(packet).digest(), rows[offset+12:offset+44])
            result.append(packet); end += length
        self.assertEqual(end,len(raw)); return result

    def test_complete_actual80_writer640_packets_are_mapped_and_canonical_with_backpressure(self):
        exporter = self.exporter()
        receipt = exporter.export_phase(0,96)
        self.assertEqual(self.capture.snapshots,[96])
        self.assertEqual((receipt["packets"],receipt["render_packets"],receipt["shadow_packets"]),(640,592,48))
        self.assertEqual(receipt["queue"]["peak_pending"],8)
        self.assertLessEqual(receipt["queue"]["peak_owned_input_bytes"],32*1024**2)
        self.assertEqual((receipt["queue"]["pending"],receipt["queue"]["owned_input_bytes"]),(0,0))
        self.assertTrue(receipt["queue"]["closed"]); self.assertFalse(receipt["progress_checkpoint_written"])
        self.assertFalse(exporter.last_spool_path.exists())
        for key in KEYS:
            self.assertEqual(self.packets(self.writers[key]),[encode(*raw_fields(key,face),compression_level=1)[0] for face in range(8)])
        for index,key in enumerate(SHADOWS):
            self.assertEqual(self.packets(self.writers[key]),[csh(index,face) for face in range(8)])
        self.assertEqual(len(self.client.calls),8)
        for width,height,groups in self.client.calls:
            self.assertEqual((width,height),(8,8)); self.assertEqual(len(groups),1)
            mask,points,triangles = groups[0]
            self.assertEqual(mask,63); self.assertEqual(points.dtype,np.dtype("<i4"))
            np.testing.assert_array_equal(triangles,[[0,1,2]])
        self.assertFalse(self.capture.closed or self.client.closed)
        self.assertTrue(all(not writer.data.closed for writer in self.writers.values()))

    def test_two_phases_reuse_external_client_and_preserve_contiguous_prefix(self):
        exporter = self.exporter()
        exporter.export_phase(0,96)
        prefixes = {key:writer.path.read_bytes() for key,writer in self.writers.items()}
        receipt = exporter.export_phase(1,2)
        self.assertEqual((self.capture.snapshots,len(self.client.calls)),([96,2],16))
        self.assertEqual(receipt["slot_start"],8)
        for key,writer in self.writers.items():
            self.assertEqual(writer.count,16); self.assertTrue(writer.path.read_bytes().startswith(prefixes[key]))

    def test_owned_scope_hook_runs_after_each_verified_snapshot_before_stream(self):
        seen=[];stream=self.capture.stream_fields
        def after(): seen.append(('snapshot',self.capture.phase))
        def fields(*args,**kwargs):
            self.assertEqual(seen[-1],('snapshot',self.capture.phase))
            seen.append(('stream',self.capture.phase));return stream(*args,**kwargs)
        self.capture.stream_fields=fields
        exporter=PhaseExporter(self.capture,self.writers,self.client,self.root/'spool',after_snapshot=after)
        exporter.export_phase(0,96);exporter.export_phase(1,97)
        self.assertEqual(self.capture.snapshots,[96,97])
        self.assertEqual(seen,[('snapshot',96),('stream',96),('snapshot',97),('stream',97)])

    def test_scope_hook_failure_preserves_spool_without_writing_or_closing_caller(self):
        def after(): raise RuntimeError('owned scope entry failed')
        exporter=PhaseExporter(self.capture,self.writers,self.client,self.root/'spool',after_snapshot=after)
        with self.assertRaisesRegex(RuntimeError,'owned scope entry failed'):exporter.export_phase(0,96)
        self.assertTrue(exporter.last_spool_path.exists())
        self.assertTrue(all(writer.count==0 for writer in self.writers.values()))
        self.assertFalse(self.capture.closed or self.client.closed)

    def test_catalog_and_phase_prefix_refuse_before_snapshot_or_spool_creation(self):
        for change in ("writer", "source", "views", "render", "extra"):
            with self.subTest(change=change):
                cap, writers = Capture(), dict(self.writers)
                if change == "writer": writers.pop(KEYS[0])
                if change == "source": cap.cases.pop(next(iter(EXTRA)))
                if change == "views": cap.entry_views.pop(next(iter(cap.entry_views)))
                if change == "render": cap.render_keys = tuple(reversed(KEYS))
                if change == "extra": cap.cases["unknown"] = {}
                with self.assertRaises((ValueError,RuntimeError)):
                    PhaseExporter(cap,writers,self.client,self.root/"spool")
        exporter = self.exporter()
        self.writers[KEYS[0]].count = 1
        with self.assertRaises(RuntimeError): exporter.export_phase(0,96)
        self.assertEqual(self.capture.snapshots,[]); self.assertFalse((self.root/"spool").exists())

    def test_raw_failure_preserves_primary_spool_and_external_resources_without_checkpoint(self):
        exporter = self.exporter(); self.capture.fail_at = 15
        checkpoint = self.root/"progress.json"; checkpoint.write_bytes(b"protected checkpoint")
        with self.assertRaises(RuntimeError) as caught: exporter.export_phase(0,96)
        self.assertIs(caught.exception,self.capture.failure)
        self.assertTrue(exporter.last_spool_path.exists())
        with exporter.last_spool_path.open("r+b"): pass  # No leaked spool handle.
        self.assertFalse(self.capture.closed or self.client.closed)
        self.assertTrue(all(writer.count == 0 and not writer.data.closed for writer in self.writers.values()))
        self.assertEqual(checkpoint.read_bytes(),b"protected checkpoint")

    def test_wrong_source_metadata_and_shadow_failure_never_write_native_banks(self):
        for kind in ("metadata","shadow"):
            with self.subTest(kind=kind):
                self.capture = Capture(); self.client = Client(); exporter = self.exporter()
                if kind == "metadata": self.capture.bad_metadata = True
                else: self.client.fail_at = 2
                with self.assertRaisesRegex(RuntimeError,"metadata mismatch|shadow service failure"):
                    exporter.export_phase(0,96)
                self.assertTrue(exporter.last_spool_path.exists())
                self.assertTrue(all(writer.count == 0 and writer.path.stat().st_size == 0 for writer in self.writers.values()))

    def test_writer_failure_retains_spool_and_actual_resume_restores_old_checkpoint_prefix(self):
        exporter = self.exporter(); key = KEYS[20]; writer = self.writers[key]
        add = writer.add
        def fail(slot,packet): add(slot,packet); raise OSError("injected native writer failure")
        writer.add = fail
        with self.assertRaisesRegex(OSError,"native writer failure"): exporter.export_phase(0,96)
        self.assertTrue(exporter.last_spool_path.exists())
        for key,writer in self.writers.items():
            writer.close(); self.writers[key] = Writer(self.root,key,0)
            self.assertEqual((self.writers[key].path.stat().st_size,self.writers[key].index.stat().st_size),(0,0))

    def test_no_preliminary_encoding_and_invalid_arguments_refuse_before_snapshot(self):
        exporter = self.exporter()
        for phase,frame in ((True,96),(0,False),(-1,96),(0,-1),(0,2**31)):
            with self.assertRaises(ValueError): exporter.export_phase(phase,frame)
        self.assertEqual(self.capture.snapshots,[])
        calls = []
        def counted(*args,**kwargs): calls.append(kwargs["compression_level"]); return encode(*args,**kwargs)
        with patch.object(subject,"encode",counted): receipt = exporter.export_phase(0,96)
        self.assertEqual(calls,[1]*592)
        self.assertFalse(receipt["caller_resources_closed"])


if __name__ == "__main__": unittest.main(verbosity=2)
