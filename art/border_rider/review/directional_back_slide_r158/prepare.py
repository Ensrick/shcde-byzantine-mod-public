"""Clone the approved R157C equipment recipe into isolated directional trials."""
import hashlib
import json
from pathlib import Path

O = Path(__file__).resolve().parent
R = O.parents[3]
BASE = R / 'art/border_rider/review/back_slide_r157'
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def change(s, old, new):
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old, new)
bank_path = R / 'art/border_rider/review/bow_invisible_r147/inputs.json'
bank = json.loads(bank_path.read_bytes())
approval = json.loads((BASE / 'approval.json').read_bytes())
assert sha(R / approval['candidate']) == approval['candidate_sha256']
case = {'round': 'R158A', 'author_request': 'Good, now show me the far-right and rear shots with the lance sliding naturally along his back.',
        'approved_forward': approval, 'direction_mapping': {'standing_aim_3': 'far-right / rear-right +135 degrees', 'standing_aim_4': 'rear 180 degrees; original chosen turn retained'},
        'allowed': 'Add carried-lance guide, rigid shaft and fitted sling only; preserve original directional assembly and motion.',
        'active_source': False, 'installed': False, 'unit_owner': 'Claude; narrow author-directed art preview by Sol',
        'dependencies': {}, 'sources': []}
for name in ('build_C.py', 'audit_C.py', 'render_C.py', 'torso_hull.py', 'back_support_recipe_C.json', 'approval.json'):
    path = BASE / name
    case['dependencies'][path.relative_to(R).as_posix()] = sha(path)
for relative in ('art/border_rider/review/soft_sling_shot_r156/streaming_hash.py', 'art/border_rider/review/stowed_lance_r144/geometry_reader.py'):
    case['dependencies'][relative] = sha(R / relative)
O.joinpath('_work').mkdir(exist_ok=True)
for ident in ('standing_aim_3', 'standing_aim_4'):
    row = next(a for a in bank['actions'] if a['id'] == ident)
    assert sha(R / row['candidate']) == row['candidate_sha256']
    case['sources'].append(row)
    tag = ident + '_A'
    source = (BASE / 'build_C.py').read_text()
    source = change(source, "src=R/r155['source'];assert read.sha(src)==r155['source_sha256'];", "direction=json.loads((O/'case.json').read_bytes());direction=next(a for a in direction['sources'] if a['id']=='" + ident + "');src=R/direction['candidate'];assert read.sha(src)==direction['candidate_sha256'];")
    source = change(source, "import torso_hull", "sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))\nimport torso_hull")
    source = change(source, "'source':r155['source'],'source_sha256':r155['source_sha256']", "'source':direction['candidate'],'source_sha256':direction['candidate_sha256']")
    source = source.replace('R157_', 'R158_').replace('## R157', '## R158')
    source = source.replace('_C.npz', '_' + tag + '.npz').replace('_C.json', '_' + tag + '.json')
    source = change(source, 'Border_Rider_Back_Slide_R157C.blend', 'Border_Rider_' + ident + '_Back_Slide_R158A.blend')
    source = source.replace('build_C.json', 'build_' + tag + '.json')
    source = source.replace('Complete standing-forward shot only', 'Complete ' + ident + ' only')
    source = source.replace('Complete stationary forward source clock only.', 'Complete ' + ident + ' source clock only.')
    (O / ('build_' + ident + '.py')).write_text(source, encoding='utf-8')
    source = (BASE / 'audit_C.py').read_text().replace('R157_', 'R158_').replace('## R157', '## R158')
    source = change(source, 'import torso_hull', "sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))\nimport torso_hull")
    source = source.replace('build_C.json', 'build_' + tag + '.json').replace('build_C_portable.json', 'build_' + tag + '_portable.json')
    source = source.replace('back_support_recipe_C.json', 'back_support_recipe_' + tag + '.json').replace('saved_audit_C.json', 'saved_audit_' + tag + '.json')
    source = source.replace('Complete stationary forward source clock only.', 'Complete ' + ident + ' source clock only.')
    (O / ('audit_' + ident + '.py')).write_text(source, encoding='utf-8')
    source = (BASE / 'render_C.py').read_text()
    source = change(source, 'from streaming_hash import install_streaming_sha', "sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))\nfrom streaming_hash import install_streaming_sha")
    source = source.replace('build_C.json', 'build_' + tag + '.json').replace('build_C_portable.json', 'build_' + tag + '_portable.json')
    source = source.replace('render_C', 'render_' + tag).replace('R157_Source_Review', 'R158_Source_Review').replace('## R157', '## R158')
    (O / ('render_' + ident + '.py')).write_text(source, encoding='utf-8')
(O / 'case.json').write_text(json.dumps(case, indent=2) + '\n', encoding='utf-8')
print('Prepared separate far-right and rear trials; approved forward remains frozen.')
