"""Qualified bounded CLY1 reader, promoted unchanged from the CPU audit.

decode source provenance: codec_audit/audit.py SHA256
93628eef68132a673cdea04372af85e2a758995e80fea72dddabb3d9fce1a0fb.
Historical CPython3.12 default ast.dump SHA256
1885b5111d875371cbdabad33ae3d29aa74e04693c54d74e57ea7dffc8452a5c.
That serializer includes empty type_params; CPython3.11 omits that field and
3.13 omits empty lists by default. Exact function-source provenance is portable.
The later packet_pipeline_audit compatibility gate used this decoder and compared
all592 old/reencoded packets through the actual committed C# NativeLayer. The
earlier codec-only audit did not run C#.
No ignored artifact is executed and no NumPy import occurs at module import.
"""
import struct
import zlib

MAX_RAW=256*1024*1024
QUALIFIED_FUNCTION_AST_SHA256='1885b5111d875371cbdabad33ae3d29aa74e04693c54d74e57ea7dffc8452a5c'
QUALIFIED_FUNCTION_AST_SCHEMA='CPython3.12 ast.dump(include_attributes=False), default empty-list formatting'


def decode(packet):
    if not 16 <= len(packet) <= 64*1024*1024: raise ValueError('Packet extent')
    magic, w, h, x, y, scale, flags = struct.unpack('<4s6H', packet[:16])
    if (magic != b'CLY1' or scale != 2 or flags or not 1 <= w <= 2048 or not 1 <= h <= 2048
            or w*h > 1048576 or x+w > 4096 or y+h > 4096):
        raise ValueError('Pinned NativeLayer header contract')
    expected = w*h*12
    if expected > MAX_RAW: raise ValueError('Raw packet budget')
    decoder = zlib.decompressobj(-15)
    raw = decoder.decompress(packet[16:], expected+1)
    if len(raw) != expected or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError('Bounded raw DEFLATE extent')
    return packet[:16], raw


def fields(packet,np):
    """Rebuild exact stored half/mm fields as float32; not raw-render fidelity."""
    header,raw=decode(packet)
    _,width,height,x,y,_,_=struct.unpack('<4s6H',header)
    pixels=np.frombuffer(raw,dtype=np.dtype([('fields','<f2',(5,)),('depth','<u2')])).reshape(height,width)
    values=pixels['fields'].astype(np.float32)
    depth=pixels['depth'].astype(np.float32)*np.float32(.001)
    depth[pixels['depth']==65535]=np.inf
    return values[:,:,:4],depth,values[:,:,4],(x,y)
