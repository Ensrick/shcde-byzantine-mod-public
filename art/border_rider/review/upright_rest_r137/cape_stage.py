"""Existing native cloth recipe, fresh idle bake. Review rendering is separate."""
import sys,json,hashlib
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/candidates/shared_mount'))
stage,kind=sys.argv[sys.argv.index('--')+1:][:2]
if kind=='lift':
 import os
 os.environ['BR_ONE_SHOT_HOLD']='30'
folder='upright_'+kind+'_cape_r137';out=R/'art/border_rider/review'/folder
import mantle_motion_r89 as recipe
recipe.OUT=out;recipe.WORK=out/'_work/segmented';recipe.SHOT='idle_shot'
recipe.render=lambda *args:print('## Render deferred to R136 native preview renderer',flush=True)
if stage=='capture':
 import capture_baked_r112 as cap
 sys.argv=['blender','--','idle_shot',folder,'1'];cap.main()
elif stage in ('refit','refit_seed'):
 if stage=='refit_seed':
  import numpy as np
  from mathutils import Vector
  path=Path(bpy.data.filepath);source_hash=recipe.sha(path)
  seed_rec=json.loads((R/'art/border_rider/review/lance_riding_r133/cape_input_receipt.json').read_text())
  seed_path=R/seed_rec['pattern'];assert recipe.sha(seed_path)==seed_rec['pattern_sha256']
  points=np.load(seed_path)['pattern'].copy()
  donor_rec=json.loads((R/'art/border_rider/review/equipment_idle_r136/riding_native_receipt.json').read_text());donor=R/donor_rec['candidate'];assert recipe.sha(donor)==donor_rec['candidate_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(donor));bpy.context.scene.frame_set(1)
  rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];anchor=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy()
  native=json.loads((O/(kind+'_native_receipt.json')).read_text());bpy.ops.wm.open_mainfile(filepath=str(R/native['candidate']));bpy.context.scene.frame_set(1)
  rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];transform=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@anchor.inverted()
  pattern=np.array([tuple(transform@Vector(p)) for p in points],dtype=np.float32)
  if kind=='relaxed':
   lift=json.loads((R/'art/border_rider/review/upright_lift_cape_r137/idle_shot_receipt.json').read_text())
   samples=Path(lift['native_samples']);assert recipe.sha(samples)==lift['native_samples_sha256']
   pattern=np.load(samples)['world'][-1].astype(np.float32)
   assert pattern.shape==(735,3)
   # Lift final body pose is exactly this idle's first body pose; the cape is
   # the actual freshly simulated ending, no oversized radial refit needed.
  np.savez_compressed(out/'_work/cape_input_r133.npz',pattern=pattern)
  (O/(kind+'_cape_seed.json')).write_text(json.dumps(dict(donor_pattern=seed_rec['pattern'],donor_pattern_sha256=seed_rec['pattern_sha256'],native_source=native['candidate'],pattern=(out/'_work/cape_input_r133.npz').relative_to(R).as_posix(),pattern_sha256=recipe.sha(out/'_work/cape_input_r133.npz'),method='Rigid chest transport of existing settled R130/R133 lance cape; no fit-limit change'),indent=2)+'\n')
  bpy.ops.wm.open_mainfile(filepath=str(path));assert recipe.sha(path)==source_hash
  sys.path.insert(0,str(R/'art/border_rider/review/lance_riding_r133'))
  import refit_r133 as refit
 else:import refit_saved_mantle_r89 as refit
 refit.OUT=out;refit.WORK=recipe.WORK;refit.SPEAR_CARRY=False
 if kind=='lift':refit.ONE_SHOT_HOLD=30
 refit.COLLISION_THICKNESS={'VikingShiel':.02}
 def case_colliders(enable,*unused):
  case=bpy.data.objects['BR_R89_Display_R136_Case']
  enable(case,'actual saddle-fitted case surface')
 refit.EXTRA_COLLIDERS=case_colliders
 sys.argv=['blender','--','round'];refit.main()
elif stage=='probe':
 sys.argv=['blender','--','idle_shot',folder]
 import probe_loop_cycle_r94 as probe
 probe.main()
elif stage in ('loop','loop_last'):
 import loop_mantle_r89 as loop
 loop.OUT=out;loop.WORK=recipe.WORK
 if stage=='loop_last':loop.LOOP_CYCLE=5
 else:
  probe=json.loads((out/'loop_cycle_probe.json').read_text());clean=[x for x in probe['cycles'] if x['clean']]
  assert clean,'No clean native cloth loop; preserve failed evidence'
  loop.LOOP_CYCLE=min(clean,key=lambda x:x['maximum']['armor'])['cycle']
 loop.main()
else:raise AssertionError(stage)
