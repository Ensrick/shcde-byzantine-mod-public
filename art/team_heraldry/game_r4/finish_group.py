"""Unchanged native finisher, private shadow cache, no Hoplite ladder shadow."""
import argparse
import hashlib
import importlib.util
import inspect
import json
import os
import sys
from pathlib import Path

import numpy as np
import PIL
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--group', required=True)
p.add_argument('--hoplite', action='store_true')
p.add_argument('--cache-root', type=Path)
a = p.parse_args()
path = ROOT / 'art/hoplite/sprites/finish_sprites.py'
sp = importlib.util.spec_from_file_location('r4_native_finisher', path)
finish = importlib.util.module_from_spec(sp)
sp.loader.exec_module(finish)
cache = (a.cache_root or (a.out / '_shadow_cache')) / a.group
cache.mkdir(parents=True, exist_ok=True)
old_cache = Path('C:/CodexArtReviews/hoplite_game_ready_r50/shadow_cache')
original = finish.shadow_coverage
recipe = hashlib.sha256((inspect.getsource(original) + PIL.__version__ + np.__version__).encode()).digest()
def coverage(pts, tris, size, ss):
    if a.hoplite and a.group == 'ladder_private': return Image.new('L', size, 0)
    h = hashlib.sha256(recipe)
    h.update(json.dumps((size, ss)).encode())
    for array in (pts, tris):
        h.update(str(array.dtype).encode());h.update(str(array.shape).encode());h.update(array.tobytes())
    key = h.hexdigest() + '.png'
    candidates = [cache / key]
    if a.hoplite: candidates.append(old_cache / key)
    for candidate in candidates:
        if candidate.exists():
            with Image.open(candidate) as im:
                assert im.mode == 'L' and im.size == size
                return im.copy()
    result = original(pts, tris, size, ss)
    temp = cache / (h.hexdigest() + '.' + str(os.getpid()) + '.png')
    result.save(temp)
    os.replace(temp, cache / key)
    return result
finish.shadow_coverage = coverage
sys.argv = [sys.argv[0], '--raw', str(a.raw), '--out', str(a.out), '--groups', a.group]
finish.main()
metadata = a.out / a.group / 'frames.json'
doc = json.loads(metadata.read_bytes())
doc['r4FinishInputSha256'] = hashlib.sha256((a.raw / a.group / 'frames.json').read_bytes()).hexdigest()
doc['r4FinisherSha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
metadata.write_text(json.dumps(doc, indent=1) + '\n')
if a.hoplite and a.group == 'ladder_private':
    doc = json.loads(metadata.read_bytes())
    assert all(row['shadow_only_pixels'] == row['shadow_alpha_max'] == 0 for row in doc['frames'])
    doc['finish']['shadow_alpha'] = 0
    doc['finish']['ladder_ground_shadow'] = False
    metadata.write_text(json.dumps(doc, indent=1) + '\n')
