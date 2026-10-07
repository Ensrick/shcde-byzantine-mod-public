"""Freeze four material-only variants from their exact approved native scenes."""
import hashlib, json, sys
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
UNIT=HERE.parents[1]
DEST=Path('D:/CodexArtReviews/sentinel_shields_finish_r63/candidates')
DEST.mkdir(parents=True,exist_ok=True)
art=json.loads((HERE/'artwork_checks.json').read_text())
inventory=json.loads((UNIT/'shield_patterns_r15/APPROVED_PATTERNS.json').read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def protected():
    data={}
    for o in bpy.data.objects:
        if o.type=='MESH':
            data[o.name]=([tuple(v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],
                          [p.material_index for p in o.data.polygons],
                          [(u.name,[tuple(v.uv) for v in u.data]) for u in o.data.uv_layers],
                          [tuple((g.group,g.weight) for g in v.groups) for v in o.data.vertices])
        elif o.type=='ARMATURE':
            data[o.name]=[(p.name,[list(row) for row in p.matrix_basis]) for p in o.pose.bones]
    return hashlib.sha256(repr(data).encode()).hexdigest()
rows=[]
for item in inventory['patterns']:
    key=item['key']
    if key not in art['patterns']:
        continue
    source=UNIT/item['candidate']
    assert sha(source)==item['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source))
    before=protected()
    mat=next(m for m in bpy.data.materials if m.get('sentinel_pattern')==key)
    node=mat.node_tree.nodes['Hoplite_round_artwork']
    old_image=node.image
    image=bpy.data.images.load(str(HERE/'artwork'/f'{key}.png'),check_existing=False)
    image.name=f'Sentinel_{key}_WhiteGold_R63'
    image.pack();node.image=image
    assert protected()==before
    path=DEST/f'Sentinel_{key}_R63.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert protected()==before
    mat=next(m for m in bpy.data.materials if m.get('sentinel_pattern')==key)
    packed=mat.node_tree.nodes['Hoplite_round_artwork'].image.packed_file.data
    assert hashlib.sha256(packed).hexdigest()==art['patterns'][key]['artwork_sha256']
    rows.append({'key':key,'source':item['candidate'],'source_sha256':item['candidate_sha256'],
                 'candidate':str(path),'candidate_sha256':sha(path),'protected_mesh_uv_weights_face_material_indices_and_pose_exact':True,
                 'packed_artwork_sha256':hashlib.sha256(packed).hexdigest()})
    item.update(candidate=str(path),candidate_sha256=sha(path),status='requested color revision, author preview pending')
inventory={'date':'2026-10-07','scope':'Three unchanged approved patterns, four new paint-color candidates. Geometry/layout approval retained; color preview pending.',
           'source_approval_registry':'shield_patterns_r15/APPROVED_PATTERNS.json','patterns':inventory['patterns']}
(HERE/'candidate_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
(HERE/'native_checks.json').write_text(json.dumps({'patterns':rows,'scope':'Only selected artwork image node assignment changes. Four reopened native candidates; geometry/UV/weights/face material indices/pose exact. Motion and all equipment remain original.'},indent=2)+'\n')
