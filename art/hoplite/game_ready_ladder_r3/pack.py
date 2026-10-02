"""Finish/pack 96 frames and match baked motion to the native rung displacement."""
from pathlib import Path
import csv,hashlib,json,subprocess,sys,argparse,shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(p):return json.loads(p.read_text())
ap=argparse.ArgumentParser();ap.add_argument('--pattern',required=True);ap.add_argument('--beard',required=True);a=ap.parse_args()
work=HERE/'out'/a.pattern/a.beard
raw=read(work/'raw/ladder_private/frames.json');assert len(raw['frames'])==96
subprocess.run([sys.executable,str(HERE/'finish.py'),'--raw',str(work/'raw'),'--out',str(work/'frames'),'--groups','ladder_private'],check=True)
subprocess.run([sys.executable,str(ROOT/'runtime/preview/tools/build_preview_assets.py'),'--unit','Hoplite',
    '--replace',str(work/'frames'),'--max-slot','95','--out',str(work/'packed'),
    '--preserve-team-colour','--sprite-scale','.9'],check=True)
track=work/'packed/Hoplite/body_pikeman_ladder'
table=track/'frames.tsv';rows=list(csv.DictReader(table.open(),delimiter='\t'))
source={r['slot']:r for r in raw['frames']}
checks=[]
for r in rows:
    pose=source['body_pikeman_ladder-'+r['slot']]
    m=pose['ladder_r3'];p=m['progress'];baked=m['baked_delta_px'];native=m['native_rung_delta_px']
    correction=[native[i]*p/.9-baked[i] for i in range(2)]
    for i,key in enumerate(('pivot_x','pivot_y')):
        r[key]=f"{float(r[key])-correction[i]/int(r['w' if i==0 else 'h']):.12g}"
    error=max(abs((baked[i]+correction[i])*.9-native[i]*p) for i in range(2))
    assert error<1e-6
    checks.append({'slot':int(r['slot']),'phase':pose['phase'],'facing':pose['facing'],
        'progress':p,'native_delta_px':native,'compensating_source_px':correction,'projection_error_px':error})
with table.open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
manifest=read(track/'manifest.json');manifest['framesSha256']=sha(table)
manifest['ladderR3']={'review_commit':'7ce88fd','angle_from_vertical_deg':30,
    'native_projection':'GameMap: height/32, tele_x_adjust/32; 64 native pixels per world unit',
    'native_rung_height':15,'native_rung_delta_pixels':[[4,30],[6,30],[4,30],[0,30],[-4,30],[-6,30],[-4,30],[0,30]],
    'sprite_scale':.9,'motion': 'original limb/finger poses and rise; rigid lean; pivots compensate screen-space cycle translation',
    'max_projection_error_px':max(r['projection_error_px'] for r in checks)}
(track/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(work/'projection_checks.json').write_text(json.dumps({'appearance':a.pattern+'_'+a.beard,'frames':checks},indent=2)+'\n')
dest=HERE/'out/package/units/Hoplite/variants'/(a.pattern+'_'+a.beard)/track.name
assert not dest.exists(),'Preserve previous candidate rather than overwrite'
dest.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(track,dest)
print('PACKED',a.pattern,a.beard,flush=True)
