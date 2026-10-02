"""Use the exact production appearance renderer; add only the new private attack slots."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=HERE.parent/'game_ready_r1/render.py'
code=source.read_text(encoding='utf-8')
insertion="""
original_attack_attach=b2.attach_spear_to_palm
def attack_attach(ctx,height=None):
    if not hasattr(ctx,'approved_attack_fingers'):ctx.approved_attack_fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
    result=original_attack_attach(ctx,height)
    ctx.finger_pose={n:q.copy() for n,q in ctx.approved_attack_fingers.items()}
    for n,q in ctx.finger_pose.items():ctx.rig.pose.bones[n].rotation_quaternion=q
    bpy.context.view_layer.update()
    return result
b2.attach_spear_to_palm=attack_attach
attack_blocks={f'attack_{kind}_{pitch}':ki*3+pi for ki,kind in enumerate(('low','high','overhand')) for pi,pitch in enumerate(('up','level','down'))}
for name,index in attack_blocks.items():
    carrier.BLOCKS[name]=dict(first=index*256,last=(index+1)*256-1,base=index*256,phases=range(32),facings=range(8),alt=False)
"""
code=code.replace('def slot(block,phase,facing):',insertion+'\ndef slot(block,phase,facing):\n    if block in attack_blocks:return f"body_pikeman_attack-{carrier.slot(block,phase,facing)}"')
assert insertion in code
exec(compile(code,str(source),'exec'),globals())
