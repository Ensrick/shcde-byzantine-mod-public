"""Unchanged production finisher with content-addressed shadow coverage reuse.

Keys include every projected vertex, triangle, canvas and supersampling value.
Pattern changes cannot reuse shadows from a different pose or geometry.
"""
import hashlib,importlib.util,json
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
path=REPO/'art/hoplite/sprites/finish_sprites.py'
spec=importlib.util.spec_from_file_location('production_finish',path)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
original=m.shadow_coverage
cache=Path('D:/CodexArtReviews/sentinel_game_ready_r77/shadow_cache')
cache.mkdir(parents=True,exist_ok=True)
def cached(pts,tris,size,ss):
    key=hashlib.sha256(pts.tobytes()+tris.tobytes()+json.dumps([size,ss]).encode()).hexdigest()
    file=cache/(key+'.png')
    if file.exists():return Image.open(file).convert('L')
    result=original(pts,tris,size,ss);result.save(file);return result
m.shadow_coverage=cached
if __name__=='__main__':m.main()
