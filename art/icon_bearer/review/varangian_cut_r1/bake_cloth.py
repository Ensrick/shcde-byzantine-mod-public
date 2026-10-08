"""Re-simulate accepted Icon R85W cape and R84D weighted banners on R7 motion.

Freeze/hash the reused recipe; change only its review input/print display and
recovery-drag timing. Never modify the shared historical cloth recipe.
"""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
recipe=ROOT/'art/icon_bearer/review/tools/bake_walk_cloth_r86.py'
assert hashlib.sha256(recipe.read_bytes()).hexdigest()=='25470a652a739102410efbca62e775fe1224fddcc6dad206e7f9f6cad0d9192b'
code=recipe.read_text(encoding='utf-8')
def swap(old,new):
    global code
    assert code.count(old)==1,old
    code=code.replace(old,new)
swap('EXECUTED = Path(__file__).read_text(encoding=\'utf-8\')','EXECUTED = code')
swap("origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']", "origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']\norigprint.hide_render=True;origprint.hide_viewport=True # only one new native-conforming print drawn")
swap("pf = body['frames']['phase_frames']; s0, s1 = pf[17], pf[23]; akeys = []", "s0,s1=body['frames']['action'][0]+(47.112803871180276-25),body['frames']['action'][0]+(61.666666666666664-25); akeys=[]")
exec(compile(code,str(__file__),'exec'),globals())
