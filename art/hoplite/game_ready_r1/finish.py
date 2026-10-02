"""Established finisher with a lossless cache of identical shadow rasters."""
from pathlib import Path
import sys,hashlib,inspect,json
import numpy as np
import PIL
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sprites'))
import finish_sprites as finish
original=finish.shadow_coverage
recipe=hashlib.sha256((inspect.getsource(original)+PIL.__version__+np.__version__).encode()).digest()
cache=HERE/'out/shadow_coverage_cache';cache.mkdir(parents=True,exist_ok=True)
hits=misses=0
def coverage(pts,tris,size,ss):
    global hits,misses
    h=hashlib.sha256(recipe)
    h.update(json.dumps((size,ss)).encode())
    for a in (pts,tris):
        h.update(str(a.dtype).encode());h.update(str(a.shape).encode());h.update(a.tobytes())
    p=cache/(h.hexdigest()+'.png')
    if p.exists():
        with Image.open(p) as im:
            assert im.mode=='L' and im.size==size
            result=im.copy()
        hits+=1;return result
    result=original(pts,tris,size,ss);result.save(p);misses+=1;return result
finish.shadow_coverage=coverage
if __name__=='__main__':
    finish.main()
    print('Identical shadow coverage cache:',hits,'hits,',misses,'new rasters',flush=True)
