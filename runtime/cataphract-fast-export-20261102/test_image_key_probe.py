"""Small observer controls using original pure image-key/hash source methods."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


subject=load('image_key_probe_tested',HERE/'image_key_probe.py')
fixtures=load('image_key_fixtures',HERE/'test_image_headers.py')
original=load('image_key_original',ROOT/'art/cataphract/production/full_variants_20261028/image_reuse.py')


class Image(fixtures.Image):
    def __init__(self,*args,channels=4,is_float=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.alpha_mode='STRAIGHT';self.use_view_as_render=False;self.use_half_precision=True
        self.native_channels,self.native_float=channels,is_float
        self.channel_reads=self.float_reads=0
    @property
    def channels(self):self.channel_reads+=1;return self.native_channels
    @property
    def is_float(self):self.float_reads+=1;return self.native_float


def png16():
    return (b'\x89PNG\r\n\x1a\n'+fixtures.chunk(b'IHDR',struct.pack('>IIBBBBB',2,3,16,6,0,0,0))
        +fixtures.chunk(b'IDAT',zlib.compress((b'\0'+b'\0'*16)*3))+fixtures.chunk(b'IEND',b''))


class OracleTests(unittest.TestCase):
    def setUp(self):
        self.native=fixtures.native();self.Images=original.Images;self.main=['actor.blend',1]
        self.old=(self.native.sha_image,self.native.c.digest,self.Images.image)
    def observer(self):return subject.ImageKeyOracle(self.native,self.Images,fixtures.subject,lambda:tuple(self.main))
    def assert_restored(self,observer):
        self.assertIs(self.native.sha_image,self.old[0]);self.assertIs(self.native.c.digest,self.old[1])
        self.assertIs(self.Images.image,self.old[2]);self.assertEqual(observer.report()['retained_live_image_references'],0)
        json.dumps(observer.report(),allow_nan=False)

    def test_original_forwarding_native_keys_nested_buffer_policy_no_extra_decoded_getters(self):
        a,b=Image(pointer=1),Image(pointer=2);cache=self.Images();oracle=self.observer()
        with oracle:
            with fixtures.controls.policy.ScopedImageBuffers(self.native,self.Images):
                first=self.native.sha_image(a);second=self.native.sha_image(a)
                self.assertEqual(first,second)
                self.assertIs(cache.image(a),a)
                self.assertIs(cache.image(b),a)  # Original canonical method returns the first image.
        report=oracle.report();self.assert_restored(oracle)
        self.assertEqual((report['key_calls'],report['source_sha_calls']),(2,2))
        self.assertEqual((a.size_reads,a.channel_reads,a.float_reads),(3,1,1))
        self.assertEqual((b.size_reads,b.channel_reads,b.float_reads),(1,1,1))
        self.assertTrue(all(r['prediction_matches'] for r in report['native_keys'].values()))
        self.assertTrue(report['source_hashes']['1']['matches'])
        self.assertEqual(report['retained_encoded_payload_bytes'],0)
        self.assertEqual(report['fast_substitutions'],0)

    def test_png16_float_and_jpeg_byte_predictions_are_observed_against_native_fields(self):
        images=[Image(png16(),pointer=1,is_float=True),Image(fixtures.jpeg(),pointer=2)]
        oracle=self.observer();cache=self.Images()
        with oracle:
            for image in images:cache.image(image)
        self.assertTrue(oracle.keys['1']['native']['is_float'])
        self.assertFalse(oracle.keys['2']['native']['is_float'])
        self.assertTrue(all(v['prediction_matches'] for v in oracle.keys.values()))
        self.assert_restored(oracle)

    def test_native_key_mismatch_is_recorded_without_substitution(self):
        image=Image(channels=3,is_float=True);oracle=self.observer();cache=self.Images()
        with oracle:self.assertIs(cache.image(image),image)
        row=oracle.keys['1'];self.assertFalse(row['prediction_matches'])
        self.assertEqual(row['native']['channels'],3);self.assertTrue(row['native']['is_float'])
        self.assertEqual(row['proposed']['channels'],4);self.assertFalse(row['proposed']['is_float'])
        self.assert_restored(oracle)

    def test_unknown_dirty_multiview_and_null_keep_original_behavior_explicit(self):
        for change in (lambda i:setattr(i,'is_dirty',True),lambda i:setattr(i,'is_multiview',True),
                       lambda i:setattr(i,'packed_file',NS(data=b'DDS unknown',size=11))):
            image=Image();change(image);oracle=self.observer();cache=self.Images()
            with oracle:self.assertIs(cache.image(image),image)
            self.assertTrue(oracle.rows['1']['unsupported'])
            self.assertIsNone(oracle.keys['1']['prediction_matches']);self.assert_restored(oracle)
        oracle=self.observer()
        with oracle:self.assertIsNone(self.Images().image(None))
        self.assertEqual(oracle.unsupported_calls,1);self.assert_restored(oracle)

    def test_main_image_identity_and_interpretation_changes_refuse_and_restore(self):
        oracle=self.observer();cache=self.Images();image=Image()
        with self.assertRaisesRegex(RuntimeError,'Main changed'):
            with oracle:
                cache.image(image);self.main[1]=2;cache.image(image)
        self.assert_restored(oracle);self.main[1]=1
        oracle=self.observer();cache=self.Images()
        with self.assertRaisesRegex(RuntimeError,'identity recycled'):
            with oracle:cache.image(Image());cache.image(Image())
        self.assert_restored(oracle)
        oracle=self.observer();cache=self.Images();image=Image()
        with self.assertRaisesRegex(RuntimeError,'interpretation changed'):
            with oracle:cache.image(image);image.alpha_mode='PREMUL';cache.image(image)
        self.assert_restored(oracle)

    def test_primary_failure_preserved_helper_binding_tampering_and_caps(self):
        oracle=self.observer();primary=ValueError('constructor failure')
        with self.assertRaises(ValueError) as caught:
            with oracle:
                self.Images().image(Image());self.native.c.digest=lambda v:'changed';raise primary
        self.assertIs(caught.exception,primary);self.assertTrue(primary.__notes__)
        self.assert_restored(oracle)
        oracle=self.observer()
        with patch.object(subject,'MAX_IMAGES',1):
            with self.assertRaisesRegex(ValueError,'identity bound'):
                with oracle:self.Images().image(Image(pointer=1));self.Images().image(Image(pointer=2))
        self.assert_restored(oracle)

    def test_actual_pbr_bindings_match_original_canonical_map(self):
        cache=self.Images();a,b=Image(pointer=1),Image(pointer=2)
        cache.image(a);canonical=cache.image(b)
        material=NS(name='derived',node_tree=NS(nodes=[NS(type='TEX_IMAGE',name='Color',image=canonical)]))
        capture=NS(images=cache,materials={1:material})
        self.assertEqual(subject.native_bindings(capture)[0]['image'],1)
        material.node_tree.nodes[0].image=b
        with self.assertRaisesRegex(RuntimeError,'binding differs'):subject.native_bindings(capture)

    def test_entry_from_repo_cwd_local_path_before_gate_and_no_asset_operations(self):
        saved=list(sys.path);saved_cwd=Path.cwd();marker=RuntimeError('STOP before assets')
        def gate(_):
            self.assertEqual(sys.path[0],str(HERE));self.assertEqual(Path.cwd(),ROOT)
            raise marker
        argv=['blender','--','--start-token','unused','--out','unused','--scratch','unused','--source-ref','a'*40]
        try:
            os.chdir(ROOT)
            with patch.dict(sys.modules,assembly_probe=NS(await_budget=gate)),patch.object(sys,'argv',argv):
                with self.assertRaises(RuntimeError) as caught:subject.main()
            self.assertIs(caught.exception,marker)
        finally:os.chdir(saved_cwd);sys.path[:]=saved
        tree=ast.parse((HERE/'image_key_probe.py').read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        execution=next(n.lineno for n in calls if ast.unparse(n.func)=='ExecutionInputs')
        for node in ast.walk(main):
            if isinstance(node,ast.Import) and any(a.name in ('bpy','selective') for a in node.names):
                self.assertLess(execution,node.lineno)
        self.assertFalse(any(ast.unparse(n.func).endswith(('.snapshot','.render','save_as_mainfile')) for n in calls))
        encoded=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='encoded_metadata')
        self.assertFalse(any(n.attr in ('size','channels','is_float','pixels') and
                             isinstance(n.value,ast.Name) and n.value.id=='image'
                             for n in ast.walk(encoded) if isinstance(n,ast.Attribute)))


if __name__=='__main__':unittest.main()
