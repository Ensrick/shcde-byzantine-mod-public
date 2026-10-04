"""Independently verify the native review outputs, preserved inputs and coverage."""
import json,hashlib
from pathlib import Path
from PIL import Image
OUT=Path(__file__).resolve().parents[2]/'review/shield_top_r73'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    r=json.loads((OUT/'review_receipt.json').read_text())
    chosen=tuple(r['chosen_tilt_deg']);key=str(chosen)
    assert chosen[0]==8 and chosen[2]==-4 and 0<=chosen[3]<=.006 and 0<=chosen[4]<=.006
    assert r['checks_pass'] and len(r['checks'])==256
    slots={(x['aim'],x['phase']) for x in r['checks']}
    assert slots=={(a,p) for a,_ in r['aims'] for p in range(1,33)}
    assert all(not any(x['candidates'][key]['contacts'].values()) for x in r['checks'])
    assert all(x['r68_fist_error_m']<3e-6 for x in r['checks'])
    assert all(x['candidates'][key]['upper_edge_inward_m']>0 for x in r['checks'])
    assert r['protected_geometry'] and r['source_hashes']
    for p,h in r['source_hashes'].items():assert sha(Path(p))==h,p
    assert len(r['frames'])==78
    for p,h in r['frames'].items():
        assert sha(OUT/p)==h,p
        with Image.open(OUT/p) as im:
            assert im.size==(640,640) and im.getchannel('A').getbbox(),p
    with Image.open(OUT/'shooting.gif') as im:
        duration=0
        for i in range(im.n_frames):
            im.seek(i);duration+=im.info['duration']
        assert duration==1950
    assert (OUT/'shooting.gif').stat().st_size<5*1024*1024
    result=dict(top_pitch_degrees=chosen[0],distal_slide_m=chosen[1],checked_slots=len(slots),
        sampled_crossings=0,native_render_count=len(r['frames']),gif_duration_ms=duration,
        source_hashes_unchanged=True,author_review='pending',installed=False)
    (OUT/'verification.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
