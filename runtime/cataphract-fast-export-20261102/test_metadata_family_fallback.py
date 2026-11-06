"""Real metadata scope dispatch; fake packed/image/original native boundaries."""
import ast
import importlib.util
import struct
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
sys.path.insert(0,str(ROOT/'runtime/cataphract-fast-export-20261102'))
spec=importlib.util.spec_from_file_location('target_family_candidate',HERE/'metadata_family_fallback.py')
target=importlib.util.module_from_spec(spec);spec.loader.exec_module(target)
from metadata_option import MetadataOption
from native_image_metadata import NativeImageMetadataScope
import image_headers


def png(color=6):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2000,2000,8,color,0,0,0))+chunk(b'tEXt',b'a'*111564)+chunk(b'IDAT',b'x')+chunk(b'IEND',b'')


class Family(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=MetadataOption(ROOT/'_work/cataphract-fast-export-20261102/image_key_oracle_20261103T064321Z/numeric/ORACLE.json',work_root=ROOT/'_work').catalog

    def setUp(self):
        self.data=png();self.assertEqual(len(self.data),target.PAYLOAD_BYTES)
        self.original_calls=[]
        def source(image):self.original_calls.append(('sha',image.as_pointer()));return tuple(image.size)
        def cached(cache,image):
            self.original_calls.append(('key',image.as_pointer()));cache.keys[image.as_pointer()]=tuple(image.size);return image
        self.native=NS(sha_image=source,c=NS(digest=lambda value:'fast'))
        self.images=type('Images',(),{'image':cached})
        self.scope=NativeImageMetadataScope(self.native,self.images,image_headers,self.catalog,decoder=self.catalog.decoder,identity=lambda:'one-owned-main')
        self.scope.__enter__();self.addCleanup(self.scope.__exit__,None,None,None)
        self.fallback=target.TargetOriginalGetters(self.scope);self.addCleanup(self.fallback.close)
        # Only packed-native/hash boundary is synthetic. Production hashlib remains unchanged.
        self.hash=patch.object(target.hashlib,'sha256',side_effect=lambda data:NS(hexdigest=lambda:target.PAYLOAD_SHA if data==self.data else 'f'*64))
        self.hash.start();self.addCleanup(self.hash.stop)

    def image(self,pointer=1,name=None,data=None):
        owner=self;payload=self.data if data is None else data
        class Image:
            size_reads=0
            @property
            def size(self):self.size_reads+=1;return (2000,2000)
            def as_pointer(self):return pointer
        image=Image();image.name=target.FAMILY if name is None else name;image.session_uid=pointer
        image.source='FILE';image.type='IMAGE';image.is_dirty=False;image.has_data=False
        image.is_multiview=image.is_stereo_3d=image.use_multiview=False
        image.packed_file=NS(size=len(payload),data=payload);image.packed_files=[image.packed_file]
        image.colorspace_settings=NS(name='sRGB');image.alpha_mode='STRAIGHT';image.use_view_as_render=False;image.use_half_precision=True
        return image

    def test_target_dispatches_exact_existing_original_paths_and_restores_instance(self):
        cache=NS(keys={},canonical={},reused=0)
        for color in (2,6): # PNG RGB and RGBA both decode to qualified native four channels.
            self.data=png(color);image=self.image(color)
            self.assertEqual(self.native.sha_image(image),(2000,2000))
            self.assertIs(self.images.image(cache,image),image);self.assertEqual(image.size_reads,2)
        self.assertEqual(self.original_calls,[('sha',2),('key',2),('sha',6),('key',6)])
        report=self.fallback.close(cache_keys=cache.keys)
        self.assertEqual((report['hits'],report['unique_image_ids'],report['source_key_count']),(4,2,2))
        self.assertTrue(report['method_restored']);self.assertNotIn('metadata',vars(self.scope))

    def test_other_names_including_original_alias_keep_existing_fast_path(self):
        image=self.image(name='Original_Hoplite_Chi_Rho.001')
        self.assertEqual(self.native.sha_image(image),'fast')
        cache=NS(keys={},canonical={},reused=0);self.assertIs(self.images.image(cache,image),image)
        self.assertEqual(image.size_reads,0);self.assertEqual(self.original_calls,[])
        self.assertEqual(self.fallback.hits,0);self.assertEqual(self.scope.key_fast,1)

    def test_payload_and_tenth_id_refuse_before_original_getters(self):
        bad=self.image(data=self.data[:-1]+b'!')
        with self.assertRaisesRegex(RuntimeError,'packed bytes'):self.native.sha_image(bad)
        self.assertEqual(bad.size_reads,0);self.assertEqual(self.original_calls,[])
        for pointer in range(1,10):self.native.sha_image(self.image(pointer,name=target.FAMILY+'.'+str(pointer)))
        tenth=self.image(10)
        with self.assertRaisesRegex(RuntimeError,'nine unique'):self.native.sha_image(tenth)
        self.assertEqual(tenth.size_reads,0);self.assertEqual(len(self.original_calls),9)

    def test_foreign_method_refuses_after_restoring_and_worker_lifecycle_is_explicit(self):
        original=self.fallback.original;self.scope.metadata=lambda image:None
        with self.assertRaisesRegex(RuntimeError,'original restored'):self.fallback.close()
        self.assertEqual(self.scope.metadata,original)
        tree=ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
        calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)]
        install=next(n for n in calls if isinstance(n.func,ast.Name)and n.func.id=='TargetOriginalGetters')
        activate=next(n for n in calls if isinstance(n.func,ast.Attribute)and n.func.attr=='activate')
        capture=next(n for n in calls if isinstance(n.func,ast.Name)and n.func.id=='create_capture')
        close=next(n for n in calls if isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)and n.func.value.id=='target_getters'and n.func.attr=='close')
        finish=next(n for n in calls if isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)and n.func.value.id=='metadata'and n.func.attr=='finish')
        self.assertLess(activate.lineno,install.lineno);self.assertLess(install.lineno,capture.lineno);self.assertLess(close.lineno,finish.lineno)


if __name__=='__main__':unittest.main()
