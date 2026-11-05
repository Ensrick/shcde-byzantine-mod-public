"""Bounded wire/fake-backend controls; no Blender, DLL load or C build."""
import ast
import hashlib
import importlib.util
import io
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
spec=importlib.util.spec_from_file_location("shadow_service_subject",HERE/"shadow_service.py")
service=importlib.util.module_from_spec(spec);sys.modules[spec.name]=service;spec.loader.exec_module(service)
JOB=4*1024**3


def packet(width=16,height=16,value=0):
    compressor=zlib.compressobj(6,zlib.DEFLATED,-15)
    return struct.pack("<4s2H",b"CSH1",width,height)+compressor.compress(bytes([value])*width*height)+compressor.flush()


def wire(sequence=1,groups=None,width=16,height=16):
    if groups is None:
        groups=[(63,np.array([[32,32],[64,32],[32,64]],dtype="<i4"),np.array([[0,1,2]],dtype="<i4"))]
    descriptors=[(mask,len(points),len(triangles),0) for mask,points,triangles in groups]
    payload=b"".join(points.tobytes()+triangles.tobytes() for _,points,triangles in groups)
    return (service.REQUEST.pack(b"SHQ1",1,0,sequence,width,height,len(groups),len(payload))
        +b"".join(service.DESCRIPTOR.pack(*d) for d in descriptors)+payload)


class StreamTests(unittest.TestCase):
    def test_valid_duplicate_mask_geometry_merges_without_requantizing(self):
        p=np.array([[32,-10],[64,32],[32,64]],dtype="<i4");t=np.array([[0,1,2]],dtype="<i4")
        data=wire(groups=[(63,p,t),(63,p+3,t)])
        request=service.read_request(io.BytesIO(data),job_bytes=JOB)
        before=bytes(request.geometry)
        groups=service.grouped_geometry(request)
        self.assertEqual(len(groups),1);self.assertEqual(groups[0][0],63)
        np.testing.assert_array_equal(groups[0][1],np.vstack((p,p+3)))
        np.testing.assert_array_equal(groups[0][2],[[0,1,2],[3,4,5]])
        self.assertEqual(bytes(request.geometry),before)
        self.assertEqual(groups[0][1].dtype,np.dtype("<i4"))

    def test_bad_headers_or_descriptors_refuse_before_body_read(self):
        class Count(io.BytesIO):
            def readinto(self,view):
                if self.tell()>=self.limit:self.fail_read=True;raise AssertionError("Body read before complete validation")
                return super().readinto(view)
        headers=[(b"BAD!",1,0,1,16,16,1,36),(b"SHQ1",2,0,1,16,16,1,36),
            (b"SHQ1",1,1,1,16,16,1,36),(b"SHQ1",1,0,1,513,16,1,36),
            (b"SHQ1",1,0,1,16,16,1025,36),(b"SHQ1",1,0,1,16,16,1,2**63)]
        for header in headers:
            stream=Count(service.REQUEST.pack(*header));stream.limit=service.REQUEST.size
            with self.subTest(header=header),self.assertRaises(ValueError):service.read_request(stream,job_bytes=JOB)
            self.assertEqual(stream.tell(),service.REQUEST.size)
        bad=[(0,3,1,0),(64,3,1,0),(63,0,1,0),(63,3,0,0),(63,3,1,1),
             (1,3,1,0),(63,service.MAX_VERTICES+1,1,0)]
        for descriptor in bad:
            stream=Count(service.REQUEST.pack(b"SHQ1",1,0,1,16,16,1,36)+service.DESCRIPTOR.pack(*descriptor))
            stream.limit=service.REQUEST.size+service.DESCRIPTOR.size
            with self.subTest(descriptor=descriptor),self.assertRaises(ValueError):service.read_request(stream,job_bytes=JOB)
            self.assertEqual(stream.tell(),stream.limit)

    def test_truncated_header_table_body_and_topology_fail(self):
        data=wire()
        for truncated in (data[:3],data[:service.REQUEST.size+3],data[:-1]):
            with self.assertRaises(EOFError):service.read_request(io.BytesIO(truncated),job_bytes=JOB)
        p=np.array([[0,0],[1,0],[0,1]],dtype="<i4")
        for t in (np.array([[-1,1,2]],dtype="<i4"),np.array([[0,1,3]],dtype="<i4")):
            req=service.read_request(io.BytesIO(wire(groups=[(63,p,t)])),job_bytes=JOB)
            with self.assertRaisesRegex(ValueError,"topology"):service.grouped_geometry(req)
        with self.assertRaisesRegex(ValueError,"Job cap"):
            service.read_request(io.BytesIO(data),job_bytes=1024)

    def test_partial_stream_reads_writes_and_clean_eof(self):
        class Partial(io.BytesIO):
            def readinto(self,view):return super().readinto(view[:3])
        self.assertEqual(service.read_exact(Partial(b"abcdefgh"),8),b"abcdefgh")
        self.assertIsNone(service.read_exact(io.BytesIO(),32,allow_eof=True))
        class PartialWrite(io.BytesIO):
            def write(self,data):return super().write(data[:3])
        out=PartialWrite();service.write_all(out,b"abcdefgh");self.assertEqual(out.getvalue(),b"abcdefgh")
        with self.assertRaises(ValueError):service.read_exact(io.BytesIO(),service.MAX_REQUEST_BYTES+1)

    def test_one_backend_call_per_face_and_six_versioned_packets(self):
        calls=[]
        def render(request):
            calls.append(request.sequence)
            service.grouped_geometry(request)
            return [packet(request.width,request.height,index) for index in range(6)]
        out=io.BytesIO();service.serve(io.BytesIO(wire()+wire(sequence=2)),out,NS(render=render),job_bytes=JOB)
        self.assertEqual(calls,[1,2])
        answer=io.BytesIO(out.getvalue())
        for sequence in (1,2):
            head=service.RESPONSE.unpack(service.read_exact(answer,service.RESPONSE.size))
            self.assertEqual(head[:7],(b"SHO1",1,0,sequence,16,16,6))
            lengths=service.LENGTHS.unpack(service.read_exact(answer,service.LENGTHS.size))
            packets=[bytes(service.read_exact(answer,n)) for n in lengths]
            self.assertEqual(sum(lengths),head[-1]);service.validate_packets(packets,16,16)
        self.assertEqual(answer.read(),b"")
        with self.assertRaisesRegex(ValueError,"sequence"):
            service.serve(io.BytesIO(wire(sequence=2)),io.BytesIO(),NS(render=render),job_bytes=JOB)
        self.assertEqual(calls,[1,2])

    def test_packet_inflation_trailing_data_alpha_and_header_bounds(self):
        good=packet();service.validate_packets([good]*6,16,16)
        for bad in (packet(width=17),packet(value=150),good+b"trailing",good[:-1],b"CSH1"+b"\0"*4,
                    good+b"\0"*service.max_packet_bytes(16,16)):
            with self.subTest(length=len(bad)),self.assertRaises((ValueError,zlib.error)):
                service.validate_packets([bad]*6,16,16)
        with self.assertRaises(ValueError):service.validate_packets([good]*5,16,16)


class SourceReceiptTests(unittest.TestCase):
    def test_exact_original_encoder_ast_and_lazy_native_imports(self):
        original=HERE.parent/"cataphract-export-speed-20261029/shadow_union_worker.py"
        tree=ast.parse(original.read_text());expected=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="encode")
        tree=ast.parse((HERE/"shadow_service.py").read_text())
        actual=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=="encode")
        self.assertEqual(ast.dump(actual,include_attributes=False),ast.dump(expected,include_attributes=False))
        for node in tree.body:
            if isinstance(node,ast.Import):self.assertFalse(any(n.name in ("numpy","PIL","bpy") for n in node.names))
            if isinstance(node,ast.ImportFrom):self.assertNotIn(node.module,("numpy","PIL","bpy"))
        self.assertEqual(service.READY.size,92)

    def test_build_receipt_hashes_and_path_contract_without_loading_dll(self):
        root=service.ROOT/"_work/cataphract-fast-export-20261102/shadow-service-tests"
        root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root,prefix="receipt-") as temp:
            folder=Path(temp);dll=folder/"shadow_batch.dll";dll.write_bytes(b"fake DLL is never loaded")
            manifest=folder/"BUILD.json"
            sources={name:hashlib.sha256((HERE/"native_shadow"/name).read_bytes()).hexdigest()
                     for name in ("batch.c","pillow_polygon.inc","LICENSE.Pillow","build.py")}
            receipt=dict(owner="runtime/cataphract-fast-export-20261102/native_shadow",success=True,
                         environment_unchanged=True,source_sha256=sources,binary_sha256=hashlib.sha256(dll.read_bytes()).hexdigest())
            manifest.write_text(json.dumps(receipt));expected=service.verify_build(dll,manifest)
            self.assertEqual(expected[0],hashlib.sha256(dll.read_bytes()).digest())
            receipt["success"]=False;manifest.write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):service.verify_build(dll,manifest)
            receipt["success"]=True;receipt["source_sha256"]["batch.c"]="0"*64
            manifest.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError,"source changed"):service.verify_build(dll,manifest)
            receipt["source_sha256"]=sources.copy();receipt["source_sha256"]["batch.c"]=hashlib.sha256((HERE/"native_shadow/batch.c").read_bytes()).hexdigest()
            manifest.write_text(json.dumps(receipt));dll.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"DLL hash"):service.verify_build(dll,manifest)

    def test_backend_abi_is_checked_before_ready_without_native_code(self):
        for abi in (service.ABI,service.ABI-1):
            fake=NS(Rasterizer=lambda dll:NS(library=NS(shadow_abi=lambda:abi)),BinaryUnion=object)
            spec=NS(loader=NS(exec_module=lambda module:None))
            with patch.object(service,"verify_build",return_value=(b"a"*32,b"b"*32)),\
                    patch.object(service,"activate_shadow_runtime",return_value=dict(fake_runtime=True)),\
                    patch.object(service.importlib.util,"spec_from_file_location",return_value=spec),\
                    patch.object(service.importlib.util,"module_from_spec",return_value=fake):
                if abi==service.ABI:
                    backend=service.NativeShadowBackend("explicit.dll","BUILD.json")
                    self.assertEqual(backend.dll_sha,b"a"*32)
                else:
                    with self.assertRaisesRegex(ValueError,"ABI"):service.NativeShadowBackend("explicit.dll","BUILD.json")


if __name__=="__main__":unittest.main()
