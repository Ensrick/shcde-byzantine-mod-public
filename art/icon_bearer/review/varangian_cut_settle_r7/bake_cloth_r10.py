"""Native cloth driven by the accepted path on a slower late-recovery clock."""
import hashlib
from pathlib import Path
src=Path(__file__).resolve().parent/'bake_cloth.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='1b0f459f53df80477ed738f10258aba575a0681736f5b8081ecbdebce9d73a52'
code=src.read_text()
old="body['frames']['action'][0]+body['retiming']['factor']*(61.666666666666664-25)"
assert code.count(old)==1
code=code.replace(old,"body['retiming']['active_end']")
code=code.replace('whole equipped source action slowed threefold','whole equipped source path on piecewise 9x/48x clock, constant native air12')
exec(compile(code,str(__file__),'exec'),globals())
