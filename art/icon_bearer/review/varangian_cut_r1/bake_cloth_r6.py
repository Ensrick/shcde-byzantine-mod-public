"""R6: damp the fast borrowed cut and resolve the thin pole before contact.

R4 native body/grips remain byte-identical. Native cloth receives constant air12
instead of air1 before recovery; the standard's collision margin is10mm. No
geometry filtering, painted flutter, wind noise or kinematic cloak animation.
"""
import hashlib,sys
from pathlib import Path
src=Path(__file__).resolve().parent/'bake_cloth_r5.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='88d4c14c28d2fe6a4e95fae1480d157958c0c180aa866625649f57b8a1e5552d'
assert '--cape-air=12' in sys.argv,'R6 constant native air damping is part of the recipe'
code=src.read_text(encoding='utf-8')
old='actual.collision.thickness_outer=.003;actual.collision.thickness_inner=.001'
assert code.count(old)==1
code=code.replace(old,"actual.collision.thickness_outer=.010 if n=='IB_Icon_Standard' else .003;actual.collision.thickness_inner=.001")
# These replacements alter only the recipe's descriptive receipt, to match air12.
old="exec(compile(code,str(__file__),'exec'),globals())"
assert code.count(old)==1
code=code.replace(old,"swap('air 1 constant (R85W recovery drag not used)', 'R6 air12 constant for the faster donor cut')\nswap(\"[1.0, 12.0, 'phase 18 to 24']\", \"[12.0, 12.0, 'constant R6 damping']\")\n"+old)
exec(compile(code,str(__file__),'exec'),globals())
