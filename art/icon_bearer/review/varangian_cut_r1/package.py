"""Encode verified production frames; no AI/pixel editing of the unit."""
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/victory_r8/compose_media.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='0af4e748cf317098062a12738f5b50599f8d22075326e2fda3cc7dfe7bb99e23'
code=src.read_text(encoding='utf-8')
assert code.count('(85,101,119,133,157,175)')==1
code=code.replace('(85,101,119,133,157,175)','(85,101,105,108,120,160)')
code=code.replace('victory_','cut_').replace('All69 phases','All76 phases')
exec(compile(code,str(__file__),'exec'),globals())
