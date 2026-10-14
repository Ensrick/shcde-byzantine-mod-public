"""Freeze unsaved migration failure, normalize tuple/list payload before immutable profile."""
import json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';D=O/'failures/guard_migration_a';D.mkdir(parents=True)
paths=[H/'migrate.py',H/'guard_regression.py',H/'arm_fk.py']+[O/n for n in ['guard_regression.err','guard_regression.log','guard_regression_worker.json']]
for p in paths:shutil.copy2(p,D/p.name)
(D/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'UNSAVED_NATIVE_MIGRATION_SERIALIZATION_FAILED','cause':'New driver variables were tuples, frozen JSON returns lists; exact equality correctly refused before a trial pose or scene save. Normalize JSON payload once before freezing, as original installer does. Limits/guards unchanged.','files':{p.relative_to(R).as_posix():hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in paths}},indent=2)+'\n')
s=(H/'migrate.py').read_text();old="rig['R4_arm_profile']=json.dumps(p)";assert s.count(old)==1;(H/'migrate_b.py').write_text(s.replace(old,"p=json.loads(json.dumps(p));rig['R4_arm_profile']=json.dumps(p)"));s=(H/'guard_regression.py').read_text().replace('import migrate,arm_fk','import migrate_b as migrate,arm_fk');(H/'guard_regression_b.py').write_text(s)
