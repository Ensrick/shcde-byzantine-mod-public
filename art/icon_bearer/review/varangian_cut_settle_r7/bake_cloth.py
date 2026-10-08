"""Same R6 cloth recipe, actual equipment and slowed full-action inputs."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/varangian_cut_r1/bake_cloth_r5.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='88d4c14c28d2fe6a4e95fae1480d157958c0c180aa866625649f57b8a1e5552d'
assert '--cape-air=12' in sys.argv
code=src.read_text()
def replace(old,new):
    global code
    assert code.count(old)==1,old
    code=code.replace(old,new)
replace('actual.collision.thickness_outer=.003;actual.collision.thickness_inner=.001',"actual.collision.thickness_outer=.010 if n=='IB_Icon_Standard' else .003;actual.collision.thickness_inner=.001")
replace('s0,s1=body[\'frames\'][\'action\'][0]+(47.112803871180276-25),body[\'frames\'][\'action\'][0]+(61.666666666666664-25); akeys=[]',"s0,s1=body['frames']['action'][0]+body['retiming']['factor']*(47.112803871180276-25),body['frames']['action'][0]+body['retiming']['factor']*(61.666666666666664-25); akeys=[]")
needle="exec(compile(code,str(__file__),'exec'),globals())"
replace(needle,"swap('air 1 constant (R85W recovery drag not used)', 'Native air12 constant, whole equipped source action slowed threefold')\nswap(\"[1.0, 12.0, 'phase 18 to 24']\", \"[12.0, 12.0, 'constant R6 damping; slowed R7 inputs']\")\n"+needle)
exec(compile(code,str(__file__),'exec'),globals())
