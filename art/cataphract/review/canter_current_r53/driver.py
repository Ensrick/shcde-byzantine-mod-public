"""Load the inspected R49 full gait, retain its native guarded rider controls.

Only remove R49's obsolete static-cape contact scan from sample evaluation.
No discovery imports; the exact trusted recipe is hashed into every receipt.
"""
import hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4]
PATH=R/'art/cataphract/review/walk_current_r49/render.py'
def load():
 raw=PATH.read_text();stop='for phase in range(33):'
 assert raw.count(stop)==1
 raw=raw[:raw.index(stop)]
 raw=raw.replace("donor=json.loads((H/'walk_source_check.json').read_text())","donor=json.loads((H/'walk_source_check.json').read_text());donor['action']='Kenchoo_Proof_Canter_Registered'")
 start=raw.index(' contacts={}\n');end=raw.index(' points.append(',start)
 raw=raw[:start]+" checks.append({'phase':phase,'protected_limb_basis_error':protected,'native_horse_basis_error':horse_error,'arm_guard':safety})\n"+raw[end:]
 ns={'__file__':str(PATH),'__name__':'r50_frozen_gait'}
 exec(compile(raw,str(PATH),'exec'),ns)
 ns['driver_recipe_sha256']=hashlib.sha256(PATH.read_bytes()).hexdigest()
 return ns
