"""Retain every full-action review gate, scoped to the supported new cloth.

The rejected rear-only construction remains blocked by its own finalizer.
This file is usable only after full saved audits, image review and transport.
"""
from pathlib import Path
import hashlib,json
base=Path(__file__).with_name('finalize_unified_review.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='91cf50e566f8beda4e2cf2bf03808c1f98bad546c453bcab5a3c3a9d7327ed30'
assert not (base.parent/'PROPOSED_REVIEW.json').exists()
code=base.read_text()
guard="assert not (here/'REJECTED_UNIFIED_V4.json').exists(),'V4 is visually rejected; numeric checks cannot promote it'\n"
assert code.count(guard)==1;code=code.replace(guard,'')
for old,new in [('unified_v4','unified_clasp_v1'),('montage_unified_clasp_v1','montage_clasp_v1'),('contact_pages_unified_clasp_v1','contact_pages_clasp_v1'),('decode_unified_clasp_v1','decode_clasp_v1'),('process_waiter.json','process_completion.json')]:
 assert old in code;code=code.replace(old,new)
old="assert pins['pass_neckline_only'] and pins['positive_weights']==33 and set(pins['pins'])==set(range(1491,1491+33)) and pins['setup_sha256']==r['setup_sha256']"
new="""sockets=load(root/'front_socket_preflight_v2.json');assert sockets['pass_socket_margin'] and sockets['samples']==649 and sockets['minimum_surface_distance_m']>=.005
assert len(sockets['front_pins'])==6 and all(len(s['indices'])==3 for s in sockets['supports'])
assert sockets['source_sha256']==r['source_sha256'] and sha(root/'front_socket_preflight_v2.json')==r['socket_preflight_sha256']==pins['socket_preflight_sha256']
assert pins['pass_socket_map'] and pins['positive_weights']==39 and set(pins['pins'])==set(range(1491,1491+33))|set(sockets['front_pins']) and pins['setup_sha256']==r['setup_sha256']
assert r['front_pins']==sockets['front_pins']"""
assert code.count(old)==1;code=code.replace(old,new)
assert code.count("r['actual_pin_weight_count']==33")==1;code=code.replace("r['actual_pin_weight_count']==33","r['actual_pin_weight_count']==39")
old='One connected native-simulated mantle/seam/cape with fixed fitted3D rest,33 actual chest-driven previously audited rear collar pins, gravity-only, actual body/equipment/floor collisions. Front mantle physically free. Source cloak layers archived; body/assets/actions unchanged.'
new='One connected native-simulated mantle/seam/cape with fixed fitted3D rest,33 audited rear collar pins plus6 fixed original fabric supports adjacent to the actual chest clasp. Gravity-only, actual body/equipment/floor collisions. Source cloak layers archived; body/assets/actions unchanged.'
assert code.count(old)==1;code=code.replace(old,new)
marker='native_reopened_audit=a,floor_audit=floor,structure_audit=topo,pin_weight_audit=pins,'
assert code.count(marker)==1;code=code.replace(marker,marker+'front_socket_preflight=sockets,')
exec(compile(code,str(base),'exec'),globals())
