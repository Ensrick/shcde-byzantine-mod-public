"""Bounded binary pipe for the already-approved posed-mesh silhouette rasterizer.

Blender has no Pillow dependency; this owned existing-Python child does. No
frames or copied meshes are left on disk. Each request holds one pose only.
"""
from pathlib import Path
import struct,sys,zlib
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'first_test_20261022'));from fast_shadow import shadow_coverage
inp=sys.stdin.buffer;out=sys.stdout.buffer
def read(n):
    parts=[];remaining=n
    while remaining:
        value=inp.read(remaining)
        if not value:raise EOFError('Truncated native shadow request')
        parts.append(value);remaining-=len(value)
    return b''.join(parts)
while True:
    magic=inp.read(4)
    if not magic:break
    assert magic==b'SHR1'
    w,h,nv,nt=struct.unpack('<4I',read(16));assert 1<=w<=2048 and 1<=h<=2048 and nv<=2000000 and nt<=4000000
    points=np.frombuffer(read(nv*8),dtype='<i4').reshape(nv,2)/32.
    triangles=np.frombuffer(read(nt*12),dtype='<i4').reshape(nt,3)
    assert len(points) and len(triangles) and triangles.min()>=0 and triangles.max()<nv
    alpha=np.asarray(shadow_coverage(points,triangles,(w,h),3),dtype=np.uint16)
    alpha=np.rint(alpha*(149/255.)).astype(np.uint8)
    compressor=zlib.compressobj(6,zlib.DEFLATED,-15)
    packet=struct.pack('<4s2H',b'CSH1',w,h)+compressor.compress(alpha.tobytes())+compressor.flush()
    out.write(struct.pack('<I',len(packet)));out.write(packet);out.flush()
