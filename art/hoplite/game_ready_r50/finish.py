"""Established lossless native finishing, cached shadows, no ladder shadow."""
from pathlib import Path
import hashlib,inspect,json,sys,os
import numpy as np
import PIL
from PIL import Image
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'sprites'))
import finish_sprites as finish
OUT=Path(json.loads((H/'inputs.json').read_bytes())['external_out']);cache=OUT/'shadow_cache';cache.mkdir(exist_ok=True)
original=finish.shadow_coverage;recipe=hashlib.sha256((inspect.getsource(original)+PIL.__version__+np.__version__).encode()).digest();no_shadow=False
def coverage(pts,tris,size,ss):
 if no_shadow:return Image.new('L',size,0)
 h=hashlib.sha256(recipe);h.update(json.dumps((size,ss)).encode())
 for a in (pts,tris):h.update(str(a.dtype).encode());h.update(str(a.shape).encode());h.update(a.tobytes())
 p=cache/(h.hexdigest()+'.png')
 if p.exists():
  with Image.open(p) as im:assert im.mode=='L' and im.size==size;return im.copy()
 result=original(pts,tris,size,ss);temp=p.with_name(p.stem+f'.{os.getpid()}.png');result.save(temp);os.replace(temp,p);return result
finish.shadow_coverage=coverage
original_group=finish.finish_group
def group(args,name):
 global no_shadow
 no_shadow=name=='ladder_private';result=original_group(args,name)
 if no_shadow:
  p=args.out/name/'frames.json';doc=json.loads(p.read_bytes());assert all(r['shadow_only_pixels']==r['shadow_alpha_max']==0 for r in doc['frames']);doc['finish']['shadow_alpha']=0;doc['finish']['ladder_ground_shadow']=False;p.write_text(json.dumps(doc,indent=1)+'\n',encoding='utf-8')
 return result
finish.finish_group=group
finish.main()
