"""R138 resumable delivery checks and an equivalent faster shadow rasterizer."""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

LEGACY_FINISH='d6bb9042f43a960a3174c9bd13cda6a9e637f092c5621b3ca84f0722135df4a5'

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def shadow_coverage(points,triangles,size,ss):
    """Same Pillow polygon union/filter; convert vertices to Python just once."""
    w,h=size;image=Image.new('L',(w*ss,h*ss),0);draw=ImageDraw.Draw(image)
    vertices=(points*ss-0.5).tolist()
    for a,b,c in triangles:draw.polygon([tuple(vertices[a]),tuple(vertices[b]),tuple(vertices[c])],fill=255)
    return image.resize((w,h),Image.Resampling.LANCZOS)

def check_space(folder,required,free=None):
    import shutil
    available=shutil.disk_usage(folder).free if free is None else free
    if available<required:raise OSError(28,f'Insufficient scratch space: {available} bytes free; {required} required')
    return available

def raw_receipt(folder,row,render_hash,inputs_hash):
    path=Path(folder)/'frames.json'
    if not path.exists():return None
    m=json.loads(path.read_bytes())
    assert m['complete'] and m['action']==row['id'],('Incomplete/wrong raw receipt',row['id'])
    assert m['exporter_sha256']==render_hash and m['inputs_sha256']==inputs_hash,('Wrong raw exporter/inputs',row['id'])
    assert m['input_sha256']==row['candidate_sha256'],('Wrong scene',row['id'])
    assert len(m['frames'])==row['samples']*8
    assert len({(f['phase_index'],f['horse_facing']) for f in m['frames']})==len(m['frames'])
    return m

def finished_receipt(folder,raw_path,finish_hash):
    path=Path(folder)/'frames.json'
    if not path.exists():return None
    m=json.loads(path.read_bytes())
    assert m['complete'] and m['raw_receipt_sha256']==sha(raw_path),'Wrong finished input receipt'
    assert m['finish_sha256'] in (LEGACY_FINISH,finish_hash),'Unrecognized finisher'
    return m

def packed_receipts(folder,finished_path,expected_count):
    folder=Path(folder);paths=[folder/layer/'manifest.json' for layer in ('lower','upper')]
    if not all(p.exists() for p in paths):return None
    result=[]
    for layer,path in zip(('lower','upper'),paths):
        m=json.loads(path.read_bytes());assert m['layer']==layer and m['frame_count']==expected_count
        assert len(m['frames'])==expected_count
        assert m['input_frames_sha256']==sha(finished_path),'Wrong packed input receipt'
        assert sha(path.parent/'frames.tsv')==m['frames_tsv_sha256'],'Corrupt packed table'
        for page in m['pages']:
            assert sha(path.parent/page['file'])==page['sha256'],'Corrupt atlas page'
            assert sha(path.parent/page['mask'])==page['mask_sha256'],'Corrupt atlas mask'
        result.append(m)
    return result
