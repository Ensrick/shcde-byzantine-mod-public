"""Fault injection for native-report classification guards, not a new motion test."""
from pathlib import Path
import json,copy,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import classify_seam as checks
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'/'classification_guard_cases'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
base={n:read(H/n) for n in ['head_turn_saved_checks.json','source_sewn_zone_N.json','head_turn_scene_receipt.json','head_turn_fit_receipt_N.json']}
checks.R=R;rows=[]
for case in ['actual_native','missing_phase','missing_target','new_horse_contact','source_topology_mismatch']:
    folder=W/case;folder.mkdir(parents=True,exist_ok=False);data=copy.deepcopy(base)
    n=data['head_turn_saved_checks.json'];z=data['source_sewn_zone_N.json']
    if case=='missing_phase':n['cape_contacts'].pop()
    if case=='missing_target':
        ids=n['cape_contacts'][0].get('outside_approved_static_seam_cape_polygons',n['cape_contacts'][0].get('outside_approved_static_seam_cape_triangles'));ids.pop('Cataphract_Mace')
    if case=='new_horse_contact':
        r=n['cape_contacts'][0];ids=r.get('outside_approved_static_seam_cape_polygons',r.get('outside_approved_static_seam_cape_triangles'))
        ids['Kenchoo_Body_CC0_Gaits_PROOF']=[0];r['surface_triangle_pairs']['Kenchoo_Body_CC0_Gaits_PROOF']=1
    if case=='source_topology_mismatch':z['native_polygon_topology_sha256']='invalid source topology'
    for name,value in data.items():(folder/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
    checks.H=folder
    try:checks.classify('head_turn');passed=True
    except AssertionError:passed=False
    assert passed==(case=='actual_native'),(case,passed)
    rows.append({'case':case,'accepted':passed,'expected':case=='actual_native'})
(H/'classification_guard_regression.json').write_text(json.dumps({'result':'PASS','actual_native_baseline':checks.sha(H/'head_turn_saved_checks.json'),'cases':rows,'scope':'Actual completed native observations reused; four corrupt/missing/contact report cases refused. This validates report guards, not live graphics or new anatomy.'},indent=2)+'\n',encoding='utf8')
print('R109 native observation guards PASS: actual baseline accepted; four injected faults refused')
