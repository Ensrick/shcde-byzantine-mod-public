"""Stage a complete unit from the current package, replacing ladder tracks only."""
from pathlib import Path
import json,shutil,hashlib,subprocess,sys,csv,math
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(p):return json.loads(p.read_text())
def inventory(root):return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
frozen=read(HERE/'inputs.json')
unit=HERE/'out/staged/units/Hoplite'
source=ROOT/'runtime/preview/out/units/Hoplite'
assert not unit.exists(),'Keep earlier staging intact'
shutil.copytree(source,unit)
before=inventory(source)
package=HERE/'out/package/units/Hoplite'
names=[f'{p}_{b}' for p in frozen['patterns'] for b in frozen['beards']]
relative=['body_pikeman_ladder']+['variants/'+n+'/body_pikeman_ladder' for n in names]
decoded=0
for rel in relative:
    track=package/rel;m=read(track/'manifest.json')
    assert m['frames']==96 and m['ladderR3']['angle_from_vertical_deg']==30
    assert m['roundTrip']=='every crop read back identical'
    assert sha(track/'frames.tsv')==m['framesSha256']
    rows=list(csv.DictReader((track/'frames.tsv').open(),delimiter='\t'))
    assert {(int(r['slot']),int(r['alt'])) for r in rows}=={(s,0) for s in range(96)}
    for r in rows:
        assert all(math.isfinite(float(r[k])) for k in ('pivot_x','pivot_y','ppu'))
        assert float(r['ppu'])==float(f'{64/.9:g}')
    for page in m['pages']:
        assert sha(track/page['name'])==page['sha256'] and sha(track/page['mask'])==page['maskSha256']
        with Image.open(track/page['name']) as im,Image.open(track/page['mask']) as mask:
            a=np.array(im);b=np.array(mask);assert im.size==mask.size
            assert np.array_equal(a[:,:,3],b[:,:,3]) and b[:,:,0].any() and not b[:,:,2].any()
    dest=unit/rel
    previous=HERE/'out/previous-repo'/rel;previous.parent.mkdir(parents=True,exist_ok=True)
    shutil.move(str(dest),str(previous));shutil.copytree(track,dest)
    decoded+=96
contents={p.relative_to(unit).as_posix():sha(p).lower() for p in sorted(unit.rglob('*')) if p.is_file() and p.name!='assets.sha256'}
(unit/'assets.sha256').write_text(''.join(h+'\t'+p.replace('/','\\')+'\n' for p,h in contents.items()),encoding='utf-8',newline='\n')
after=inventory(unit)
changed={p for p in set(before)|set(after) if before.get(p)!=after.get(p)}
allowed={r+'/'+p.name for r in relative for p in (package/r).iterdir()}|{'assets.sha256'}
assert changed<=allowed and all(any(p.startswith(r+'/') for p in changed) for r in relative)
assert set(before)==set(after)
subprocess.run([sys.executable,str(HERE.parent/'game_ready_r1/check.py'),'--package',str(HERE/'out/staged'),
                '--report',str(HERE/'decoded_checks.json')],check=True)
recipe=[p for p in HERE.iterdir() if p.suffix in ('.py','.json','.md') and p.name not in ('receipt.json','decoded_checks.json')]
record={'schema':'hoplite_ladder_r3_export/1','author':'That looks right, get it in-game',
    'approved_review_commit':'7ce88fd','appearances':14,'unique_new_frames':1344,'default_and_variant_frames':decoded,
    'angle_from_vertical_deg':30,'phase_ms':200,'native_rung_displacement_px':[[4,30],[6,30],[4,30],[0,30],[-4,30],[-6,30],[-4,30],[0,30]],
    'inputs_sha256':sha(HERE/'inputs.json'),'recipes':{p.name:sha(p) for p in recipe},
    'before':before,'after':after,'changed':sorted(changed),
    'decoded_checks_sha256':sha(HERE/'decoded_checks.json'),
    'native_checks_sha256':sha(HERE/'native_checks.log'),
    'status':'Approved art exported and validated; pending art-only install. Game not launched.'}
(HERE/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
print('STAGED:',len(changed),'ladder/inventory files changed;',len(after)-len(changed),'unit files retained.',flush=True)
