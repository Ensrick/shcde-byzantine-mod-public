"""Hash-pinned original full equipped checker/renderer, this fresh round only."""
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/"art/icon_bearer/review/varangian_cut_r1/audit.py"
assert hashlib.sha256(src.read_bytes()).hexdigest()=="d2ad83b5eef58136ecb2fc8858610250ccdde1846b16aa2e0f334c441450b448"
exec(compile(src.read_text(),str(__file__),"exec"),globals())
