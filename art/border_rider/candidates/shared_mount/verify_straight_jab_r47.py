"""Fresh reopen: actual native R47 contact, anatomy and thrust direction."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_straight_jab_r47 as recipe
r=recipe.r;base=r.base;OUT=r.OUT

def main():
    receipt=json.loads((OUT/'build_receipt.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert base.sha(Path(receipt['source_scene']))==receipt['source_sha256']
    assert base.sha(Path(receipt['reference']['file']))==receipt['reference']['sha256']
    for rel,h in receipt['recipe_sha256'].items():assert base.sha(base.REPO/rel)==h,rel
    source=json.loads((r.build.OUT/'rig_checks.json').read_text(encoding='utf-8'));rig=bpy.data.objects[base.br.RIG]
    assert rig.animation_data.action.name==r.ACTION
    bpy.context.scene.frame_set(1);body=r.r.Body(rig)
    body.right_local=Vector(receipt['body_right_local']);body.forward_local=Vector(receipt['body_forward_local'])
    checks=r.r.previous.check_action(source,rig,Matrix(receipt['socket_hand_local']),Matrix(receipt['shield_forearm_local']),Matrix(receipt['spear_hand_local']))
    extra=recipe.actual_checks(receipt,source,rig,body,receipt['baseline_samples'])
    (OUT/'saved_checks.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],
        'verifier_sha256':base.sha(Path(__file__)),'checks':checks,'direction_checks':extra,
        'author_review':'pending','installed':False},indent=2),encoding='utf-8')
    print('## R47 fresh-open checks',len(checks['samples']),'+',len(extra['samples']),flush=True)
    if '--checks-only' not in sys.argv:recipe.render_review()

if __name__=='__main__':main()
