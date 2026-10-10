"""Isolated cloth collision trial: add the actual keyed armor, retain all old files."""
import sys,json,hashlib,shutil
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work'
sys.path[:0]=[str(R/'art/border_rider/candidates/shared_mount'),str(R/'art/border_rider/review/lance_riding_r133')]
import refit_r133 as refit
recipe=refit.recipe
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    kind=sys.argv[sys.argv.index('--')+1];assert kind in ('entry_gallop_stop','attentive')
    oldshot='movement_shot' if kind=='entry_gallop_stop' else 'attentive_shot'
    shot='movement2_shot' if kind=='entry_gallop_stop' else 'attentive2_shot'
    old=json.loads((O/(oldshot+'_capture_receipt.json')).read_text(encoding='utf-8'))
    candidate=Path(old['candidate']);assert sha(candidate)==old['candidate_sha256']
    assert not (O/(shot+'_receipt.json')).exists()
    (O/(shot+'_capture_receipt.json')).write_text(json.dumps({**old,'mode':shot,'trial':'same captured actors; actual armor collision added'},indent=2)+'\n',encoding='utf-8')
    seed=W/(kind+'_cape_seed.npz');shutil.copyfile(seed,W/'cape_input_r133.npz')
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    recipe.OUT=O;recipe.WORK=W/'segmented';recipe.SHOT=shot;recipe.CYCLES=1
    refit.OUT=O;refit.WORK=recipe.WORK;refit.SPEAR_CARRY=False;refit.ONE_SHOT_HOLD=30
    refit.COLLISION_THICKNESS={'VikingShiel':.02}
    def extra(enable,armor,armstates,clock):
        enable(armor,'exact original keyed armor surface')
        enable(bpy.data.objects['BR_R89_Display_R136_Case'],'exact saddle-fixed case')
    refit.EXTRA_COLLIDERS=extra;recipe.render=lambda *args:None
    sys.argv=['blender','--','round'];refit.main()
    result=json.loads((O/(shot+'_receipt.json')).read_text(encoding='utf-8'))
    result['trial_scope']='Exact keyed armor additionally collides with cloth; original native rigs/model/action and first bake retained. No projection, inflated envelope or sprite masking.'
    result['accepted']=False
    (O/(shot+'_receipt.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    assert sha(candidate)==old['candidate_sha256']
    print('## R142 ACTUAL ARMOR TRIAL COMPLETE',kind,result['max_contacts'],flush=True)
if __name__=='__main__':main()
