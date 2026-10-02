"""Resample the preserved full-body UAL2-derived idle; no imports or new actions saved."""
import bpy,sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2]
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions')]
import b1_common as b1,anim_cookbook as ac
ctx=b1.Ctx()
source=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)=='34fad2b22dc257acbe1726eed88f9584fb25b3d104198cad0ee1a4e168b5e48d'
times=[1+i*80/120 for i in range(121)]
poses=b1.sample(ctx,bpy.data.actions['FS_Relaxed_Idle_Downward_R2'],times)
data={'source':str(source),'source_sha256':sha(source),
      'body_action':'FS_Relaxed_Idle_Downward_R2',
      'library':'UAL2','clip':'Idle_Lantern_Loop','license':'CC0',
      'source_range':[1,81],'inherited_from':'../downward_r2/receipt.json',
      'seconds':6.,'frames':121,'fps':20.,
      'poses':[{k:[list(q),list(l)] for k,(q,l) in p.items()} for p in poses]}
(HERE/'body.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print('INSPECTION BODY PREPARED',flush=True)
