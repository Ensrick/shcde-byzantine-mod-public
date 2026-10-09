"""Reopened full equipped checks, same protected model and selectors."""
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/varangian_cut_r1/audit.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='d2ad83b5eef58136ecb2fc8858610250ccdde1846b16aa2e0f334c441450b448'
exec(compile(src.read_text(),str(__file__),'exec'),globals())
if full:
    assert not any(summary['cloth_helmet_max'].values()),'Native cloth crosses equipped helmet'
    assert not any(summary['cape_body_max'].values()),'Native cape crosses actual body/equipment; do not present as passed'
