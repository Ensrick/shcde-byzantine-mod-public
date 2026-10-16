"""Source-only acceptance inventory. Never equate numeric checks with visual QA."""
from pathlib import Path
import json,hashlib,ast
H=Path(__file__).parent;root=H.parent;checks=[]
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for folder in ['design_r116','design_r117','design_r118']:
 for path in (root/folder).glob('*.py'):ast.parse(path.read_text(encoding='utf-8'));checks.append({'python_syntax':str(path)})
for style in ['scale','lamellar']:
 row=json.loads((H/(style+'_audit.json')).read_text());assert sha(row['scene'])==row['sha256'];checks.append({'clock_native':row['scene'],'sha256':row['sha256']})
 for kind in ['ordinary_saber','arrow_saber','ordinary_lance','arrow_lance','cheer_saber','cheer_lance']:
  row=json.loads((root/'design_r117'/f'{style}_{kind}_native_palette.json').read_text());assert sha(row['scene'])==row['sha256'];checks.append({'action_native':row['scene'],'sha256':row['sha256']})
palettes=json.loads((root/'design_r118/palettes.json').read_text());assert len(palettes['palettes'])==20 and sha(palettes['library'])==palettes['sha256'];checks.append({'approved_material_library':palettes['library'],'sha256':palettes['sha256'],'palettes':20})
audit=json.loads((root/'design_r118/all_palette_source_audit.json').read_text());assert audit['complete'] and len(audit['cases'])==20
for axis,expected in [('style',2),('finish',5),('trim',2),('weapon',2),('team',8),('coat',5)]:assert len({row['selection'][axis] for row in audit['cases']})==expected
layers=json.loads((H/'layer_source_probe.json').read_text());assert len(layers)==2
orbits=json.loads((root/'design_r118/source_view_probe.json').read_text());assert len(orbits)==2 and all(len(r['checks'])==8 for r in orbits)
blocked=Path('C:/Users/danjo/source/repos/.storage-maintenance/initial-cleanup.inprogress').exists();result={'source_preparation_pass':True,'checks':checks,'full_palette_axis_coverage':True,'this_source_audit_certifies_visual_acceptance':False,'game_export_or_install':False,'initial_storage_cleanup_blocking_at_check_time':blocked};(H/'PREPARATION_CHECKS.json').write_text(json.dumps(result,indent=2)+'\n');print('Native sources verified: 2 clocks, 12 actions, 20 palettes; 8 team / 5 solid-coat selectors; two eight-facing unchanged-surface audits. Source audit is separate from visual review.')
