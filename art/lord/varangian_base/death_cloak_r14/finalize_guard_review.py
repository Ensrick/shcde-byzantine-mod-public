"""All full-action gates plus the actual saved thin-wall collision audit.

Usable only after full saved geometry audits and complete visual self-review.
"""
from pathlib import Path
import hashlib
assert not Path(__file__).with_name('REJECTED_GUARD_V1.json').exists(),'Guard V1 is rejected on later mantle contacts'
lord_base=Path(__file__).with_name('finalize_clasp_review.py')
assert hashlib.sha256(lord_base.read_bytes()).hexdigest()=='76478a69e999ccd5fe5523e1f1dec74e9ddb2ad6851506f4ef3ac1f2a8e3416f'
lord_outer=lord_base.read_text().replace('unified_clasp_v1','unified_guard_v1').replace('clasp_v1','guard_v1')
lord_marker="montage=load(root/'montage_guard_v1/receipt.json')"
lord_checks="""guard=load(root/'unified_guard_v1/saved_guard_audit.json');envelope=load(root/'unified_guard_v1/pin_envelope_audit.json')
assert guard['pass_guard'] and guard['samples']==649 and guard['pins']==39 and not guard['unsafe'] and guard['minimum_distance_m']>=.005
assert guard['setup_sha256']==envelope['setup_sha256']==r['setup_sha256'] and envelope['pass_attachment_envelope']
assert r['physics_padding']==dict(body_outer=.002,cloth_distance=.002,floor_outer=.002,display_shell=.002)
assert r['helmet_guard']['parent_bone']=='Head' and r['helmet_guard']['maximum_wall_thickness_m']==.002
assert sha(here/'solid_helmet_guard.py')==r['helmet_guard_helper_sha256']=='c8228d3ac22c108434dd6a1a918d6d4be9a35033e361212e6d179c8900497959'
assert sha(root/'unified_clasp_v2/solid_guard_preflight.json')==r['helmet_guard_preflight_sha256']=='346a74a50f119d4f7564d354c6f9086207fe72977d06433c928df5193b010252'
"""
lord_injection=f"lord_marker={lord_marker!r}\nassert code.count(lord_marker)==1\ncode=code.replace(lord_marker,{lord_checks!r}+lord_marker)\n"
lord_injection+="code=code.replace('native_reopened_audit=a,floor_audit=floor,structure_audit=topo,pin_weight_audit=pins,','native_reopened_audit=a,floor_audit=floor,structure_audit=topo,pin_weight_audit=pins,saved_guard_audit=guard,pin_envelope_audit=envelope,')\n"
lord_injection+="code=code.replace('def sanitize(value):'+chr(10),'def sanitize(value):'+chr(10)+' if isinstance(value,str) and chr(47)+chr(85)+chr(115)+chr(101)+chr(114)+chr(115)+chr(47) in value.replace(chr(92),chr(47)):return Path(value.replace(chr(92),chr(47))).name'+chr(10))\n"
lord_exec="exec(compile(code,str(base),'exec'),globals())"
assert lord_outer.count(lord_exec)==1
lord_outer=lord_outer.replace(lord_exec,lord_injection+lord_exec)
exec(compile(lord_outer,str(lord_base),'exec'),globals())
