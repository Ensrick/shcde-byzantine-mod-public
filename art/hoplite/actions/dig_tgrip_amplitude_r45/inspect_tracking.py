import json,importlib.util,difflib
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
paths=[p for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc' and (p.suffix!='.blend' or p.name in ('level_start.blend','hoplite_tgrip_motion.blend','hoplite_tgrip_motion_a.blend'))]
print('OWN_REVIEW_FILE_COUNT',len(paths),dict(Counter(p.suffix for p in paths)))
for f in ('WORK_LOG.md','DESIGN.md'):
 b=(ROOT/f).read_bytes()
 try:b.decode('utf-8');print(f,'UTF8')
 except UnicodeDecodeError as e:print(f,'Foreign legacy byte preserved at',e.start)
spec=importlib.util.spec_from_file_location('_r45_project_items',ROOT/'tools/project_work_items.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
data=mod.load_and_check();wanted=mod.render(data);raw=(ROOT/'ISSUES.md').read_bytes();start=raw.index(mod.START);end=raw.index(mod.END)+len(mod.END);current=raw[start:end]+b'\n'
def rows(block):return {r.split(b'|')[1].strip().decode('utf-8','replace'):r for r in block.splitlines() if r.startswith(b'| ')}
actual,expected=rows(current),rows(wanted);changed=[k for k in expected if actual.get(k)!=expected[k]]
owned=[k for k in expected if k=='U-HOP' or k.startswith('U-HOP-02 -')]
assert len(owned)==2 and all(actual[k]==expected[k] for k in owned)
report={'schema':'hoplite_r45_owned_tracking_validation/1','structured_references_dependencies_completion_passed':True,'owned_Hoplite_rows_match_renderer':True,'full_noargs_delivery_section_validation_passed':current==wanted,'foreign_row_mismatches':changed,'normalised_lines_match':current.splitlines()==wanted.splitlines(),'scope':'Only owned U-HOP/U-HOP-02 rows were rendered/spliced. Foreign board rows and foreign legacy Markdown bytes preserved.'}
(H/'out/tracking_validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2))
