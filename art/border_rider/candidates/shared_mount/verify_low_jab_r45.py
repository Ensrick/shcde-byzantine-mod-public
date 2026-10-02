"""Fresh-open verification and actual Cycles review, with no pose callbacks."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_low_jab_r45 as recipe
base=recipe.base;OUT=recipe.OUT;build=recipe.build

def main():
    receipt=json.loads((OUT/'build_receipt.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert base.sha(Path(receipt['source_scene']))==receipt['source_sha256']
    assert base.sha(Path(receipt['reference']['file']))==receipt['reference']['sha256']
    for rel,h in receipt['recipe_sha256'].items():assert base.sha(base.REPO/rel)==h,rel
    source=json.loads((build.OUT/'rig_checks.json').read_text(encoding='utf-8'))
    rig=bpy.data.objects[base.br.RIG]
    assert rig.animation_data.action.name==receipt['action']
    checked=recipe.check_action(source,rig,Matrix(receipt['socket_hand_local']),
                                Matrix(receipt['shield_forearm_local']),Matrix(receipt['spear_hand_local']))
    rejected=json.loads((build.OUT/'rejected_audit.json').read_text(encoding='utf-8'))['rejected_R43']
    assert all(x['hinge_plane_error_deg']>1 or abs(x['wrist_local_axial_roll_deg'])>1 for x in rejected)
    checked.update({'candidate_sha256':receipt['candidate_sha256'],'verifier_sha256':base.sha(Path(__file__)),
                    'rejected_R43_samples_still_fail':len(rejected),'author_review':'pending','installed':False})
    (OUT/'saved_checks.json').write_text(json.dumps(checked,indent=2),encoding='utf-8')
    print('## R45 fresh-open checks',len(checked['samples']),'samples',flush=True)
    if '--checks-only' not in sys.argv:recipe.render_review()

if __name__=='__main__':main()
