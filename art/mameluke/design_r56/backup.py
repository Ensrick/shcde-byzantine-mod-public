"""Small verified review backup; large unchanged baseline inputs stay external."""
from pathlib import Path
import zipfile,json,hashlib
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r56')
dest=Path('C:/Users/danjo/Downloads/Mameluke_R56_Saddle_Coverage_Review.zip')
files=[(p,'recipe/'+p.name) for p in sorted(H.iterdir()) if p.is_file() and p.name!='backup_receipt.json']
for n in ('Saddle_Coverage_Underlap_R56.blend','saddle_coverage.npz','saddle_gap_before_after.jpg','saddle_coverage_gallop.gif','coverage_complete_stride.jpg','assembly.json'):
    files.append((O/n,'review/'+n))
files.append((H.parent/'CURRENT_BARDING.json','baseline/CURRENT_BARDING.json'))
checks=[]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as f:
    for p,name in files:
        f.write(p,name);checks.append({'entry':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with zipfile.ZipFile(dest) as f:
    assert f.testzip() is None
    for row in checks:assert hashlib.sha256(f.read(row['entry'])).hexdigest()==row['sha256']
(H/'backup_receipt.json').write_text(json.dumps({'zip':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'crc_and_entry_hashes_verified':True,'entries':checks,'external_baseline':'Original_R52_Frozen_Assembly.blend / original_assembly.npz retained in D:/CodexArt/shcde-mameluke-design/design_r56. Source reconstruction and original protected inputs are documented in README.'},indent=2),encoding='utf-8')
print('## R56 review backup verified',dest)
