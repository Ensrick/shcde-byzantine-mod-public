"""Create seven banked, finished group manifests and explicit carrier aliases.

Images/shadows remain external hard links. No grading or resampling. The shared
packer verifies every saved atlas crop against these finished source pixels.
"""
import argparse,copy,hashlib,json,os,shutil
from pathlib import Path
import slots
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def link(source,target):
    try:os.link(source,target)
    except OSError:shutil.copy2(source,target)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True)
    args=ap.parse_args();root=args.root
    out=root/'combined';out.mkdir(exist_ok=True)
    sources=[];coverage=[]
    for bank in range(slots.PATTERNS):
        originals={};reference=None
        for block in slots.BLOCKS:
            src=root/f'pattern_{bank+1}'/'finished'/block
            man=json.loads((src/'frames.json').read_text())
            reference=man
            expected=list(slots.frames(block))
            assert len(man['frames'])==len(expected),(bank,block,'incomplete render')
            dst=out/f'pattern_{bank+1}_{block}';dst.mkdir(exist_ok=True)
            rows=[]
            for rec,(_,_,alt,local) in zip(man['frames'],expected):
                assert rec['alt']==alt
                # R66 smoke/starter manifests predated the alternate slot suffix
                # correction. The explicit mapping owns it; pixels are unchanged.
                row=copy.deepcopy(rec)
                row['slot']=f'body_archer-{bank*slots.STRIDE+local}{"x" if alt else ""}'
                assert (local,alt) not in originals
                for field in ('image','mask'):
                    old=src/row[field];target=dst/row[field]
                    if target.exists():assert sha(target)==sha(old)
                    else:link(old,target)
                rows.append(row);originals[(local,alt)]=(row,src)
            man['frames']=rows;man['group']=dst.name
            (dst/'frames.json').write_text(json.dumps(man,indent=1)+'\n')
            source=rows[0]['source'];sources.append(dict(source,bank=bank,group=dst.name))
        aliasdir=out/f'pattern_{bank+1}_aliases';aliasdir.mkdir(exist_ok=True)
        rows=[]
        for local,base in slots.aliases():
            assert (local,False) not in originals,(local,'alias collision')
            rec,src=originals[(base,False)]
            row=copy.deepcopy(rec);row['slot']=f'body_archer-{bank*slots.STRIDE+local}'
            row['source']=dict(row['source'],alias_of=base,alias_reason='stationary dig/fill or unused carrier compatibility')
            for field in ('image','mask'):
                target=aliasdir/row[field]
                if not target.exists():link(src/row[field],target)
            rows.append(row);originals[(local,False)]=(row,src)
        man=copy.deepcopy(reference);man['frames']=rows;man['group']=aliasdir.name
        (aliasdir/'frames.json').write_text(json.dumps(man,indent=1)+'\n')
        normal={s for s,alt in originals if not alt}
        alternate={s for s,alt in originals if alt}
        assert normal==set(range(slots.MAX_LOCAL+1)),sorted(set(range(slots.MAX_LOCAL+1))-normal)
        assert alternate==set(range(256))
        coverage.append({'bank':bank,'normal':len(normal),'alternate':len(alternate),'status':'complete'})
    (root/'sources.json').write_text(json.dumps({'source_actions':sources,'renderer_sha256':sha(HERE/'render.py'),
        'slots_sha256':sha(HERE/'slots.py'),'appearance':'R65 author approved; R63/R11/R12 designs',
        'dig_fill':'visible stationary R39 placeholder, all128 slots; final motion deferred',
        'in_game_acceptance':'pending'},indent=2)+'\n')
    (root/'coverage.json').write_text(json.dumps({'banks':coverage,'max_slot':slots.MAX_SLOT,
        'normal':sum(c['normal'] for c in coverage),'alternate':sum(c['alternate'] for c in coverage),
        'native_carrier_slots':1752,'status':'complete_except_authored_dig_fill_motion'},indent=2)+'\n')
    print('R66 combined',coverage)
if __name__=='__main__':main()
