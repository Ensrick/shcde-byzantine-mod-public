"""Verify saved R23 gear and replace only its two packaged cross variants."""
import json,sys,runpy,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_cross_border_r23';SHIELDS=R/'art/cataphract/shields'
keys={'long_kite/cross_bs_gold','almond_kite/cross_bs_gold'}
before=json.loads((SHIELDS/'catalog.json').read_text());untouched={v['key']:v for v in before['entries'] if v['key'] not in keys}
runpy.run_path(str(Path(__file__).with_name('verify_saved.py')),run_name='__main__')
sys.argv=['package.py','--','--keys',*sorted(keys)]
runpy.run_path(str(SHIELDS/'package.py'),run_name='__main__');sys.argv=['verify_package.py']
runpy.run_path(str(SHIELDS/'verify_package.py'),run_name='__main__')
after=json.loads((SHIELDS/'catalog.json').read_text())
for v in after['entries']:
 if v['key'] not in keys:
  assert v==untouched[v['key']]
  assert hashlib.sha256((R/v['library']).read_bytes()).hexdigest()==v['library_sha256']
(OUT/'package_update_checks.json').write_text(json.dumps({'replaced_keys':sorted(keys),'other_ten_catalog_entries_and_library_bytes_unchanged':True,'all_twelve_isolated_libraries_verified':True,'atlas_exported':False,'installed':False},indent=2))
print('## R23 packaging complete; other ten libraries unchanged',flush=True)
