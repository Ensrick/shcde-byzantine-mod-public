"""Verify delivered Hoplite coverage, decoded pages, masks, pivots and inventory."""
from pathlib import Path
import argparse,csv,json,hashlib,math
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
PATTERNS=('plain','chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star')
TRACKS={'body_pikeman':1270,'body_pikeman_alert':240,'body_pikeman_rest':256,'body_pikeman_dig':120,'body_pikeman_run':128,'body_pikeman_ladder':96}
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def check(root,partial=False):
    unit=root/'units/Hoplite';variants=unit/'variants'
    names=[f'{p}_{b}' for p in PATTERNS for b in ('clean','black')]
    present=sorted(p.name for p in variants.iterdir())
    assert set(present)<=set(names)
    if not partial:
        assert set(present)==set(names),'Incomplete appearance set'
        assert (unit/'appearances.txt').read_text()=='hoplite_appearances/1\n'+''.join(f'{i}\t{k}\n' for i,k in enumerate(names))
        inventory={p.replace('\\','/'):h for h,p in (x.split('\t') for x in (unit/'assets.sha256').read_text().splitlines())}
        actual={p.relative_to(unit).as_posix():sha(p) for p in unit.rglob('*') if p.is_file() and p.name!='assets.sha256'}
        assert actual==inventory,'Asset inventory differs'
    total=0;gpu_bytes=0;report=[]
    for key in present:
        folder=variants/key;assert {p.name for p in folder.iterdir()}==set(TRACKS)
        for name,count in TRACKS.items():
            track=folder/name;m=read(track/'manifest.json')
            assert m['schema']=='byzantine_preview_assets/1' and m['unit']=='Hoplite' and m['file']==name
            assert m['frames']==count and m['roundTrip']=='every crop read back identical'
            assert sha(track/'frames.tsv').upper()==m['framesSha256'].upper()
            pages=[]
            expected_files={'manifest.json','frames.tsv'}
            for i,p in enumerate(m['pages']):
                assert p['name']==f'page{i}.png' and p['mask']==f'page{i}_m.png'
                expected_files.update((p['name'],p['mask']))
                assert sha(track/p['name']).upper()==p['sha256'].upper() and sha(track/p['mask']).upper()==p['maskSha256'].upper()
                with Image.open(track/p['name']) as im,Image.open(track/p['mask']) as mask:
                    assert im.mode==mask.mode=='RGBA' and im.size==mask.size==(p['width'],p['height'])
                    assert 0<im.width<=4096 and 0<im.height<=4096
                    a=np.array(im);b=np.array(mask)
                    assert np.array_equal(a[:,:,3],b[:,:,3]),'Colour/mask alpha differ'
                    assert not b[:,:,2].any(),'Unexpected blue cutaway-mask channel'
                    assert b[:,:,0].any(),'Missing team color'
                    pages.append((a,b));gpu_bytes+=im.width*im.height*8
            assert {p.name for p in track.iterdir()}==expected_files
            rows=list(csv.DictReader((track/'frames.tsv').open(encoding='utf-8'),delimiter='\t'))
            assert len(rows)==count
            keys={(int(r['slot']),int(r['alt'])) for r in rows}
            expected={(s,0) for s in range(254)}|{(s,0) for s in range(290,1178)}|{(s,1) for s in range(128)} if name=='body_pikeman' else {(s,0) for s in range(count)}
            assert keys==expected
            for r in rows:
                a,b=pages[int(r['page'])];x,y,w,h=(int(r[k]) for k in ('x','y','w','h'));top=a.shape[0]-y-h
                assert x>=0 and top>=0 and w>0 and h>0 and x+w<=a.shape[1] and top+h<=a.shape[0]
                assert all(math.isfinite(float(r[k])) for k in ('pivot_x','pivot_y','ppu')) and float(r['ppu'])==float(f'{64/.9:g}')
                crop=a[top:top+h,x:x+w];assert crop[:,:,3].any()
            if not partial and key=='plain_clean':
                assert all(sha(p)==sha(unit/name/p.name) for p in track.iterdir())
            total+=count;report.append({'appearance':key,'track':name,'frames':count,'pages':len(pages)})
    checks='exact slots; every PNG decoded; page/table SHA-256; matching color/mask alpha; team mask present; finite pivots; exact PPU; packer pixel round-trip receipt'
    if not partial:checks+='; complete inventory SHA-256; default plain copy; stable appearance index'
    result={'schema':'hoplite_game_ready_checks/1','partial':partial,'appearances':len(present),'frames':total,'tracks_checked':len(report),'decoded_variant_texture_bytes':gpu_bytes,'checks':checks,'game_tested':False,'tracks':report}
    if not partial:result['assets_sha256']=sha(unit/'assets.sha256')
    return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,default=HERE/'out/package');ap.add_argument('--partial',action='store_true');ap.add_argument('--report',type=Path);a=ap.parse_args()
    result=check(a.package,a.partial)
    if a.report:a.report.write_bytes((json.dumps(result,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:v for k,v in result.items() if k!='tracks'},indent=2))
