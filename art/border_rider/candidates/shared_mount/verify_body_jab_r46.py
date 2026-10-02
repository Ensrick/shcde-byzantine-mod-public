"""Fresh-open R46 native animation, joint/contact checks and Cycles review."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_body_jab_r46 as recipe
r=recipe.r;base=r.base;OUT=r.OUT

def main():
    receipt=json.loads((OUT/'build_receipt.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert base.sha(Path(receipt['source_scene']))==receipt['source_sha256']
    assert base.sha(Path(receipt['reference']['file']))==receipt['reference']['sha256']
    for rel,h in receipt['recipe_sha256'].items():assert base.sha(base.REPO/rel)==h,rel
    source=json.loads((r.build.OUT/'rig_checks.json').read_text(encoding='utf-8'))
    rig=bpy.data.objects[base.br.RIG];assert rig.animation_data.action.name==r.ACTION
    bpy.context.scene.frame_set(1);body=r.Body(rig)
    body.right_local=Vector(receipt['body_right_local']);body.forward_local=Vector(receipt['body_forward_local'])
    checks=r.previous.check_action(source,rig,Matrix(receipt['socket_hand_local']),
            Matrix(receipt['shield_forearm_local']),Matrix(receipt['spear_hand_local']))
    extra=recipe.complaint_checks(source,rig,body,receipt['spine_source_basis'])
    result={'candidate_sha256':receipt['candidate_sha256'],'verifier_sha256':base.sha(Path(__file__)),
            'checks':checks,'complaint_checks':extra,'author_review':'pending','installed':False}
    (OUT/'saved_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R46 fresh-open checks',len(checks['samples']),'+',len(extra['samples']),'samples',flush=True)
    if '--checks-only' not in sys.argv:recipe.render_review()

if __name__=='__main__':main()
