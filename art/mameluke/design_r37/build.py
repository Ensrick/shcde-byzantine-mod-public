"""Slightly darken the approved R35 red plate finish; preserve both trims."""
import bpy, json, hashlib
from pathlib import Path
H = Path(__file__).resolve().parent
D = Path('D:/CodexArt/shcde-mameluke-design/design_r37')
FACTOR = .78  # linear albedo; approximately 11% darker displayed midtones
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
parent = json.loads((H.parent/'design_r35/manifest.json').read_text())
variants = []
for source in parent['variants']:
    src = Path(source['candidate'])
    assert sha(src) == source['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(src))
    bpy.context.preferences.filepaths.save_version = 0
    edits = []
    for change in source['changes']:
        mat = bpy.data.materials[change['candidate_material']]
        for node in mat.node_tree.nodes:
            if node.name in ('Original_Plate_Detail_Helmet_Dark_Metal_R8', 'Helmet_Nongold_Palette_R8'):
                indices = (1, 2)
            elif node.name == 'Matching helmet steel R33' or node.name.endswith('deep ruddy red R35'):
                indices = (2,)
            else:
                continue
            for index in indices:
                old = list(node.inputs[index].default_value)
                new = [v * FACTOR for v in old[:3]] + [old[3]]
                node.inputs[index].default_value = new
                edits.append({'material': mat.name, 'node': node.name,
                              'input': index, 'before': old, 'after': new})
    assert len(edits) == 11, len(edits)
    dest = D/f'Mameluke_Darker_Ruddy_Red_{source["trim"].title()}_Trim_R37.blend'
    dest.parent.mkdir(parents=True, exist_ok=True)
    assert not dest.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    variants.append({'finish': source['finish'], 'trim': source['trim'],
                     'source': str(src), 'source_sha256': sha(src),
                     'candidate': str(dest), 'candidate_sha256': sha(dest), 'edits': edits})
manifest = {'variants': variants, 'linear_red_albedo_multiplier': FACTOR,
            'review_directory': str(D/'review'), 'installed': False,
            'scope': 'Only existing R35 red armor palette values darkened. Both trims, cloth, geometry, pose and PBR detail preserved.'}
(H/'manifest.json').write_text(json.dumps(manifest, indent=2))
print('## R37 both darker red variants saved', flush=True)
