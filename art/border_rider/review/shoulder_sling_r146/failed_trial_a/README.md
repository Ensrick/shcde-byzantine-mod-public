# Local fitting trial A — rejected by the offline gate

Not exported or installed. The original R136 sources and previously approved
shooting poses were not changed. Four separate scenes are retained under the
parent case's ignored `_work` directory; their exact hashes are in this frozen
manifest. The scripts, saved audit and sanitized Blender failure logs are retained
here. Raw logs remain in the local Blender scratch log directory.

Observed: all four equipped actions cleared matched rider/horse timing, but
the moving rear shot intersected independently timed horse geometry at frames
755–761. The saved-scene audit recorded 67 surface-overlap records. The coarse
initial search checked only matching phases, missing this rendering requirement.
The upper/lower sprite compositor can time those layers independently; matched
clearance alone is insufficient. No live-game claim follows from either check.

The initial revision probe preserved the actual saved lance's angular motion,
reproduced the problem (66 overlap records; its fitted PCA axis differs slightly
from the mesh's exact axis), and found no passing correction in its six small
translation options. It stopped rather than changing an accepted body pose or
weakening the collision gate. A second bounded probe extends only the outward
clearance. Any selected option must be rebuilt and checked on the actual saved
mesh again; the probe is not promotion evidence.

Review contract: a shoulder-supported lance that moves during shooting, does not
intersect the horse, retains the full original lance and the approved shooting
anatomy/fists/cape/materials, and has complete front/side/rear previews. Precise
sling hardware and damped motion are a reconstruction, not verified historical
mechanics or Blender physics. Cloth/root attachment and appearance need visual
review. Source preview approval, full bank/compositor verification and game
acceptance remain separate stages.
