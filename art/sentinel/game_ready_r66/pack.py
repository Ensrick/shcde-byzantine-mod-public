"""Use the shared packer's byte round trip, sharing identical texture rectangles.

All slots, masks, pivots and PPU stay present. Repeated placeholder/carrier frames
and genuinely identical cross-bank pixels need only one texture rectangle.
"""
import hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
path=REPO/'runtime/preview/tools/build_preview_assets.py'
spec=importlib.util.spec_from_file_location('sentinel_shared_packer',path)
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
original=shared.shelf_pack
summary=[]
def unique_pack(frames,size):
    unique=[];indices=[];lookup={}
    for f in frames:
        key=(f['w'],f['h'],hashlib.sha256(f['colour'].tobytes()+f['mask'].tobytes()).digest())
        if key not in lookup:lookup[key]=len(unique);unique.append(f)
        else:
            other=unique[lookup[key]]
            assert (other['colour']==f['colour']).all() and (other['mask']==f['mask']).all()
        indices.append(lookup[key])
    placed=original(unique,size)
    summary.append({'frames':len(frames),'unique_rectangles':len(unique),
                    'shared_rectangles':len(frames)-len(unique)})
    return {i:placed[u] for i,u in enumerate(indices)}
shared.shelf_pack=unique_pack
shared.main()
out=Path(sys.argv[sys.argv.index('--out')+1])
(out/'deduplication.json').write_text(json.dumps(summary,indent=2)+'\n')
print('R66 texture sharing',summary)
