# R95 review observations and diagnostic launch errors

The upright silver detail above the saddle in the fallen side view prompted an
arrow-visibility check. The ordinary scene keeps the named R70 arrow hidden at
the inspected phases and has no visibility animation channels; the ranged scene
shows the actual separate, angled arrow on the horse's front flank. A complete
integer-phase audit is recorded in `arrow_visibility_receipt.json`. No model or
motion correction was justified by this observation.

The first diagnostic invocation passed a slash-containing stage to `run.ps1`.
Its log path did not exist, so Blender was not launched. The second invocation
copied the script to the review root without adapting its directory resolution;
it exited before loading a scene. Failed script and logs remain under `_work`.
The engineering/failure guides were reread, then the path was corrected and the
read-only diagnostic passed. These launch errors changed no scene or game bytes.
Use a single basename as the runner stage and resolve the script's actual parent.
