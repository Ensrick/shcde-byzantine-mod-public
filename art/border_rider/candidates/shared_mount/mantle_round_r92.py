"""R92: R89 mantle re-run on the round shield through the refactored clean path.

The author rejected the teardrop on 2026-10-05 ("keep him with a round shield.
This one clips too much"); R89's cape was baked with it. This runs Sol's R89
scripts unchanged except for output: every scene, cache, receipt and frame goes
to review/mantle_round_r92 (its _work is a junction to D:), so R89's evidence
and hash-linked receipts are never overwritten. It is also the first run of the
refactored capture -> loader -> loop path (R89 hand-off step 2).

From the repository root, one stage per headless Blender run, in order:
  run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
      -Script art/border_rider/candidates/shared_mount/mantle_round_r92.py -ScriptArgs capture
  run_blender.ps1 -Blend art/border_rider/review/mantle_round_r92/_work/segmented/riding_shot_capture.blend `
      -Script art/border_rider/candidates/shared_mount/mantle_round_r92.py -ScriptArgs refit
  run_blender.ps1 -Blend art/border_rider/review/mantle_round_r92/_work/segmented/riding_full_cycles6.blend `
      -Script art/border_rider/candidates/shared_mount/mantle_round_r92.py -ScriptArgs loop
Then: py -3 art/border_rider/candidates/shared_mount/compose_round_r92.py
"""
import sys,os,importlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
import refit_saved_mantle_r89 as refit
import loop_mantle_r89 as loop
OUT=HERE.parents[1]/'review/mantle_round_r92';WORK=OUT/'_work/segmented'

class Aim:
    def __init__(self,edit,forward):self.edit,self.forward=edit,forward
    def __getattr__(self,name):return getattr(self.edit,name) if hasattr(self.edit,name) else getattr(self.forward,name)

def redirect():
    for module in (recipe,refit,loop):
        module.OUT=OUT;module.WORK=WORK
    assert (OUT/'_work').exists(),'create the _work junction to D: first'

def main():
    args=sys.argv[sys.argv.index('--')+1:];stage=args[0];assert stage in ('capture','refit','loop')
    # Optional: shot and review folder (R94 standing cape: stationary_shot standing_cape_r94).
    global OUT,WORK
    if len(args)>1:recipe.SHOT=args[1]
    if len(args)>2:OUT=HERE.parents[1]/'review'/args[2];WORK=OUT/'_work/segmented'
    if len(args)>3 and args[3]!='-':loop.LOOP_CYCLE=int(args[3])
    # Optional relative aim module (R95+: riding_diagonal_r81 ...): its upper body,
    # everything else from the forward shot it was built on.
    if len(args)>4:
        aim=importlib.import_module(args[4]);recipe.motion=Aim(aim,recipe.motion)
        # Longer cycles (R111 idle: 320 samples) set COUNT on the adapter.
        recipe.COUNT=getattr(aim,'COUNT',recipe.COUNT)
    # run_cape_action.ps1 sets BR_SHIELD_CLEARANCE (R95+): extra room off the round shield.
    # BR_SPEAR_IN_HAND=1 (lance actions): no slung-spear carry allowance.
    if os.environ.get('BR_SPEAR_IN_HAND')=='1':refit.SPEAR_CARRY=False
    if os.environ.get('BR_ONE_SHOT_HOLD'):refit.ONE_SHOT_HOLD=int(os.environ['BR_ONE_SHOT_HOLD'])
    if os.environ.get('BR_FIT_LIMIT'):refit.FIT_LIMIT_M=float(os.environ['BR_FIT_LIMIT'])
    if os.environ.get('BR_SHIELD_CLEARANCE'):refit.COLLISION_THICKNESS={'VikingShiel':float(os.environ['BR_SHIELD_CLEARANCE'])}
    redirect()
    if stage=='capture':
        WORK.mkdir(parents=True,exist_ok=True)
        recipe.prepare_capture(recipe.motion.setup(),recipe.SHOT)
    elif stage=='refit':
        sys.argv[sys.argv.index('--')+1]='round';refit.main()
    else:
        loop.main()
    print('## R92 stage complete',stage,flush=True)

if __name__=='__main__':main()
