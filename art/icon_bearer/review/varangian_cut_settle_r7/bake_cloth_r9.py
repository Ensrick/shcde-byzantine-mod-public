"""R9: restore air12, ninefold source clock, native cloth only."""
import hashlib
from pathlib import Path
src=Path(__file__).resolve().parent/'bake_cloth.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='1b0f459f53df80477ed738f10258aba575a0681736f5b8081ecbdebce9d73a52'
code=src.read_text().replace('whole equipped source action slowed threefold','whole equipped source action slowed ninefold')
exec(compile(code,str(__file__),'exec'),globals())
