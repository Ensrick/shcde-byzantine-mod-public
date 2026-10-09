"""Targeted native scabbard clearance, preserving the R15 body and cloth recipe."""
import hashlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
src=HERE/'bake_cape_r15.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='5e82ec921092a38d106c630cbc675094c8675155cba6d4cc84f73ecd1132cfc2'
code=src.read_text().replace('IB_Cut_Response_R15_','IB_Cut_Response_R17_').replace('response_r15','response_r17').replace("revision='15'","revision='17'")
needle="exec(compile(code,str(__file__),'exec'),globals())"
assert code.count(needle)==1
injection='''
replace('DAMP=7.',"""DAMP=7.
scabbard_colliders=[o for o in cm.collision_settings.collection.objects if o.get('collision_source')=='IB_Scabbard' or o.name.endswith('_Collider_IB_Scabbard')]
assert len(scabbard_colliders)==1
scabbard_collider=scabbard_colliders[0]
assert abs(scabbard_collider.collision.thickness_outer-.003)<1e-8
old_collision_quality=cm.collision_settings.collision_quality
assert old_collision_quality==8
scabbard_collider.collision.thickness_outer=.008
cm.collision_settings.collision_quality=16
solid=next(m for m in cape.modifiers if m.type=='SOLIDIFY')
assert abs(solid.thickness-.002)<1e-8 and solid.offset==0
solid.offset=1
assert list(cape.modifiers).index(cm)<list(cape.modifiers).index(solid)
rep['scabbard_collision_correction']={'collider':scabbard_collider.name,'old_outer_margin':.003,'outer_margin':.008,'old_collision_quality':old_collision_quality,'collision_quality':16,'diagnosis':'scabbard_diagnosis.json: actual collider matches scabbard within.00019mm; native triangular cloth crossing at frame503 with no excluded/pinned contact vertices. Increase native clearance and collision iterations, no weapon/model reposition or filtered vertices.'}
rep['draw_shell_correction']={'method':'Existing2mm Solidify shell directed outward; native solver precedes draw shell.','changes':[{'object':cape.name,'thickness':solid.thickness,'old_offset':0,'offset':1}],'diagnosis':'draw_shell_diagnosis.json'}
""")
replace("'Native cape drag7 during delivery ->10 for recovery; original native cloth rest,195 sewn pins, mass/stiffness/colliders retained.'","'Native cape drag7 during delivery ->10 for recovery; rest,195 sewn pins, mass and stiffness retained. Only scabbard native margin3mm to8mm and collision iterations8 to16; rendered thickness directed outward.'")
exec(compile(code,str(__file__),'exec'),globals())
'''
code=code.replace(needle,injection)
exec(compile(code,str(__file__),'exec'),globals())
