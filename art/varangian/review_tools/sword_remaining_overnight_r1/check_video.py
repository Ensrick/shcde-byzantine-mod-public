"""Read encoded MP4 timing tables; assert actual constant30fps and complete samples."""
import hashlib, json, struct
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,OUT,ACTION
def atoms(data,start=0,end=None):
    end=len(data) if end is None else end
    while start+8<=end:
        size,tag=struct.unpack_from('>I4s',data,start);header=8
        if size==1:size=struct.unpack_from('>Q',data,start+8)[0];header=16
        if size==0:size=end-start
        assert size>=header and start+size<=end
        yield tag,data[start+header:start+size]
        start+=size
def descend(data,tags):
    if not tags:return [data]
    return [x for tag,body in atoms(data) if tag==tags[0] for x in descend(body,tags[1:])]
receipt=json.loads((OUT/'video_receipt.json').read_text(encoding='utf-8'));report={}
for view,r in receipt.items():
    data=(OUT/r['file']).read_bytes();assert hashlib.sha256(data).hexdigest()==r['video_sha256']
    mdhd=descend(data,[b'moov',b'trak',b'mdia',b'mdhd']);stts=descend(data,[b'moov',b'trak',b'mdia',b'minf',b'stbl',b'stts']);stsz=descend(data,[b'moov',b'trak',b'mdia',b'minf',b'stbl',b'stsz'])
    assert len(mdhd)==len(stts)==len(stsz)==1, 'Expected one video track and no audio'
    h=mdhd[0];assert h[0]==0,'Unexpected64-bit media time'
    scale,duration=struct.unpack_from('>II',h,12)
    table=stts[0];entries=struct.unpack_from('>I',table,4)[0]
    timing=[struct.unpack_from('>II',table,8+8*i) for i in range(entries)]
    sample_count=struct.unpack_from('>I',stsz[0],8)[0]
    assert sample_count==sum(n for n,_ in timing)==r['frames']
    assert all(scale/tick==30 for _,tick in timing)
    assert abs(duration/scale-r['duration_seconds'])<1e-6
    report[view]={'candidate_sha256':r['candidate_sha256'],'video_sha256':r['video_sha256'],'decoded_timing_table_sample_count':sample_count,'media_timescale':scale,'media_duration':duration,'constant_fps':30,'duration_seconds':duration/scale,'limits':'Container timing/sample verification; rendered native frames inspected separately, no claim of real-time playback.'}
(OUT/'video_checks.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
