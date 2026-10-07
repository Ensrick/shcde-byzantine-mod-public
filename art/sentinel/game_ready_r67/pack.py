"""Append corrected R53 poses and scale all existing sprites through PPU.

All five R66 pixel pages remain identical. Ground pivots and all other action
rectangles remain identical. Every appended crop is read back and compared.
"""
import argparse, csv, hashlib, importlib.util, io, json, shutil
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
def write(p, obj): p.write_text(json.dumps(obj,indent=1)+'\n')
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=Path,required=True); ap.add_argument('--baseline',type=Path,required=True)
    args=ap.parse_args(); root=args.root; base=args.baseline
    dest=root/'atlas/Sentinel/body_archer'
    assert not dest.exists(), 'Use a fresh candidate directory'
    dest.mkdir(parents=True)
    for p in base.iterdir():
        if p.is_file(): shutil.copy2(p,dest/p.name)
    combined=root/'combined'; combined.mkdir(exist_ok=True)
    for bank in range(7):
        src=root/f'pattern_{bank+1}/finished/sweep'; man=json.loads((src/'frames.json').read_text())
        assert len(man['frames'])==48
        for i,r in enumerate(man['frames']):
            assert r['phase']==i//8+1 and r['facing']==i%8 and not r['alt']
            r['slot']=f'body_archer-{bank*2048+840+i}'
            r['image']=str(src/r['image']); r['mask']=str(src/r['mask'])
        group=combined/f'pattern_{bank+1}_sweep_r67'; group.mkdir(exist_ok=True);man['group']=group.name
        write(group/'frames.json',man)
    path=REPO/'runtime/preview/tools/build_preview_assets.py'
    spec=importlib.util.spec_from_file_location('shared',path); shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
    new,_=shared.load_finished_frames(combined,None)
    keys=sorted(new); assert len(keys)==336
    frames=[new[k] for k in keys]; placement=shared.shelf_pack(frames,4096)
    # shelf_pack returns page,x,y_top. All corrected poses fit one extra page.
    assert all(p[0]==0 for p in placement.values())
    height=max(placement[i][2]+f['h'] for i,f in enumerate(frames))
    colour=np.zeros((height,4096,4),dtype=np.uint8); mask=np.zeros_like(colour)
    rows=list(csv.DictReader((dest/'frames.tsv').open(),delimiter='\t'))
    lookup={(int(r['slot']),int(r['alt'])):r for r in rows}
    man=json.loads((dest/'manifest.json').read_text()); page=len(man['pages'])
    changed=set()
    for i,(key,f) in enumerate(zip(keys,frames)):
        _,x,y=placement[i];w,h=f['w'],f['h']
        colour[y:y+h,x:x+w]=f['colour'];mask[y:y+h,x:x+w]=f['mask']
        _,slot,alt=key; row=lookup[(slot,int(alt))]
        row.update(page=str(page),x=str(x),y=str(height-y-h),w=str(w),h=str(h),pivot_x=f"{f['px']:.9g}",pivot_y=f"{f['py']:.9g}")
        changed.add((slot,int(alt)))
    for row in rows: row['ppu']=f"{float(row['ppu'])/.85:.9g}"
    Image.fromarray(colour).save(dest/f'page{page}.png');Image.fromarray(mask).save(dest/f'page{page}_m.png')
    saved_c=np.array(Image.open(dest/f'page{page}.png'));saved_m=np.array(Image.open(dest/f'page{page}_m.png'))
    for i,f in enumerate(frames):
        _,x,y=placement[i];w,h=f['w'],f['h']
        assert np.array_equal(saved_c[y:y+h,x:x+w],f['colour']) and np.array_equal(saved_m[y:y+h,x:x+w],f['mask'])
    with (dest/'frames.tsv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
    old=list(csv.DictReader((base/'frames.tsv').open(),delimiter='\t'))
    assert len(old)==len(rows)==15064
    for a,b in zip(old,rows):
        assert abs(float(a['ppu'])/float(b['ppu'])-.85)<1e-8
        if (int(a['slot']),int(a['alt'])) not in changed:
            assert all(a[k]==b[k] for k in a if k!='ppu')
    man['pages'].append(dict(name=f'page{page}.png',mask=f'page{page}_m.png',width=4096,height=height,
        sha256=sha(dest/f'page{page}.png'),maskSha256=sha(dest/f'page{page}_m.png')))
    for p in man['pages'][:-1]:
        assert sha(dest/p['name'])==p['sha256'] and sha(dest/p['mask'])==p['maskSha256']
    man['spriteScale']=.85;man['framesSha256']=sha(dest/'frames.tsv')
    man['teamMaskRedPixels']+=int(np.count_nonzero(mask[:,:,0]))
    man['sentinelR67']={'size_factor':.85,'sweep_slots':[840,887],'sweep_entries':6,'source_fractions':[0,.20,.32,.37,.43,1],
        'native_contact_counter':4,'motion':'approved R53 unchanged','native_timing':'six entries at four updates each',
        'existing_pixel_pages_preserved':5,'changed_rectangles':336,'live_acceptance':'pending author review'}
    write(dest/'manifest.json',man);write(dest/'sentinel_r67.json',man['sentinelR67'])
    inputs=json.loads((dest/'export_inputs.json').read_text())
    for name in ('render_sweep.py','pack.py'):
        path=HERE/name;inputs['inputs'][path.relative_to(REPO).as_posix()]={'sha256':sha(path).lower()}
    write(dest/'export_inputs.json',inputs)
    receipt={'normal':13272,'alternate':1792,'scale':.85,'all_frame_ppu_checked':15064,'appended_roundtrip_checked':336,
        'old_pages_identical':True,'unchanged_other_rectangles_and_pivots':True,'manifest_sha256':sha(dest/'manifest.json'),
        'game_acceptance':'pending author test'}
    write(root/'pack_audit.json',receipt);print(json.dumps(receipt))
if __name__=='__main__':main()
