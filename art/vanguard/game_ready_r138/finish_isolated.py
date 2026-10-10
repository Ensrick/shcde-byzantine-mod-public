"""Pinned pixel-identical finisher with cache ownership per output bank/group.

Only cache ownership changes; complete old cache pairs seed private copies after
hash verification. No rasterizer, alpha, model mask, shadow, source record or
finished image changes. Never share a writable cache between
concurrent banks. Original failed cache/log/output remains preserved.
"""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
PROVIDER=H.parent/'game_ready_r135/finish.py'
EXPECTED='83beceb55a5528788b6140b3890d8bc91e120d5f5913fbc7e255d80ac7035677'

def seed(png,meta,source):
    # Reuse the now-immutable old cache without ever writing into it or sharing
    # writable files. Only complete, hash-verified pairs seed an empty local key.
    if png.exists() or meta.exists():return
    old_png=source/png.name;old_meta=source/meta.name
    if not(old_png.exists() and old_meta.exists()):return
    data=old_png.read_bytes();text=old_meta.read_bytes();record=json.loads(text)
    assert hashlib.sha256(data).hexdigest()==record['sha256'],'Read-only source cache corrupt'
    png.parent.mkdir(parents=True,exist_ok=True);png.write_bytes(data);meta.write_bytes(text)

def adapted():
    assert hashlib.sha256(PROVIDER.read_bytes()).hexdigest()==EXPECTED
    text=PROVIDER.read_text()
    old="folder=args.raw.parent.parent/'coverage_cache'"
    assert text.count(old)==1
    text=text.replace(old,"READ_ONLY_CACHE=args.raw.parent.parent/'coverage_cache';folder=args.out/'.coverage_cache'/hashlib.sha256('/'.join(args.groups).encode()).hexdigest()")
    anchor="key=h.hexdigest();png=folder/(key+'.png');meta=folder/(key+'.json')"
    assert text.count(anchor)==1
    return text.replace(anchor,anchor+"\n    seed(png,meta,READ_ONLY_CACHE)")

if __name__=='__main__':
    exec(compile(adapted(),str(PROVIDER),'exec'),{'__file__':str(PROVIDER),'__name__':'__main__','seed':seed})
