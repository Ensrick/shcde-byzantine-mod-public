"""Keep the existing conservative recovered-boundary guard unchanged."""
import hashlib, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/varangian_cut_settle_r7/measure_settle.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='27eab1d3813c10df4a8afad38dba4dc55272d41ee9a88fc737e44548ec48ed03'
sys.dont_write_bytecode=True
sys.path.insert(0,str(src.parent))
exec(compile(src.read_text(),str(__file__),'exec'),globals())
