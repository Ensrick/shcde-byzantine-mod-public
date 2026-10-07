"""Finished coverage, mask, protected source and cross-bank pose audit."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
import slots
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--partial',action='store_true');args=ap.parse_args()
    result=[];source_files={}
    for bank in range(1,slots.PATTERNS+1):
        for block in slots.BLOCKS:
            raw=args.root/f'pattern_{bank}'/'raw'/block
            finished=args.root/f'pattern_{bank}'/'finished'/block
            if not (finished/'frames.json').exists():
                if args.partial:continue
                raise AssertionError(('missing',bank,block))
            man=json.loads((finished/'frames.json').read_text())
            assert len(man['frames'])==len(list(slots.frames(block)))
            maximum=0;final_exact=True;evaluated_error=0
            for rec in man['frames']:
                beauty=np.array(Image.open(raw/rec['image']).convert('RGBA'))
                mask=np.array(Image.open(raw/rec['raw_mask']).convert('RGBA'))
                delta=int(np.abs(beauty[:,:,3].astype(int)-mask[:,:,3].astype(int)).max())
                maximum=max(maximum,delta)
                assert delta<=1,(bank,block,rec['key'],'raw mask alpha',delta)
                c=np.array(Image.open(finished/rec['image']).convert('RGBA'))
                m=np.array(Image.open(finished/rec['mask']).convert('RGBA'))
                final_exact &= np.array_equal(c[:,:,3],m[:,:,3])
                assert final_exact
                assert c[:,:,3].any() and not any((c[0,:,3].any(),c[-1,:,3].any(),c[:,0,3].any(),c[:,-1,3].any()))
                assert m[:,:,0].any(),(bank,block,rec['key'],'no team mask')
                if bank>1:
                    assert 'render_evaluated_pose_error' in rec,('missing actual render pose check',bank,block)
                    evaluated_error=max(evaluated_error,rec['render_evaluated_pose_error'])
                    assert evaluated_error<2e-5,('render changed approved pose',bank,block)
                source=rec['source'];path=Path(source['source'])
                if path not in source_files:
                    assert sha(path)==source['sha256'],('changed source',path)
                    source_files[path]=source['sha256']
            pose_error=0
            own=json.loads((raw/'poses.json').read_text()) if (raw/'poses.json').exists() else None
            if bank>1:
                base=json.loads((args.root/'pattern_1'/'raw'/block/'poses.json').read_text())
                def index(data):return {(r['p'],r['alt']):r for r in data['poses']}
                left,right=index(base),index(own)
                assert left.keys()==right.keys()
                for key,row in left.items():
                    for bone,mat in row['basis'].items():
                        pose_error=max(pose_error,float(np.abs(np.array(mat)-np.array(right[key]['basis'][bone])).max()))
                assert pose_error<2e-5,(bank,block,pose_error)
            result.append({'bank':bank,'block':block,'frames':len(man['frames']),
                'maximum_raw_mask_alpha_error':maximum,'finished_mask_alpha_exact':final_exact,
                'same_approved_basis_max_error':pose_error,
                'render_evaluated_pose_max_error':evaluated_error if bank>1 else None})
    report={'groups':result,'frames':sum(r['frames'] for r in result),
        'all_groups_present':len(result)==slots.PATTERNS*len(slots.BLOCKS),
        'source_files':[{'path':str(p),'sha256':h} for p,h in source_files.items()],
        'game_acceptance':'pending author test','dig_fill':'visible stationary placeholder'}
    (args.root/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print('R66 AUDIT',len(result),'groups',report['frames'],'frames')
if __name__=='__main__':main()
