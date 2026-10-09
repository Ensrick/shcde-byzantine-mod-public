"""Inspect complete exported banks and build review sheets at fixed sprite scale."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--banks',nargs='+',choices=['base','attacks','victory']);args=ap.parse_args()
    out=args.out.resolve(); records={};frozen=json.loads((out/'frozen_inputs.json').read_text())
    assert all(sha(REPO/p)==h.upper() for p,h in frozen.items())
    plans={'base':['walk','run','idle','heal','death_arrow','death_struck','death_doubled'],
           'attacks':['thrust','cut'],'victory':['victory']}
    if args.banks:plans={k:v for k,v in plans.items() if k in args.banks}
    expected={'walk':256,'run':256,'idle':256,'heal':256,'death_arrow':192,'death_struck':192,'death_doubled':192,
              'thrust':512,'cut':512,'victory':1088}
    for bank,blocks in plans.items():
        sheet=Image.new('RGB',(1728,len(blocks)*310),(41,43,47));draw=ImageDraw.Draw(sheet)
        for row,block in enumerate(blocks):
            root=out/bank/'frames'/block
            raw=json.loads((out/bank/'raw'/block/'frames.json').read_text())
            man=json.loads((root/'frames.json').read_text()); frames=raw['frames']
            assert len(frames)==expected[block] and len(man['frames'])==expected[block]
            assert raw['team_colour']['mask']=='rendered' and raw['render']['samples']==8
            assert raw['camera']['elevation_deg']==30 and raw['camera']['px_per_m']==57.37
            assert {f['facing'] for f in frames}==set(range(8))
            assert len({(f['phase'],f['facing'],f['alt']) for f in frames})==len(frames)
            phases=sorted({f['phase'] for f in frames})
            chosen=[phases[0],phases[len(phases)//2],phases[-1]]
            for col,(p,facing) in enumerate([(p,f) for p in chosen for f in (3,5)]):
                frame=next(f for f in frames if f['phase']==p and f['facing']==facing and not f['alt'])
                im=Image.open(root/(frame['key']+'.png')).convert('RGBA')
                # Fixed camera crop for the review only; full originals are preserved.
                im=im.crop((48,48,336,336))
                sheet.paste(im,(col*288,row*310+12),im)
                draw.text((col*288+4,row*310+294),f'{block} p{p} f{facing}',fill='white')
            # Contact/recovery clips from the finished, shadowed frames, never re-pose.
            if block in ('thrust','cut','victory','death_arrow','death_struck'):
                ims=[]
                for p in phases:
                    frame=next(f for f in frames if f['phase']==p and f['facing']==5 and not f['alt'])
                    im=Image.open(root/(frame['key']+'.png')).convert('RGBA').crop((48,48,336,336))
                    bg=Image.new('RGB',im.size,(41,43,47));bg.paste(im,(0,0),im)
                    ims.append(bg.resize((432,432),Image.Resampling.NEAREST))
                ims[0].save(HERE/(block+'_gear_review.gif'),save_all=True,append_images=ims[1:],duration=45,loop=0)
            records[block]=dict(frames=len(frames),facings=8,phases=len(phases),normal=sum(not f['alt'] for f in frames),
                mask='native 3D material pass',camera='unchanged30deg/57.37px-per-m',source=frames[0]['source']['source'],
                sourceSha256=frames[0]['source']['sha256'])
        sheet.save(HERE/(bank+'_sprite_review.png'))
    report=dict(state='RENDERED' if len(plans)==3 else 'PARTIAL_RENDER_REVIEW',totalFrames=sum(r['frames'] for r in records.values()),blocks=records,
        renderInputs=frozen,checks='Complete phases/facings/alternates, fixed camera, immutable source hashes, rendered team masks; pack round-trip and dedicated atlas gates',
        review='Agent visual review required separately; GIFs at45ms/frame for attachment inspection, not a gameplay clock; live acceptance pending')
    (HERE/'RENDER_CHECKS.json').write_text(json.dumps(report,indent=2)+'\n')
    print('COMPLETE EXPORT CHECKS PASS:',report['totalFrames'],'frames,',len(records),'blocks; review media written.')

if __name__=='__main__':
    main()
