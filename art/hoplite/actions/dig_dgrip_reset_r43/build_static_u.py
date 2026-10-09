"""Save anatomy-passing diagnostic with explicit unresolved costume contacts.

Not a finished/equipped candidate. Source geometry, fingers, hard arm policy,
signed wrist cone, full declared sockets, soles and shield mount still gate save.
Actual costume crossings stay RED in the receipt and review status.
"""
from pathlib import Path
H=Path(__file__).resolve().parent
wrapper=(H/'build_static_t.py').read_text(encoding='utf-8').replace('fresh_end_grip_t','fresh_end_grip_u')
marker="exec(compile(s,str(H/'build_static_n.py'),'exec'))"
assert wrapper.count(marker)==1
inject='''s=s.replace(":raise ValueError('New skin/shield contacts')",":row['equipped_contacts_open']=True")
s=s.replace("'DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY'","'DIAGNOSTIC_NATIVE_CHECKS_PASS_CONTACTS_OPEN'")
s=s.replace("R43_NEW_END_GRIP_STATIC_STANCE","R43_UNAPPROVED_POSE_DIAGNOSTIC_COSTUME_AND_GRASP_FIT_OPEN")
(H/'build_static_u_native.py').write_text(s,encoding='utf-8')
exec(compile(s,str(H/'build_static_u_native.py'),'exec'))'''
wrapper=wrapper.replace(marker,inject)
exec(compile(wrapper,str(H/'build_static_t.py'),'exec'))
