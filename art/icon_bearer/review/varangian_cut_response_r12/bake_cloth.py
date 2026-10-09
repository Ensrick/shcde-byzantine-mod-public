"""Fresh native cape and all three banners on the livelier delivery clock.

No cache reuse, mesh adjustment, filtering, wind noise, or forced return.
The accepted body path, sewn edges, weighted pendants, materials and colliders
remain protected. Only native driving time and cape air/wind envelope change.
"""
import hashlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
src = ROOT/'art/icon_bearer/review/varangian_cut_r1/bake_cloth_r5.py'
assert hashlib.sha256(src.read_bytes()).hexdigest() == '88d4c14c28d2fe6a4e95fae1480d157958c0c180aa866625649f57b8a1e5552d'
assert '--cape-air=3' in sys.argv and '--settle-cape-only' in sys.argv
code = src.read_text()
def swap(old,new):
    global code
    assert code.count(old) == 1, old
    code = code.replace(old,new)
swap('actual.collision.thickness_outer=.003;actual.collision.thickness_inner=.001', "actual.collision.thickness_outer=.010 if n=='IB_Icon_Standard' else .003;actual.collision.thickness_inner=.001")
needle = "exec(compile(code,str(__file__),'exec'),globals())"
changes = '''
swap("s0,s1=body['frames']['action'][0]+(47.112803871180276-25),body['frames']['action'][0]+(61.666666666666664-25); akeys=[]", """clock=body['retiming']; knots=clock['knots']
    def source_phase(native):
        for aa,bb in zip(knots,knots[1:]):
            if native<=bb[1]:return aa[0]+(native-aa[1])*(bb[0]-aa[0])/(bb[1]-aa[1])
        aa,bb=knots[-2:];return bb[0]+(native-bb[1])*(bb[0]-aa[0])/(bb[1]-aa[1])
    def smooth(x):
        x=min(1.,max(0.,x));return x*x*(3-2*x)
    akeys=[];wkeys=[]""")
swap("u = min(1.0, max(0.0, (f - s0) / (s1 - s0))); u = u * u * (3 - 2 * u); akeys.extend((f, CAPE_AIR + (12.0 - CAPE_AIR) * u))", """phase=source_phase(f);u=smooth((phase-107.11280387118028)/(115-107.11280387118028))
        akeys.extend((f,CAPE_AIR+(10.-CAPE_AIR)*u))
        wkeys.extend((f,smooth((phase-85)/(97-85))*(1-u)))""")
swap("{(cm.settings.path_from_id('air_damping'), 0): akeys}", "{(cm.settings.path_from_id('air_damping'), 0): akeys,(cm.settings.effector_weights.path_from_id('wind'),0):wkeys}")
swap("'cape_air_damping': CAPE_AIR,", "'cape_air_damping': CAPE_AIR, 'response_clock':body['retiming'], 'cape_effective_air_envelope':[3,10,107.11280387118028,115], 'cape_wind_envelope':[0,1,0,85,97,107.11280387118028,115], 'banner_driver_changed':True, 'cache_reuse_allowed':False,")
swap("'cape_settle_drag': [1.0, 12.0, 'phase 18 to 24'] if SETTLE else None", "'cape_settle_drag': [3.0,10.0,'source107.1128 to115'] if SETTLE else None")
swap('air 1 constant (R85W recovery drag not used)', 'native air3 during delivery,10 after source115; noiseless wind weight0 to1 to0; faster3x delivery and9x/48x recovery input clock')
'''
swap(needle,changes+'\n'+needle)
exec(compile(code,str(__file__),'exec'),globals())
