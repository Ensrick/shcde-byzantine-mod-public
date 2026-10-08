"""R8: same slowed complete body; native cotton air1 instead of air12."""
import hashlib,sys
from pathlib import Path
src=Path(__file__).resolve().parent/'bake_cloth.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='1b0f459f53df80477ed738f10258aba575a0681736f5b8081ecbdebce9d73a52'
assert '--cape-air=1' in sys.argv and '--settle-drag' not in sys.argv
code=src.read_text()
assert code.count("assert '--cape-air=12' in sys.argv")==1
code=code.replace("assert '--cape-air=12' in sys.argv","assert '--cape-air=1' in sys.argv")
code=code.replace('Native air12 constant, whole equipped source action slowed threefold','Native air1 constant; slowed whole source action, no recovery air12 keys')
exec(compile(code,str(__file__),'exec'),globals())
