"""Header and exact original hash controls; no Blender or production images."""
from dataclasses import asdict
import hashlib
import importlib.util
from pathlib import Path
import struct
from types import SimpleNamespace as NS
import unittest
import zlib

HERE=Path(__file__).resolve().parent
def module(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file);value=importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name]=value;spec.loader.exec_module(value);return value
subject=module("header_controls_subject","image_headers.py")
controls=module("header_controls_original","test_guard_cache.py")

def chunk(kind,data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
def png(width=2,height=3,*,extra=b""):
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,6,0,0,0))
        +extra+chunk(b"IDAT",zlib.compress((b"\0"+b"\0"*width*4)*height))+chunk(b"IEND",b""))
def jpeg(width=2,height=3,*,sof=0xc0,extra=b""):
    frame=struct.pack(">BHHB",8,height,width,3)+bytes((1,0x11,0,2,0x11,0,3,0x11,0))
    return b"\xff\xd8"+extra+bytes((255,sof))+struct.pack(">H",len(frame)+2)+frame+b"\xff\xda\x00\x02\x01\xff\xd9"

class Image:
    def __init__(self,data=None,pointer=1):
        data=png() if data is None else data
        self.pointer,self.name,self.source,self.type=pointer,"fixture","FILE","IMAGE"
        self.is_dirty,self.is_multiview,self.is_stereo_3d,self.use_multiview=False,False,False,False
        self.packed_file=NS(data=data,size=len(data));self.packed_files=[self.packed_file]
        self.colorspace_settings=NS(name="sRGB");self.dimensions=[2,3]
        self.block_size=False;self.size_reads=0;self.has_data=False;self.evictions=0
    def as_pointer(self):return self.pointer
    @property
    def size(self):
        self.size_reads+=1
        if self.block_size:raise AssertionError("Fastpath decoded image.size")
        self.has_data=True;return self.dimensions
    @property
    def channels(self):raise AssertionError("channels getter forbidden")
    @property
    def is_float(self):raise AssertionError("is_float getter forbidden")
    @property
    def pixels(self):raise AssertionError("pixels getter forbidden")
    def buffers_free(self):self.has_data=False;self.evictions+=1

def native():return controls.actual_native_helpers()
def proof():return dict(schema=subject.SCHEMA,logical_checks=246,unique_image_ids=170,
    source_guard_passed=True,source_ref="a"*40,blender_build="CONTROLLED_TEST_NOT_NATIVE_QUALIFICATION",
    main_identity=("fixture.blend",123))
def rows(image,native_module):
    p=subject.image_payload(image);value=native_module.sha_image(image)
    return [dict(pointer=i,native_size=list(image.size),original_sha256=value,
        proposed_sha256=subject.native_hash(p,native_module.c.digest),header=asdict(p.header),
        payload_sha256=p.sha256,payload_bytes=p.length,source=p.source,colorspace=p.colorspace,
        fallback_reason=None,mismatch=False) for i in range(1,171)]

class HeaderTests(unittest.TestCase):
    def test_supported_png_jpeg_headers(self):
        self.assertEqual(subject.parse_header(png()).size,[2,3])
        self.assertEqual(subject.parse_header(jpeg(43,17,sof=0xc2)).size,[43,17])
        self.assertEqual(subject.parse_header(jpeg()).format,"JPEG")
    def test_png_refuses_bad_crc_animation_duplicate_ihdr_truncation_and_dimensions(self):
        data=bytearray(png());data[20]^=1
        bad=[bytes(data),png(extra=chunk(b"acTL",struct.pack(">II",2,0))),
             png(extra=chunk(b"IHDR",struct.pack(">IIBBBBB",2,3,8,6,0,0,0))),
             png()[:-1],png(0,1),png(subject.MAX_DIMENSION+1,1),b"DDS "+b"\0"*128]
        for data in bad:
            with self.subTest(prefix=data[:16]),self.assertRaises(subject.UnsupportedHeader):subject.parse_header(data)
    def test_jpeg_refuses_modes_truncation_bounds_exif_and_dynamic_dimensions(self):
        bad=[jpeg()[:-1],jpeg(1,0),jpeg(sof=0xc3),b"\xff\xd8\xff\xe0\xff\xffabc\xff\xd9",
             jpeg(extra=b"\xff\xe1\x00\x08Exif\0\0"),jpeg(extra=b"\xff\xdc\x00\x04\x00\x01")]
        for data in bad:
            with self.subTest(data=data[:16]),self.assertRaises(subject.UnsupportedHeader):subject.parse_header(data)
    def test_parser_only_or_partial_mismatched_proofs_cannot_create_registry(self):
        image,n=Image(),native();r=rows(image,n)
        with self.assertRaises(ValueError):subject.VerifiedRegistry({},proof())
        for values in (r[:169],r+[r[0]]):
            with self.assertRaises(ValueError):subject.VerifiedRegistry.from_native_oracle(values,proof())
        r[0]["mismatch"]=True
        with self.assertRaises(ValueError):subject.VerifiedRegistry.from_native_oracle(r,proof())
        r=rows(image,n)
        for row in r:row["fallback_reason"]="unsupported_rna"
        with self.assertRaisesRegex(ValueError,"No supported"):
            subject.VerifiedRegistry.from_native_oracle(r,proof())
    def test_fast_formatter_exact_actual_sha_ast_and_zero_decoded_getters(self):
        image,n=Image(),native();expected=n.sha_image(image)
        registry=subject.VerifiedRegistry.from_native_oracle(rows(image,n),proof())
        image.block_size=True;before=image.size_reads
        formatter=subject.HeaderFormatter(n.sha_image,n.c.digest,registry,scene_identity=lambda:proof()["main_identity"])
        self.assertEqual(formatter(image),expected)
        self.assertEqual(image.size_reads,before)
        self.assertEqual((formatter.fast_calls,formatter.fallback_calls),(1,0))
        image.colorspace_settings.name="Non-Color";image.block_size=False
        expected=n.sha_image(image)
        self.assertEqual(formatter(image),expected)  # Changed metadata falls back to original.
        self.assertEqual(formatter.fallback_calls,1)
    def test_dirty_unseen_views_multipack_unknown_and_changedbytes_fallback_original(self):
        n=native();registry=subject.VerifiedRegistry.from_native_oracle(rows(Image(),n),proof())
        changes=[lambda i:setattr(i,"is_dirty",True),lambda i:setattr(i,"is_multiview",True),
            lambda i:i.packed_files.append(i.packed_file),lambda i:setattr(i,"source","GENERATED"),
            lambda i:setattr(i,"packed_file",NS(data=png(4,3),size=len(png(4,3))))]
        for change in changes:
            image=Image();change(image);calls=[]
            formatter=subject.HeaderFormatter(lambda i:calls.append(i) or "original",n.c.digest,registry,
                scene_identity=lambda:proof()["main_identity"])
            self.assertEqual(formatter(image),"original");self.assertEqual(calls,[image])
            self.assertEqual(formatter.fast_calls,0)
    def test_registry_is_typed_and_payload_metadata_cannot_be_mutated(self):
        n=native();registry=subject.VerifiedRegistry.from_native_oracle(rows(Image(),n),proof())
        with self.assertRaises(TypeError):registry.entries["bad"]=(1,None)
        with self.assertRaises(TypeError):subject.HeaderFormatter(n.sha_image,n.c.digest,{},scene_identity=lambda:0)
    def test_new_image_id_or_main_never_reuses_native_oracle(self):
        n=native();registry=subject.VerifiedRegistry.from_native_oracle(rows(Image(),n),proof())
        scene=[proof()["main_identity"]];calls=[]
        formatter=subject.HeaderFormatter(lambda i:calls.append(i) or "original",n.c.digest,registry,
            scene_identity=lambda:scene[0])
        self.assertEqual(formatter(Image(pointer=171)),"original")
        self.assertEqual(len(calls),1)
        scene[0]=("new.blend",123)
        with self.assertRaisesRegex(RuntimeError,"Main/scene"):formatter(Image())

if __name__=="__main__":unittest.main()
