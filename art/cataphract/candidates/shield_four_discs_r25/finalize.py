"""Verify and replace only the two disc-pattern libraries; preserve both B assets."""
import json,sys,runpy,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_four_discs_r25';SHIELDS=R/'art/cataphract/shields'
keys={'long_kite/four_discs_gold','almond_kite/four_discs_gold'}
before=json.loads((SHIELDS/'catalog.json').read_text())
# Record today's explicit B approval as metadata only, before the byte checks.
for v in before['entries']:
 if v['pattern']=='cross_bs':v['author_review']='R23 B cross accepted; preserve unchanged (2026-10-03)'
(SHIELDS/'catalog.json').write_text(json.dumps(before,indent=2))
untouched={v['key']:v for v in before['entries'] if v['key'] not in keys}
runpy.run_path(str(Path(__file__).with_name('verify_saved.py')),run_name='__main__')
sys.argv=['package.py','--','--keys',*sorted(keys)];runpy.run_path(str(SHIELDS/'package.py'),run_name='__main__');sys.argv=['verify_package.py'];runpy.run_path(str(SHIELDS/'verify_package.py'),run_name='__main__')
after=json.loads((SHIELDS/'catalog.json').read_text())
for v in after['entries']:
 if v['key'] not in keys:
  assert v==untouched[v['key']] and hashlib.sha256((R/v['library']).read_bytes()).hexdigest()==v['library_sha256']
(OUT/'package_update_checks.json').write_text(json.dumps({'updated_keys':sorted(keys),'b_approval_metadata_updated_only':True,'other_twelve_entries_and_library_bytes_unchanged_after_approval_metadata':True,'both_b_asset_library_bytes_unchanged':True,'all_fourteen_isolated_libraries_verified':True,'atlas_exported':False,'installed':False},indent=2));print('## smaller-disc packaging complete; both B assets and other twelve libraries unchanged',flush=True)
