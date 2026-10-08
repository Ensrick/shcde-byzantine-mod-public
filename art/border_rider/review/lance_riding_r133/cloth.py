"""Scoped reuse of current approved cloth pipeline, with fresh native simulation."""
import sys,os
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];H=R/'art/border_rider/candidates/shared_mount'
sys.path[:0]=[str(O),str(H)]
import capture_baked_r112 as capture
import mantle_motion_r89 as recipe
import refit_r133 as refit
import loop_mantle_r89 as loop
import probe_loop_cycle_r94 as probe
stage=sys.argv[sys.argv.index('--')+1]
recipe.OUT=refit.OUT=loop.OUT=O;recipe.WORK=refit.WORK=loop.WORK=O/'_work/segmented'
recipe.SHOT='riding_shot';recipe.COUNT=24
refit.SPEAR_CARRY=False;refit.COLLISION_THICKNESS={'VikingShiel':.02}
refit.FIT_LIMIT_M=.09
if stage=='capture':
 sys.argv=sys.argv[:sys.argv.index('--')+1]+['riding_shot',O.name,'1'];capture.main()
elif stage=='refit':
 # Rendering is done separately with cameras that include the entire horse.
 recipe.render=lambda *a,**k:None
 sys.argv=sys.argv[:sys.argv.index('--')+1]+['round'];refit.main()
elif stage=='loop':
 loop.LOOP_CYCLE=int(sys.argv[sys.argv.index('--')+2]);recipe.render=lambda *a,**k:None;loop.main()
else:raise ValueError(stage)
