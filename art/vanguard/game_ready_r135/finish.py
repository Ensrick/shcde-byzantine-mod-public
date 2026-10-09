"""Production finisher with pixel-identical triangle rasterisation and verified coverage cache.

Only the costly coverage calculation is cached. Each beauty/team mask is still
finished by the unchanged production code, including alpha and edge checks.
"""
import hashlib, importlib.util, io, json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

H=Path(__file__).resolve().parent;R=H.parents[2]
sp=importlib.util.spec_from_file_location('production_finish',R/'art/hoplite/sprites/finish_sprites.py')
production=importlib.util.module_from_spec(sp);sp.loader.exec_module(production)

def coverage(points,triangles,size,ss):
    image=Image.new('L',(size[0]*ss,size[1]*ss));draw=ImageDraw.Draw(image)
    pixels=[tuple(p) for p in (points*ss-.5).tolist()]
    for a,b,c in triangles:draw.polygon([pixels[a],pixels[b],pixels[c]],fill=255)
    return image.resize(size,Image.Resampling.LANCZOS)

def cached(points,triangles,size,ss,folder):
    h=hashlib.sha256(json.dumps([size,ss],separators=(',',':')).encode())
    for data in (points,triangles):
        h.update(str(data.dtype).encode());h.update(str(data.shape).encode());h.update(data.tobytes())
    key=h.hexdigest();png=folder/(key+'.png');meta=folder/(key+'.json')
    if png.exists() and meta.exists():
        data=png.read_bytes();record=json.loads(meta.read_text(encoding='utf-8'))
        assert hashlib.sha256(data).hexdigest()==record['sha256'],'coverage cache corrupt'
        im=Image.open(io.BytesIO(data));im.load();assert im.mode=='L' and im.size==tuple(size)
        return im
    im=coverage(points,triangles,size,ss);buf=io.BytesIO();im.save(buf,format='PNG');data=buf.getvalue()
    folder.mkdir(parents=True,exist_ok=True)
    for path,content in [(png,data),(meta,(json.dumps({'sha256':hashlib.sha256(data).hexdigest(),'size':size,'supersample':ss})+'\n').encode())]:
        tmp=path.with_name(path.name+'.'+str(os.getpid())+'.tmp');tmp.write_bytes(content);os.replace(tmp,path)
    return im

if __name__=='__main__':
    args=production.parse()
    # args.raw is output/raw/<pattern>; all patterns/actions share this cache.
    folder=args.raw.parent.parent/'coverage_cache'
    production.shadow_coverage=lambda p,t,size,ss:cached(p,t,size,ss,folder)
    production.main()
