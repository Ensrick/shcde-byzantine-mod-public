"""CPU source/format/lifecycle controls; no Blender, DLL or source bank launch."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import native_packet_read as reader
from native_packet import encode
spec=importlib.util.spec_from_file_location('phase_replay_under_test',HERE/'phase_replay_probe.py')
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)
WORK=ROOT/'_work/cataphract-fast-export-20261102/phase_replay_source/tests'


def packet():
    rgba=np.full((2,3,4),.25,np.float32);rgba[:,:,3]=1
    return encode(rgba,np.full((2,3),30.,np.float32),rgba[:,:,3]*.5,(4,5))[0]


def canonical_ast_dump(node):
    """Explicit3.11 field schema; only empty3.12+ type_params may be removed."""
    for item in ast.walk(node):
        if 'type_params' in item._fields:
            if item.type_params!=[]:raise ValueError('Nonempty type parameters change the qualified AST')
            item._fields=tuple(name for name in item._fields if name!='type_params')
    options={'include_attributes':False}
    if sys.version_info>=(3,13):options['show_empty']=True
    return ast.dump(node,**options)


class ReaderTests(unittest.TestCase):
    def test_promoted_decode_matches_qualified_function_source_and_ast(self):
        text=(HERE/'native_packet_read.py').read_text();tree=ast.parse(text)
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='decode')
        source=ast.get_source_segment(text,function)
        self.assertEqual(hashlib.sha256(source.encode()).hexdigest(),
            '90f5a392f123582678d4d2b3f8d345b94bbd59e1ab3864814de2eabfc0663ad5')
        # Keep the historical raw3.12 receipt; compare a portable, explicitly
        # empty-field AST schema instead of each interpreter's display defaults.
        self.assertEqual(reader.QUALIFIED_FUNCTION_AST_SHA256,
            '1885b5111d875371cbdabad33ae3d29aa74e04693c54d74e57ea7dffc8452a5c')
        self.assertIn('CPython3.12',reader.QUALIFIED_FUNCTION_AST_SCHEMA)
        self.assertEqual(hashlib.sha256(canonical_ast_dump(function).encode()).hexdigest(),
            'a989cb132675834dbeb02880b1330bd764adaf5a5c291a05820f13b72c7fda79')

    def test_portable_ast_rejects_nonempty_type_parameters(self):
        function=ast.parse('def decode(packet): pass').body[0]
        if 'type_params' not in function._fields:function._fields+=('type_params',)
        function.type_params=[ast.Name(id='Changed',ctx=ast.Load())]
        with self.assertRaisesRegex(ValueError,'Nonempty type parameters'):canonical_ast_dump(function)

    def test_half_mm_fields_reencode_with_exact_native_header_and_payload(self):
        old=packet();rgba,depth,team,origin=reader.fields(old,np)
        new,_=encode(rgba,depth,team,origin,compression_level=1)
        self.assertEqual(reader.decode(old),reader.decode(new))
        self.assertTrue(rgba.base.flags.writeable and depth.flags.writeable and team.base.flags.writeable)

    def test_bounded_reader_refuses_header_payload_trailing_and_zipbomb_corruption(self):
        old=packet()
        bad=[old[:15],old[:-1],old+b'x',b'BAD!'+old[4:],
            struct.pack('<4s6H',b'CLY1',2048,2048,0,0,2,0)+old[16:],
            struct.pack('<4s6H',b'CLY1',3,2,4095,0,2,0)+old[16:],
            struct.pack('<4s6H',b'CLY1',3,2,0,0,1,0)+old[16:]]
        codec=zlib.compressobj(6,zlib.DEFLATED,-15)
        bad.append(old[:16]+codec.compress(bytes(1000000))+codec.flush())
        for value in bad:
            with self.subTest(length=len(value)),self.assertRaises((ValueError,zlib.error)):
                reader.decode(value)


class PrefixTests(unittest.TestCase):
    def test_completed_prefix_hash_ignores_and_preserves_uncheckpointed_tails(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);data=root/'a.bin.partial';index=root/'a.idx.partial'
            p=packet();prefix=p+p;rows=b''.join(struct.pack('<qI',i*len(p),len(p))+hashlib.sha256(p).digest() for i in range(2))
            data.write_bytes(prefix+b'UNREAD-DATA-TAIL');index.write_bytes(rows+b'UNREAD-INDEX-TAIL')
            before_data,before_index=data.read_bytes(),index.read_bytes()
            result=subject.prefix_state(data,index,2,b'CLY1')
            self.assertEqual(result['prefix_sha256'],hashlib.sha256(prefix).hexdigest())
            self.assertEqual(result['index_prefix_sha256'],hashlib.sha256(rows).hexdigest())
            self.assertEqual(result['unread_data_tail_bytes'],16)
            self.assertEqual(data.read_bytes(),before_data);self.assertEqual(index.read_bytes(),before_index)
            data.write_bytes(b'X'+data.read_bytes()[1:])
            with self.assertRaisesRegex(ValueError,'packet changed'):subject.prefix_state(data,index,2,b'CLY1')

    def test_noncontiguous_completed_index_refuses(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=packet();data=root/'x';index=root/'i'
            data.write_bytes(p);index.write_bytes(struct.pack('<qI',1,len(p))+hashlib.sha256(p).digest())
            with self.assertRaisesRegex(ValueError,'extent'):subject.prefix_state(data,index,1,b'CLY1')

    def test_selected_packet_binds_actual_phase96_index_slot_before_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=packet();slot=96*8+3;digest=hashlib.sha256(p).hexdigest()
            (root/'k.bin.partial').write_bytes(p)
            index=root/'k.idx.partial';index.write_bytes(bytes(slot*44)+struct.pack('<qI',0,len(p))+bytes.fromhex(digest))
            retained=subject.RetainedPhase.__new__(subject.RetainedPhase)
            retained.bank=root;retained.before={'prefixes':{'k':{'prefix_bytes':len(p)}}}
            retained.by_identity={('k',3):dict(offset=0,packetBytes=len(p),slot=slot,sha256=digest)}
            self.assertEqual(retained.packet('k',3),p)
            index.write_bytes(bytes(slot*44)+struct.pack('<qI',1,len(p))+bytes.fromhex(digest))
            with self.assertRaisesRegex(RuntimeError,'physical index'):retained.packet('k',3)

    def test_fresh_writer_directory_refuses_existing_banks_without_truncation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'original';source.mkdir();out=root/'out';out.mkdir()
            bank=subject.fresh_bank_directory(out,source);protected=bank/'keep.bin.partial';protected.write_bytes(b'keep')
            with self.assertRaises(ValueError):subject.fresh_bank_directory(out,source)
            self.assertEqual(protected.read_bytes(),b'keep')
            nested=source/'child';nested.mkdir()
            with self.assertRaises(ValueError):subject.fresh_bank_directory(nested,source)


class ReplayTests(unittest.TestCase):
    def test_proxy_replays_readonly_fields_and_source96_identity_without_rgb(self):
        capture=NS(cases={'one':{}},phase=None,render=lambda:(_ for _ in ()).throw(AssertionError('RGB render')))
        retained=NS(rows=[dict(key='one',face=0)],packet=lambda key,face:packet())
        snapshots=[]
        def snapshot(cap,frame):snapshots.append(frame);cap.phase=frame
        proxy=subject.ReplayCapture(capture,retained,('one',),snapshot,np,reader.fields)
        with self.assertRaises(RuntimeError):proxy.stream_fields(lambda *a:None,mode='pbr2x')
        proxy.snapshot(96);seen=[]
        def consume(identity,rgba,depth,team,origin,metadata):
            self.assertFalse(rgba.flags.writeable or depth.flags.writeable or team.flags.writeable)
            self.assertTrue(rgba.base.flags.writeable and depth.base.flags.writeable and team.base.flags.writeable)
            seen.append((identity,origin,metadata))
        report=proxy.stream_fields(consume,mode='pbr2x')
        self.assertEqual(snapshots,[96]);self.assertEqual(seen[0][0],('one',96,0))
        self.assertEqual(seen[0][2]['phase'],96);self.assertFalse(report['rgb_rendered'])
        with self.assertRaises(ValueError):proxy.snapshot(96)

    def test_actual_phase_exporter_queue_spool_frozen_writer_close80banks(self):
        # Actual production codec/queue/spool/projector/Writer, fake Blender and
        # shadow-service IO. This is not the real48-Pillow/DLL shadow proof.
        fixture_spec=importlib.util.spec_from_file_location('replay_phase_fixture',HERE/'test_phase_export.py')
        fixture=importlib.util.module_from_spec(fixture_spec);fixture_spec.loader.exec_module(fixture)
        frozen=fixture.FROZEN.read_text();tree=ast.parse(frozen)
        nodes=[n for n in tree.body if (isinstance(n,ast.ClassDef) and n.name=='Writer')
            or (isinstance(n,ast.FunctionDef) and n.name=='sha')]
        namespace=dict(Path=Path,struct=struct,hashlib=hashlib)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(fixture.FROZEN),'exec'),namespace)
        WORK.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK) as folder:
            root=Path(folder);out=root/'out';out.mkdir();directory=subject.fresh_bank_directory(out,root/'old')
            cap=fixture.Capture();rows=[dict(key=key,face=face) for key in fixture.KEYS for face in range(8)]
            def old_packet(key,face):return encode(*fixture.raw_fields(key,face))[0]
            retained=NS(rows=rows,packet=old_packet)
            proxy=subject.ReplayCapture(cap,retained,fixture.KEYS,lambda c,f:c.snapshot(f),np,reader.fields)
            writers={key:namespace['Writer'](directory,key,0) for key in (*fixture.KEYS,*fixture.SHADOWS)}
            client=fixture.Client()
            try:
                with patch.dict(sys.modules,{'hybrid_batch':fixture.hybrid,'mathutils':NS(Matrix=fixture.Matrix)}):
                    receipt=fixture.PhaseExporter(proxy,writers,client,root/'spool').export_phase(0,96)
                self.assertEqual((receipt['render_packets'],receipt['shadow_packets']),(592,48))
                self.assertEqual(cap.snapshots,[96])
                for writer in writers.values():writer.finish(8)
                checked=subject.verify_banks(directory,retained,(*fixture.KEYS,*fixture.SHADOWS),fixture.SHADOWS,reader.decode)
                self.assertEqual((checked['banks'],checked['render_packets'],checked['shadow_packets']),(80,592,48))
                self.assertTrue(all(row.get('raw_exact',True) for row in checked['packets']))
                first=subject.closed_packet(directory,fixture.KEYS[0],0)
                self.assertEqual(reader.decode(first),reader.decode(old_packet(fixture.KEYS[0],0)))
                index=directory/(fixture.KEYS[0]+'.bin.idx');corrupt=bytearray(index.read_bytes())
                struct.pack_into('<q',corrupt,8,1);index.write_bytes(corrupt)
                with self.assertRaisesRegex(ValueError,'canonical'):subject.closed_index(directory,fixture.KEYS[0])
            finally:subject.close_resources(writers.items(),[])


class GateTests(unittest.TestCase):
    def test_close_attempts_all_owned_resources_and_preserves_primary(self):
        seen=[];errors=[];primary='original failure'
        def resource(name,fail=False):
            def close():
                seen.append(name)
                if fail:raise RuntimeError(name)
            return NS(close=close)
        subject.close_resources([('client',resource('client',True)),('oracle',resource('oracle',True)),
            ('writer',resource('writer'))],errors)
        self.assertEqual(seen,['client','oracle','writer']);self.assertEqual(len(errors),2)
        self.assertEqual(primary,'original failure')

    def test_budget_rejects_bool_and_above_three_half_gib(self):
        self.assertEqual(subject.validate_budget(7*2**29),7*2**29)
        for value in (True,0,-1,3.5,7*2**29+1):
            with self.subTest(value=value),self.assertRaises(RuntimeError):subject.validate_budget(value)

    def test_actual_entrypoint_gates_before_assets_and_contains_no_render_operator(self):
        source=(HERE/'phase_replay_probe.py').read_text();tree=ast.parse(source)
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        imports=[n.lineno for n in ast.walk(main) if isinstance(n,ast.Import) and any(a.name=='bpy' for a in n.names)]
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        first=lambda name:min(n.lineno for n in calls if isinstance(n.func,ast.Name) and n.func.id==name)
        for gate in ('pin_sources','ExecutionInputs','await_start','validate_budget'):
            self.assertLess(first(gate),min(imports))
        self.assertNotIn('bpy.ops.render',source)
        self.assertIn('NO_RGB_RENDER=True',source)
        self.assertIn('staged.StagedNativeCapture.snapshot',source)


if __name__=='__main__':unittest.main()
