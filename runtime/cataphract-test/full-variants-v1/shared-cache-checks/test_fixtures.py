"""Fixture codec/domain/early-refusal controls; never builds a full fixture."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('shared_cache_test_fixtures',HERE/'fixtures.py')
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


def rows(size=30):
    return {(part,face):dict(bytes=size,path='unused',sha256='0'*64)
            for part in subject.part_keys() for face in range(8)}


def manifest_value(directory):
    return dict(schema='cat-low-memory-packets/1',directory=str(directory),synthetic=False,
        scenarios=[dict(action='lance_walk',phases=[96],width=384,height=384,groundY=240)],
        packets=[dict(action='lance_walk',phase=96,face=face,part=part,
            file=f'{part}_{face}.bin',bytes=30,sha256='0'*64)
            for part in subject.part_keys() for face in range(8)])


class CodecTests(unittest.TestCase):
    def test_complete_native_catalog_counts_and_durations(self):
        actions=subject.action_catalog();parts=subject.part_keys()
        self.assertEqual(len(actions),17);self.assertEqual(sum(a['phases'] for a in actions),1504)
        self.assertEqual(len(parts),80)
        self.assertEqual(sum(p.startswith('core_') for p in parts),8)
        self.assertEqual(sum(p.startswith('horse_') for p in parts),6)
        self.assertEqual(sum(p.startswith('shield_') for p in parts),60)
        self.assertEqual(sum(p.startswith('shadow_') for p in parts),6)
        self.assertEqual(1504*8*80,962560)
        self.assertEqual(17*80*2,2720)
        for a in actions:
            phases=a['phases'];fps=40 if 'walk' in a['action'] or 'canter' in a['action'] else 20
            self.assertEqual(a['duration'],(phases-1 if 'death' in a['action'] else phases)/fps)
            self.assertEqual((a['width'],a['height'],a['pivotX'],a['groundY']),(32,32,16,16))
        changed=[a for a,b in zip(subject.action_catalog(True),actions) if a!=b]
        self.assertEqual(len(changed),1);self.assertEqual(changed[0]['action'],'lance_walk')
        self.assertEqual((changed[0]['width'],changed[0]['height'],changed[0]['groundY']),(384,384,240))

    def test_tiny_native_layer_uses_real_half_depth_header_and_raw_deflate(self):
        packet=subject.tiny_layer()
        self.assertEqual(struct.unpack('<4s6H',packet[:16]),(b'CLY1',1,1,4,4,2,0))
        raw=zlib.decompress(packet[16:],-15)
        self.assertEqual(len(raw),12)
        self.assertEqual(struct.unpack('<5eH',raw),(.5,.25,.125,1.,.5,30000))

    def test_two_native_shadow_canvases_are_complete_zero_alpha(self):
        for size in (32,384):
            packet=subject.zero_shadow(size)
            self.assertEqual(struct.unpack('<4s2H',packet[:8]),(b'CSH1',size,size))
            self.assertEqual(zlib.decompress(packet[8:],-15),bytes(size*size))
        for size in (0,1,64,2048,True,32.):
            with self.subTest(size=size),self.assertRaises(ValueError):subject.zero_shadow(size)

    def test_estimate_is_bounded_by_full_counts_and_rounds_native_allocation(self):
        value=subject.estimate_layout(rows())
        self.assertEqual(value['allocation_unit_bytes'],4096)
        self.assertLess(value['estimated_peak_new_allocation_bytes'],subject.LIMIT)
        self.assertEqual(value['tiny_bank_allocated_bytes']%4096,0)
        self.assertEqual(value['hybrid_new_bank_allocated_bytes']%4096,0)
        self.assertGreater(value['contingency_bytes'],0)
        with self.assertRaises(ValueError):subject.estimate_layout({})
        with self.assertRaises(ValueError):subject.estimate_layout(rows(),0)
        self.assertGreater(subject.estimate_layout(rows(64*2**20))['estimated_peak_new_allocation_bytes'],subject.LIMIT)
        self.assertEqual(subject._round_up(4097,4096),8192)


class MetadataTests(unittest.TestCase):
    def write_manifest(self,root,value):
        path=root/'manifest.json';path.write_text(json.dumps(value));return path

    def test_manifest_domain_and_duplicate_or_escape_refusals(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source=root/'source';source.mkdir()
            value=manifest_value(source);path=self.write_manifest(root,value)
            _,actual,parsed=subject._manifest(path)
            self.assertEqual(actual,source.resolve());self.assertEqual(len(parsed),640)
            for mutation in ('missing','duplicate','escape','same_file','wrong_phase','synthetic'):
                v=manifest_value(source)
                if mutation=='missing':v['packets'].pop()
                elif mutation=='duplicate':v['packets'][1]=dict(v['packets'][0])
                elif mutation=='escape':v['packets'][0]['file']='../escape.bin'
                elif mutation=='same_file':v['packets'][1]['file']=v['packets'][0]['file']
                elif mutation=='wrong_phase':v['packets'][0]['phase']=95
                else:v['synthetic']=True
                path.write_text(json.dumps(v))
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):subject._manifest(path)
        with self.assertRaises(ValueError):json.loads('{"a":1,"a":2}',object_pairs_hook=subject._unique)

    def test_root_aliases_existing_outputs_and_nonowned_paths_refuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);a=root/'tiny';b=root/'hybrid'
            actual=subject.validate_roots(a,b,owned_root=root)
            self.assertEqual(actual,(a.resolve(),b.resolve()))
            for x,y in ((a,a),(a,a/'nested'),(root.parent/'foreign',b)):
                with self.subTest(x=x,y=y),self.assertRaises(ValueError):
                    subject.validate_roots(x,y,owned_root=root)
            a.mkdir()
            with self.assertRaisesRegex(ValueError,'fresh'):subject.validate_roots(a,b,owned_root=root)

    def test_oversized_estimate_stops_before_source_hashes_or_output_creation(self):
        # Named OS boundaries only: no native allocation query or full source
        # corpus exists here. Exercise the production pre-write limit ordering.
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);tiny=root/'tiny';hybrid=root/'hybrid';source=root/'source';source.mkdir()
            fake_rows=rows(64*2**20)
            def parsed(path, *, with_pin=False):
                value=(source/'manifest.json',source,fake_rows)
                return (*value,{}) if with_pin else value
            with patch.object(subject,'validate_roots',return_value=(tiny,hybrid)),\
                 patch.object(subject,'_manifest',side_effect=parsed),\
                 patch.object(subject,'_allocation_unit',return_value=4096),\
                 patch.object(subject,'_verified_source_pins',side_effect=AssertionError('Source hash should not run')) as hashes:
                with self.assertRaisesRegex(ValueError,'estimate exceeds128MiB'):
                    subject.build(tiny,hybrid,source/'manifest.json')
                self.assertFalse(tiny.exists());self.assertFalse(hybrid.exists());hashes.assert_not_called()

    def test_freshness_refuses_before_reading_any_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);a=root/'a'
            with patch.object(subject,'_manifest',side_effect=AssertionError('Manifest should not be read')) as read:
                with self.assertRaises(ValueError):subject.build(a,a,root/'missing.json')
                read.assert_not_called()

    def test_manifest_drift_after_parse_refuses_before_output_creation(self):
        # The source hashing boundary changes only the manifest after the real
        # parser consumed its bytes. No packet files or complete fixture exist.
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source=root/'source';source.mkdir()
            manifest=self.write_manifest(root,manifest_value(source))
            tiny,hybrid=root/'tiny',root/'hybrid'
            def drift_then_pin(path,parsed_rows):
                path.write_bytes(path.read_bytes()+b' ')
                return [subject._pin(path)]
            with patch.object(subject,'validate_roots',return_value=(tiny,hybrid)),\
                 patch.object(subject,'_allocation_unit',return_value=4096),\
                 patch.object(subject.shutil,'disk_usage',return_value=SimpleNamespace(free=1000*2**30)),\
                 patch.object(subject,'_verified_source_pins',side_effect=drift_then_pin),\
                 patch.object(subject,'_write_bank',side_effect=RuntimeError('writer reached after stale manifest parse')) as writer:
                with self.assertRaisesRegex(ValueError,'Manifest changed since bounded parse'):
                    subject.build(tiny,hybrid,manifest)
                self.assertFalse(tiny.exists());self.assertFalse(hybrid.exists());writer.assert_not_called()

    def test_manifest_growth_is_read_with_an_explicit_byte_cap(self):
        # Named OS-read boundary: stat reports a small file, the read grows. The
        # real parser must reject its capped raw bytes before JSON allocation.
        requests=[]
        class Stream(io.BytesIO):
            def read(self,count=-1):
                requests.append(count);return super().read(count)
        class MemoryPath:
            def resolve(self):return self
            def is_file(self):return True
            def stat(self):return SimpleNamespace(st_size=64)
            def open(self,*args,**kwargs):return Stream(b' '*(subject.MANIFEST_LIMIT+1))
            def read_text(self,*args,**kwargs):
                with self.open('rb') as stream:return stream.read().decode()
        with patch.object(subject,'Path',return_value=MemoryPath()):
            with self.assertRaisesRegex(ValueError,'Bounded retained manifest bytes required'):
                subject._manifest('ignored OS boundary')
        self.assertEqual(requests,[subject.MANIFEST_LIMIT+1])

    def test_small_bank_writer_readback_has_real_index_offsets_and_packet_hashes(self):
        # Eight tiny slots are <1KiB of temporary format evidence, not a native
        # bank fixture or proof that NativeAssets accepts a complete catalog.
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);packet=subject.tiny_layer()
            row=subject._write_bank(root,'part',8,packet)
            data=(root/'part.bin').read_bytes();index=(root/'part.bin.idx').read_bytes()
            self.assertEqual(data,packet*8)
            self.assertEqual(struct.unpack('<4sI',index[:8]),(b'CIX1',8))
            self.assertEqual(row['data_sha256'],hashlib.sha256(data).hexdigest())
            self.assertEqual(row['index_sha256'],hashlib.sha256(index).hexdigest())
            for slot in range(8):
                at=8+slot*44;offset,length=struct.unpack('<qI',index[at:at+12])
                self.assertEqual((offset,length),(slot*len(packet),len(packet)))
                self.assertEqual(index[at+12:at+44],hashlib.sha256(packet).digest())


if __name__=='__main__':unittest.main()
