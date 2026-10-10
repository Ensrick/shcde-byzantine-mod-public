"""Adapt the existing scoped commit helper to camera-only R49 ownership."""
from pathlib import Path
H=Path(__file__).resolve().parent
ROOT=H.parents[3]
p=ROOT/'art/hoplite/actions/dig_equipped_shared_r48/commit_review.py'
t=p.read_text(encoding='utf-8').replace('R48','R49').replace('r48','r49')
def swap(old,new):
 global t
 assert old in t,old
 t=t.replace(old,new)
swap("extras = ['art/shared_motions/apply_dense_human_dig.py','art/shared_motions/banks/dig_r47_approved.json']", "extras = []\nrender_dirs = [ROOT/'art/hoplite/actions/dig_equipped_shared_r48/out'/name for name in ('r49_shield_keys','r49_shield_keys_b','r49_shield_loop')]")
swap('HOPLITE_R49_APPROVED_DIG','HOPLITE_R49_SCOPE')
begin=t.index('assert set(keys) <= {')
end=t.index('work_items =',begin)
t=t[:begin]+"assert set(keys) <= {'latest_request','manifest','current_review_notes','preview','current_direction_review','next_work','author_feedback','current_dig_candidate','current_shared_dig_candidate'}\n"+t[end:]
swap("value=json.loads(base);value['motions']['dig_r47_approved']=copy.deepcopy(catalog['motions']['dig_r47_approved'])\n        for k in ('current_approved_dig_source','current_dig_review_candidate','active_dig_correction'):value[k]=copy.deepcopy(catalog[k])", "value=json.loads(base)\n        value['motions']['dig_r47_approved']['receiver_equipment_feedback']=catalog['motions']['dig_r47_approved']['receiver_equipment_feedback']\n        value['current_dig_equipment_review']=catalog['current_dig_equipment_review']")
swap("        item['status'] = dig['status']\n",'')
swap("        item['acceptance'] = dig['acceptance']\n",'')
swap('2026-10-09 Hoplite R49 animation direction:','2026-10-09 Hoplite R49 scope direction:')
begin=t.index('paths = []')
end=t.index('owned = ',begin)
t=t[:begin]+'''paths = []
for folder in [H,*render_dirs]:
    for p in folder.rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.pyc','.tmp','.blend'):
            continue
        paths.append(p.relative_to(ROOT).as_posix())
paths = sorted(set(paths))
prefixes=[folder.relative_to(ROOT).as_posix()+'/' for folder in [H,*render_dirs]]
assert len(paths)<1200 and all(any(p.startswith(prefix) for prefix in prefixes) for p in paths)
'''+t[end:]
swap('Approve and share Hoplite digging with back-mounted shields and equipped receivers', 'Show close Hoplite back shield and record unit-owner scope')
swap('commit: Hoplite R49 native motion review','commit: Hoplite R49 back shield visibility review')
swap("H.relative_to(ROOT).as_posix(),*extras", "H.relative_to(ROOT).as_posix(),*[p.relative_to(ROOT).as_posix() for p in render_dirs]")
(H/'commit_review.py').write_text(t,encoding='utf-8')
print('Prepared R49 camera-only scoped commit helper')
