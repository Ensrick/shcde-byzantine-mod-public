"""Bounded native CPU shadow service; importing this module needs stdlib only.

One request is one projected/quantized face for all six memberships. Backend
imports happen only in the owned NP/Pillow child, never in the Blender client.
"""
import argparse
import ctypes
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import sys
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
VERSION=1
ABI=0x00010001
REQUEST=struct.Struct("<4sHHIIIIQ")
RESPONSE=REQUEST
DESCRIPTOR=struct.Struct("<IIII")
READY=struct.Struct("<4sHHIQQ32s32s")
LENGTHS=struct.Struct("<6I")
MAX_DIMENSION=640  # Death canvases; the native raster itself allows 6144.
MAX_GROUPS=1024
MAX_VERTICES=2_000_000
MAX_TRIANGLES=4_000_000
MAX_REQUEST_BYTES=128*1024*1024
MAX_MASK_BYTES=128*1024*1024
DEFAULT_MAX_JOB_BYTES=11*1024**3//2
RUNTIME_LOCK_SHA256='ba28a5c7973682d9cc8744773b2fd4b6869c8036a1e4a74fb7b636cf8b1a17bc'


def runtime_spec():
    """Stdlib-only closed package check; never imports Pillow into the caller."""
    lock=HERE/'SHADOW_RUNTIME_LOCK.json'
    with lock.open('rb') as stream:raw=stream.read(65537)
    if len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=RUNTIME_LOCK_SHA256:
        raise ValueError('Shadow runtime lock SHA mismatch')
    value=json.loads(raw)
    if (value.get('schema')!='cat-shadow-runtime-lock/1' or value.get('python')!=[3,12]
            or value.get('pillow')!='12.3.0' or value.get('numpy')!='2.3.5'):
        raise ValueError('Pinned shadow runtime versions differ')
    root=ROOT/value['package_root'];work=ROOT/'_work'
    if root.resolve()!=root or not root.is_relative_to(work) or root==work:
        raise ValueError('Shadow package must stay in its owned work prefix')
    files=value['files']
    if type(files) is not list or not 1<=len(files)<=256:
        raise ValueError('Bounded shadow package census required')
    expected=set();expected_dirs=set();total=0
    for entry in files:
        relative=entry['path'];parts=relative.split('/')
        if (type(relative) is not str or any(part in ('','.','..') or '\\' in part or ':' in part for part in parts)
                or relative in expected or relative.endswith('.pyc') or '__pycache__' in parts):
            raise ValueError('Unsafe or duplicate shadow package member')
        expected.add(relative);path=root.joinpath(*parts);before=path.lstat()
        expected_dirs.update('/'.join(parts[:index]) for index in range(1,len(parts)))
        if (not stat.S_ISREG(before.st_mode) or getattr(before,'st_file_attributes',0)&0x400
                or path.resolve()!=path or before.st_size!=entry['bytes']):
            raise ValueError('Shadow package file identity/size differs: '+relative)
        total+=before.st_size
        with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        after=path.stat()
        if (digest!=entry['sha256'] or (before.st_ino,before.st_size,before.st_mtime_ns)!=
                (after.st_ino,after.st_size,after.st_mtime_ns) or total>32*1024**2):
            raise ValueError('Shadow package payload changed: '+relative)
    actual=set();walked=0
    for path in root.rglob('*'):
        walked+=1
        if walked>len(expected)+len(expected_dirs):raise ValueError('Closed shadow package census bound exceeded')
        info=path.lstat()
        if path.is_symlink() or getattr(info,'st_file_attributes',0)&0x400:
            raise ValueError('Redirected shadow package member')
        relative=path.relative_to(root).as_posix()
        if stat.S_ISDIR(info.st_mode):
            if relative not in expected_dirs:raise ValueError('Unexpected shadow package census directory')
        elif stat.S_ISREG(info.st_mode):
            if relative not in expected:raise ValueError('Unexpected shadow package census file')
            actual.add(relative)
        else:raise ValueError('Nonregular shadow package census member')
    if actual!=expected:raise ValueError('Closed shadow package census changed')
    return dict(manifest_sha256=RUNTIME_LOCK_SHA256,package_root=str(root),pillow=value['pillow'],
        numpy=value['numpy'],python=value['python'],interpreter=value['interpreter'],files=len(files),bytes=total)


def activate_shadow_runtime():
    """Fresh service child only; parent imports/environment remain untouched."""
    info=runtime_spec();root=Path(info['package_root'])
    if (list(sys.version_info[:2])!=info['python'] or sys.platform!='win32' or struct.calcsize('P')!=8
            or Path(sys.executable).resolve()!=Path(info['interpreter']).resolve()):
        raise ValueError('Exact frozen CPython3.12 x64 shadow interpreter required')
    if 'PIL' in sys.modules:
        raise ValueError('Pillow was imported before the owned shadow runtime gate')
    sys.path.insert(0,str(root))
    import PIL
    from PIL import Image
    import numpy as np
    if (PIL.__version__!=info['pillow'] or getattr(Image.core,'PILLOW_VERSION',None)!=info['pillow']
            or np.__version__!=info['numpy'] or any(not Path(module.__file__).resolve().is_relative_to(root)
                for module in (PIL,Image,Image.core))):
        raise ValueError('Resolved shadow Pillow/core/NumPy identity mismatch')
    info.update(pil_path=PIL.__file__,image_path=Image.__file__,imaging_path=Image.core.__file__,numpy_path=np.__file__)
    return info


def validate_shape(width,height,max_dimension=MAX_DIMENSION):
    if (type(max_dimension) is not int or not 1<=max_dimension<=MAX_DIMENSION
            or type(width) is not int or type(height) is not int
            or not 1<=width<=max_dimension or not 1<=height<=max_dimension
            or width*height*81>MAX_MASK_BYTES):
        raise ValueError("Unbounded native shadow canvas")


def validate_descriptors(descriptors,width,height,payload_bytes,max_dimension=MAX_DIMENSION):
    validate_shape(width,height,max_dimension)
    if (type(payload_bytes) is not int or not 0<payload_bytes<=MAX_REQUEST_BYTES
            or not 1<=len(descriptors)<=MAX_GROUPS):
        raise ValueError("Unbounded shadow request")
    vertices=triangles=total=membership=0
    for row in descriptors:
        if len(row)!=4 or any(type(value) is not int for value in row):
            raise ValueError("Plain integer shadow descriptors required")
        mask,nv,nt,reserved=row
        if reserved or not 1<=mask<64 or not 1<=nv<=MAX_VERTICES or not 1<=nt<=MAX_TRIANGLES:
            raise ValueError("Invalid native shadow group descriptor")
        vertices+=nv;triangles+=nt;total+=nv*8+nt*12;membership|=mask
        if vertices>MAX_VERTICES or triangles>MAX_TRIANGLES or total>MAX_REQUEST_BYTES:
            raise ValueError("Shadow geometry exceeds request bounds")
    if total!=payload_bytes or membership!=63:
        raise ValueError("Shadow lengths or six-case membership coverage mismatch")


def max_packet_bytes(width,height):
    validate_shape(width,height)
    return 8+2*width*height+65536


def required_job_bytes(width,height,geometry_bytes):
    validate_shape(width,height)
    if type(geometry_bytes) is not int or not 0<geometry_bytes<=MAX_REQUEST_BYTES:
        raise ValueError("Invalid shadow geometry byte budget")
    # Input plus worst duplicate merge; masks/C scratch/encoded packets, and
    # conservative Python/NumPy/Pillow bootstrap allowance. This is a cap
    # estimate, not a claim about remaining space inside the parent Job.
    return 2*geometry_bytes+81*width*height+6*max_packet_bytes(width,height)+256*1024**2


def read_exact(stream,count,allow_eof=False):
    if type(count) is not int or not 0<=count<=MAX_REQUEST_BYTES:
        raise ValueError("Unbounded shadow stream read")
    result=bytearray(count)
    view=memoryview(result);offset=0
    while offset<count:
        if hasattr(stream,"readinto"):
            received=stream.readinto(view[offset:])
            if received is None:raise EOFError("Shadow stream read returned no data")
        else:
            block=stream.read(count-offset)
            received=len(block) if block else 0
            if received:view[offset:offset+received]=block
        if not received:
            if allow_eof and offset==0:return None
            raise EOFError("Truncated shadow stream")
        if received<0 or received>count-offset:raise ValueError("Invalid shadow stream read length")
        offset+=received
    return result


def write_all(stream,data):
    view=memoryview(data);offset=0
    while offset<len(view):
        written=stream.write(view[offset:])
        if written is None or not 0<written<=len(view)-offset:
            raise EOFError("Shadow stream write failed")
        offset+=written


def validate_packets(packets,width,height):
    validate_shape(width,height)
    if len(packets)!=6:raise ValueError("Exactly six native shadow packets required")
    for packet in packets:
        if (not isinstance(packet,(bytes,bytearray)) or not 8<len(packet)<=max_packet_bytes(width,height)
                or packet[:8]!=struct.pack("<4s2H",b"CSH1",width,height)):
            raise ValueError("Invalid native shadow packet header/length")
        decoder=zlib.decompressobj(-15)
        raw=decoder.decompress(packet[8:],width*height+1)
        if (len(raw)!=width*height or not decoder.eof or decoder.unconsumed_tail or decoder.unused_data
                or max(raw,default=0)>149):
            raise ValueError("Invalid native shadow packet payload")


def job_limit_bytes():
    """Exact64-bit Windows Job query; never create/break away from a Job."""
    if os.name!="nt" or struct.calcsize("P")!=8:
        raise RuntimeError("A64-bit Windows process with an inherited bounded Job is required")
    from ctypes import wintypes as w
    class Basic(ctypes.Structure):
        _fields_=[("process_time",ctypes.c_int64),("job_time",ctypes.c_int64),("flags",w.DWORD),
            ("min_ws",ctypes.c_size_t),("max_ws",ctypes.c_size_t),("processes",w.DWORD),
            ("affinity",ctypes.c_size_t),("priority",w.DWORD),("schedule",w.DWORD)]
    class IO(ctypes.Structure):
        _fields_=[(name,ctypes.c_uint64) for name in ("read_ops","write_ops","other_ops","read_bytes","write_bytes","other_bytes")]
    class Extended(ctypes.Structure):
        _fields_=[("basic",Basic),("io",IO),("process_memory",ctypes.c_size_t),
            ("job_memory",ctypes.c_size_t),("peak_process",ctypes.c_size_t),("peak_job",ctypes.c_size_t)]
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.GetCurrentProcess.argtypes=[];kernel.GetCurrentProcess.restype=w.HANDLE
    kernel.IsProcessInJob.argtypes=[w.HANDLE,w.HANDLE,ctypes.POINTER(w.BOOL)]
    kernel.IsProcessInJob.restype=w.BOOL
    inside=w.BOOL()
    if not kernel.IsProcessInJob(kernel.GetCurrentProcess(),None,ctypes.byref(inside)) or not inside.value:
        raise RuntimeError("Shadow child requires an inherited parent Job")
    kernel.QueryInformationJobObject.argtypes=[w.HANDLE,w.INT,w.LPVOID,w.DWORD,ctypes.POINTER(w.DWORD)]
    kernel.QueryInformationJobObject.restype=w.BOOL
    info=Extended();returned=w.DWORD()
    if (ctypes.sizeof(info)!=144 or not kernel.QueryInformationJobObject(None,9,ctypes.byref(info),
            ctypes.sizeof(info),ctypes.byref(returned)) or returned.value!=ctypes.sizeof(info)
            or not info.basic.flags&0x200 or info.job_memory<=0):
        raise RuntimeError("A known positive whole-Job memory limit is required")
    return int(info.job_memory)


@dataclass(frozen=True)
class FaceRequest:
    sequence:int
    width:int
    height:int
    descriptors:tuple
    geometry:bytearray


def read_request(stream,*,max_dimension=MAX_DIMENSION,job_bytes):
    raw=read_exact(stream,REQUEST.size,allow_eof=True)
    if raw is None:return None
    magic,version,flags,sequence,width,height,count,payload=REQUEST.unpack(raw)
    if magic!=b"SHQ1" or version!=VERSION or flags or not 1<=sequence<=0xffffffff or not 1<=count<=MAX_GROUPS:
        raise ValueError("Unknown or unbounded shadow request header")
    validate_shape(width,height,max_dimension)
    if not 0<payload<=MAX_REQUEST_BYTES:raise ValueError("Shadow request length exceeds cap")
    # Descriptor table is <=16KiB; all body lengths are checked before body allocation.
    table=read_exact(stream,count*DESCRIPTOR.size)
    descriptors=tuple(DESCRIPTOR.unpack_from(table,i*DESCRIPTOR.size) for i in range(count))
    validate_descriptors(descriptors,width,height,payload,max_dimension)
    if required_job_bytes(width,height,payload)>job_bytes:
        raise ValueError("Shadow request budget exceeds inherited Job cap")
    return FaceRequest(sequence,width,height,descriptors,read_exact(stream,payload))


def grouped_geometry(request):
    """Validate all topology before native masks; merge duplicate memberships."""
    import numpy as np
    groups={};offset=0
    for mask,nv,nt,_ in request.descriptors:
        points=np.frombuffer(request.geometry,dtype="<i4",count=nv*2,offset=offset).reshape(nv,2)
        offset+=nv*8
        triangles=np.frombuffer(request.geometry,dtype="<i4",count=nt*3,offset=offset).reshape(nt,3)
        offset+=nt*12
        if triangles.min()<0 or triangles.max()>=nv:raise ValueError("Shadow topology outside point array")
        groups.setdefault(mask,[]).append((points,triangles))
    if offset!=len(request.geometry):raise ValueError("Shadow geometry trailing data")
    result=[]
    for mask,chunks in groups.items():
        if len(chunks)==1:points,triangles=chunks[0]
        else:
            # Fill once rather than retaining a full list of offset topology copies.
            points=np.empty((sum(len(p) for p,_ in chunks),2),dtype="<i4")
            triangles=np.empty((sum(len(t) for _,t in chunks),3),dtype="<i4")
            po=to=0
            for p,t in chunks:
                points[po:po+len(p)]=p
                np.add(t,po,out=triangles[to:to+len(t)],casting="unsafe")
                po+=len(p);to+=len(t)
        result.append((mask,points,triangles))
    return result


def verify_build(dll,manifest):
    dll,manifest=Path(dll).resolve(),Path(manifest).resolve()
    work=(ROOT/"_work").resolve()
    if (dll.name!="shadow_batch.dll" or manifest!=dll.with_name("BUILD.json")
            or not dll.is_relative_to(work) or dll.parent==work
            or not 1<=dll.stat().st_size<=16*1024**2 or not 1<=manifest.stat().st_size<=1024**2):
        raise ValueError("Explicit owned DLL and adjacent build manifest required")
    receipt_bytes=manifest.read_bytes();receipt=json.loads(receipt_bytes)
    native=HERE/"native_shadow"
    if (receipt.get("owner")!=native.relative_to(ROOT).as_posix()
            or receipt.get("success") is not True or receipt.get("environment_unchanged") is not True):
        raise ValueError("Native shadow build is not verified")
    for name in ("batch.c","pillow_polygon.inc","LICENSE.Pillow","build.py"):
        if hashlib.sha256((native/name).read_bytes()).hexdigest()!=receipt["source_sha256"].get(name):
            raise ValueError("Native shadow build source changed: "+name)
    dll_sha=hashlib.sha256(dll.read_bytes()).digest()
    if dll_sha.hex()!=receipt.get("binary_sha256"):raise ValueError("Native shadow DLL hash mismatch")
    return dll_sha,hashlib.sha256(receipt_bytes).digest()


class NativeShadowBackend:
    def __init__(self,dll,manifest):
        self.runtime=activate_shadow_runtime()
        self.dll_sha,self.receipt_sha=verify_build(dll,manifest)
        spec=importlib.util.spec_from_file_location("owned_native_shadow_bridge",HERE/"native_shadow/bridge.py")
        bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
        # Rasterizer independently checks Pillow12.3.0, receipt, DLL and C ABI.
        self.rasterizer=bridge.Rasterizer(dll);self.union_class=bridge.BinaryUnion
        if self.rasterizer.library.shadow_abi()!=ABI:raise ValueError("Unexpected native shadow ABI")
        if verify_build(dll,manifest)!=(self.dll_sha,self.receipt_sha):
            raise ValueError("Native shadow build changed during load")

    def render(self,request):
        import numpy as np
        from PIL import Image
        groups=grouped_geometry(request)  # Entire topology validates before any draw.
        union=self.union_class(request.width,request.height,self.rasterizer)
        for group in groups:union.add(*group)
        def encode(mask,width,height):
            # Exact frozen shadow_union_worker.encode (LANCZOS/149/rawDEFLATE6).
            alpha=np.asarray(mask.resize((width,height),Image.Resampling.LANCZOS),dtype=np.uint16)
            alpha=np.rint(alpha*(149/255.)).astype(np.uint8)
            compressor=zlib.compressobj(6,zlib.DEFLATED,-15)
            return struct.pack("<4s2H",b"CSH1",width,height)+compressor.compress(alpha.tobytes())+compressor.flush()
        packets=tuple(union.packets(encode))
        validate_packets(packets,request.width,request.height)
        return packets


def serve(inp,out,backend,*,job_bytes,max_dimension=MAX_DIMENSION):
    last=0
    while True:
        request=read_request(inp,max_dimension=max_dimension,job_bytes=job_bytes)
        if request is None:return
        if request.sequence!=last+1:raise ValueError("Shadow request sequence mismatch")
        packets=tuple(backend.render(request))
        validate_packets(packets,request.width,request.height)
        lengths=tuple(map(len,packets))
        write_all(out,RESPONSE.pack(b"SHO1",VERSION,0,request.sequence,request.width,request.height,6,sum(lengths)))
        write_all(out,LENGTHS.pack(*lengths))
        for packet in packets:write_all(out,packet)
        out.flush();last=request.sequence
        del request,packets,packet


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--serve",action="store_true",required=True)
    parser.add_argument("--dll",type=Path,required=True)
    parser.add_argument("--build-manifest",type=Path,required=True)
    parser.add_argument("--max-dimension",type=int,default=MAX_DIMENSION)
    parser.add_argument("--max-job-bytes",type=int,default=DEFAULT_MAX_JOB_BYTES)
    args=parser.parse_args()
    validate_shape(1,1,args.max_dimension)
    job=job_limit_bytes()  # Check inheritance before NumPy/Pillow/DLL imports.
    if type(args.max_job_bytes) is not int or not 0<job<=args.max_job_bytes:
        raise RuntimeError("Inherited shadow Job exceeds the explicit cap")
    backend=NativeShadowBackend(args.dll,args.build_manifest)
    write_all(sys.stdout.buffer,READY.pack(b"SHY1",VERSION,0,ABI,job,os.getpid(),backend.dll_sha,backend.receipt_sha))
    sys.stdout.buffer.flush()
    serve(sys.stdin.buffer,sys.stdout.buffer,backend,job_bytes=job,max_dimension=args.max_dimension)


if __name__=="__main__":main()
