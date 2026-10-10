"""Delete only this case's redundant failed trial copies after final checks pass."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=(H/'out').resolve();rows=[];assert not (OUT/'cleanup_receipt.json').exists()
for unit,receipt in [('vanguard','vanguard_bad_orientation_transfer.json'),('sentinel','sentinel_bad_reference_transfer.json'),('sentinel','sentinel_clearance2_transfer.json')]:
 check=json.loads((OUT/f'{unit}_saved_checks.json').read_bytes());assert check['passed'] and check['equipped_geometry_passed'];r=json.loads((OUT/receipt).read_bytes());p=(ROOT/r['candidate']['path']).resolve();assert p.parent==OUT and p.name in ('vanguard_dig_trial.blend','sentinel_dig_trial.blend','sentinel_dig_trial2.blend');assert p!=ROOT/check['candidate']['path']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate']['sha256'];rows.append({'path':p.relative_to(ROOT).as_posix(),'sha256':r['candidate']['sha256'],'bytes':p.stat().st_size,'attachment_record':str((OUT/receipt).relative_to(ROOT))})
receipt={'schema':'r48_owned_temporary_cleanup/1','removed':rows,'bytes_recovered':sum(r['bytes'] for r in rows),'preserved':'Final3 scenes; immutable approved R47 and receiving original scenes; failed attachment matrices/checks/logs/native key boards. replay_equipment_trial.py can reconstruct kit state from final unchanged body, but not original file bytes.'}
(OUT/'cleanup_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
for row in rows:
 p=(ROOT/row['path']).resolve();assert p.parent==OUT;p.unlink()
print('REMOVED_OWN_TEMPORARY_MB',round(receipt['bytes_recovered']/1e6,1))
