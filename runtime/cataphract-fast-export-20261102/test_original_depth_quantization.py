"""Tiny original-depth selector controls; no render, bank or quality claim.

The ON oracle is the actual hard-pinned frozen encoder. The OFF oracle is the
actual immutable F64 encoder from Git, read once per module through its bounded
reader. All arrays are scalar or a few dozen pixels.
"""
from fractions import Fraction
import hashlib
from pathlib import Path
import struct
import sys
from types import ModuleType
import unittest
import zlib

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=next(parent for parent in HERE.parents
          if (parent/'runtime/cataphract-fast-export-20261102/native_packet.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
from execution_inputs import git_blob
from native_packet_read import decode,fields as decoded_fields


def load(name,raw,filename):
    module=ModuleType(name);module.__file__=str(filename);sys.modules[name]=module
    exec(compile(raw,str(filename),'exec'),module.__dict__)
    return module


FROZEN=ROOT/'art/cataphract/production/full_variants_20261028/layer_packet.py'
FROZEN_RAW=FROZEN.read_bytes()
assert hashlib.sha256(FROZEN_RAW).hexdigest()=='c54e43489620162eb232424c8bf45f1572bcb2d1b3a26702b879ce15b3794299'
frozen=load('actual_frozen_depth_encoder',FROZEN_RAW,FROZEN)
BASELINE_REF='aeafe5f13d22b9966dbbd5c32e16144c275a3597'
BASELINE_PATH='runtime/cataphract-fast-export-20261102/native_packet.py'
BASELINE_RAW=git_blob(ROOT,BASELINE_REF,BASELINE_PATH)
assert len(BASELINE_RAW)==3174 and hashlib.sha256(BASELINE_RAW).hexdigest()==(
    '3dd61be2ab093e4a058b59635baa6b3231321cf51fd4d63c32e56c2e262bf0ed')
baseline=load('actual_prior_f64_depth_encoder',BASELINE_RAW,str(FAST/'native_packet.py')+'@'+BASELINE_REF)
candidate=load('original_depth_selector_under_test',(HERE/'native_packet.py').read_bytes(),HERE/'native_packet.py')
DTYPE=np.dtype([('fields','<f2',(5,)),('depth','<u2')])


def pixels(packet):
    header,raw=decode(packet)
    _,width,height,*_=struct.unpack('<4s6H',header)
    return np.frombuffer(raw,DTYPE).reshape(height,width)


def table():
    result=[]
    for value in (.0005,.0625,.1875,1.0005,29.5625,29.6825,29.6875,65.5335):
        centre=np.float32(value)
        result.extend((np.nextafter(centre,np.float32(-np.inf)),centre,
                       np.nextafter(centre,np.float32(np.inf))))
    return np.array(result,np.float32)


def scene_fields():
    rgba=np.zeros((6,8,4),np.float32)
    rgba[1:5,1:7]=(.125,.0625,.03125,.5)
    depth=np.full((6,8),np.nan,np.float32);depth[1:5,1:7]=table().reshape(4,6)
    rgba[2,3]=0;depth[2,3]=np.nan
    return rgba,depth,rgba[:,:,3]*np.float32(.5)


class Tests(unittest.TestCase):
    def test_known_artificial_half_tie_on29682_off29683(self):
        depth=np.array([[29.6825008392334]],np.float32)
        rgba=np.array([[[.125,.0625,.03125,1.]]],np.float32)
        team=np.array([[.25]],np.float32)
        self.assertEqual(int(candidate.quantize_depth_mm(depth,original_facing_groups=True)[0,0]),29682)
        self.assertEqual(int(candidate.quantize_depth_mm(depth)[0,0]),29683)
        self.assertEqual(int(candidate.quantize_depth_mm(depth,original_facing_groups=False)[0,0]),29683)
        self.assertEqual(int(pixels(candidate.encode(rgba,depth,team,original_facing_groups=True)[0])['depth'][0,0]),29682)
        self.assertEqual(int(pixels(candidate.encode(rgba,depth,team)[0])['depth'][0,0]),29683)

    def test_tiny_ulp_table_on_all_packet_bytes_and_decoded_fields_match_frozen(self):
        source=scene_fields();origin=(7,13)
        expected=frozen.encode(*source,origin=origin)
        actual=candidate.encode(*source,origin=origin,original_facing_groups=True)
        self.assertEqual(actual,expected)
        self.assertEqual(decode(actual[0]),decode(expected[0]))
        a,b=decoded_fields(actual[0],np),decoded_fields(expected[0],np)
        for left,right in zip(a[:3],b[:3]):np.testing.assert_array_equal(left,right)
        self.assertEqual(a[3],b[3]);self.assertEqual(a[3],(8,14))
        packed=pixels(actual[0])
        self.assertEqual(int(packed['depth'][1,2]),65535)
        self.assertEqual(int(np.count_nonzero(packed['fields'][:,:,3]==0)),1)

    def test_default_and_explicit_false_entire_packet_info_match_immutable_f64(self):
        source=scene_fields();origin=(11,17)
        expected=baseline.encode(*source,origin=origin)
        self.assertEqual(candidate.encode(*source,origin=origin),expected)
        self.assertEqual(candidate.encode(*source,origin=origin,original_facing_groups=False),expected)
        values=table()
        ideal=np.array([min(65534,max(0,round(Fraction(float(value))*1000)))for value in values],np.uint16)
        np.testing.assert_array_equal(candidate.quantize_depth_mm(values),ideal)
        np.testing.assert_array_equal(candidate.quantize_depth_mm(values,original_facing_groups=False),
                                      baseline.quantize_depth_mm(values))

    def test_lossless_compression_levels_change_only_transport_in_both_modes(self):
        source=scene_fields();origin=(3,5)
        for on in (False,True):
            options=dict(original_facing_groups=True)if on else{}
            expected,info=candidate.encode(*source,origin=origin,**options)
            self.assertEqual(candidate.encode(*source,origin=origin,compression_level=6,**options),(expected,info))
            if on:self.assertEqual(expected,frozen.encode(*source,origin=origin)[0])
            for level in (1,3,6):
                with self.subTest(on=on,level=level):
                    packet,actual_info=candidate.encode(*source,origin=origin,compression_level=level,**options)
                    self.assertEqual(packet[:16],expected[:16])
                    self.assertEqual(zlib.decompress(packet[16:],-15),zlib.decompress(expected[16:],-15))
                    self.assertEqual(actual_info['bytes'],len(packet))
                    self.assertEqual({key:value for key,value in actual_info.items()if key!='bytes'},
                                     {key:value for key,value in info.items()if key!='bytes'})

    def test_exact_bool_and_compression_refuse_before_any_array_conversion(self):
        class NoArrays:
            def __array__(self,*args,**kwargs):raise AssertionError('Refused selection reached array conversion')
        source=NoArrays()
        for invalid in (None,0,1,'true',np.bool_(True),np.int64(1),[],{}):
            with self.subTest(flag=invalid):
                with self.assertRaises(ValueError):candidate.quantize_depth_mm(source,original_facing_groups=invalid)
                with self.assertRaises(ValueError):candidate.encode(source,source,source,original_facing_groups=invalid)
        for level in (True,False,None,np.int64(1),1.,'6',0,2,4,7):
            for on in (False,True):
                with self.subTest(level=level,on=on),self.assertRaises(ValueError):
                    candidate.encode(source,source,source,compression_level=level,original_facing_groups=on)

    def test_float32_source_nonfinite_rejection_clipping_and_input_immutability(self):
        source=np.array([-1.,0.,29.6825008392334,65.534,70.],np.float64)
        before=source.tobytes()
        for on in (False,True):
            options=dict(original_facing_groups=True)if on else{}
            actual=candidate.quantize_depth_mm(source,**options)
            np.testing.assert_array_equal(actual,candidate.quantize_depth_mm(source.astype(np.float32),**options))
            self.assertEqual(actual.dtype,np.uint16)
            self.assertEqual((int(actual[0]),int(actual[1]),int(actual[-1])),(0,0,65534))
            for invalid in (np.nan,np.inf,-np.inf):
                with self.subTest(on=on,invalid=invalid),self.assertRaises(AssertionError):
                    candidate.quantize_depth_mm(invalid,**options)
        self.assertEqual(source.tobytes(),before)


if __name__=='__main__':unittest.main()
