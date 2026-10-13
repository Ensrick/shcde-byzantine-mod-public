"""Same SHA256, bounded 1MiB buffers; never read huge textures whole into RAM."""
import hashlib
from pathlib import Path
def install_streaming_sha(module):
 cache={}
 def sha(path):
  p=Path(path);s=p.stat();key=(str(p.resolve()),s.st_size,s.st_mtime_ns)
  if key not in cache:
   h=hashlib.sha256()
   with p.open('rb') as f:
    for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
   cache[key]=h.hexdigest()
  return cache[key]
 module.sha=sha
