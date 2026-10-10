"""Pinned original resource-gated controller for13 triangular action groups."""
import hashlib
import sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H.parent/'game_ready_r135'))
provider=H.parent/'game_ready_r135/resume_pattern_banks.py'
assert hashlib.sha256(provider.read_bytes()).hexdigest()=='fc28f60e01638dcd953c5673a0d2926c6498aaa1dc161fe0286677fa196aa0d7'
text=provider.read_text()
changes=[("H=Path(__file__).resolve().parent;R=H.parents[2]","H=Path(__file__).resolve().parents[1]/'game_ready_r135';R=H.parents[2]"),
 ("str(H/'render.py')","str(R/'art/vanguard/game_ready_r138/render_triangle.py')"),
 ("ALL12 GROUPS9 PATTERNS EXPORTED","ALL13 TRIANGULAR GROUPS9 PATTERNS EXPORTED")]
for old,new in changes:
 assert text.count(old)==1,('Changed original exporter',old)
 text=text.replace(old,new)
exec(compile(text,str(provider),'exec'),globals())
