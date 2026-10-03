# Overhead recovery correction R6

Author: "Too fast still, it's the recovery on it that's too fast". R5's
recovery is rejected; its strike speed was not the complaint. Keep the entire
R5 spatial path, preparation and strike timing, and double only the recovery
from 8 to 16 updates (200 to 400 ms). No hold at guard or contact is added.

The exact R5 scene/hash is recorded in `edit_contract.json` before editing.
R5 source checkpoint: `ab9b69f`; low/high R3 checkpoint: `9c51df6`.
Existing AI scenes are preservation/known-failure checkpoints, not human
motion references or proof of quality. This is bounded phase retiming only.
All 33 existing actions, fingers, rest bones, scales, geometry, materials and
equipment mounts remain unchanged; three R6 aimed actions are added.

| Phase | Updates at 40 Hz | Duration |
|---|---:|---:|
| Preparation | 5 | 125 ms |
| Strike | 8 | 200 ms |
| Recovery | 16 | 400 ms |
| Complete overhead | 29 | 725 ms |

The full low-double / overhead / high-double / overhead review is now
45 + 29 + 45 + 29 = 148 updates / 3.7 seconds. It deliberately does not squeeze
recovery to preserve the old 132-update preview. This longer choreography no
longer fits the proposed R3 native route unchanged. Native cadence/contact
integration remains unresolved and must be addressed before export/install;
do not silently compress the reviewed recovery or change native damage logic.
No runtime, audio, sprite atlas or installed files are changed here.

Run Blender 4.4 headlessly for `build.py`, then `audit.py`. The fresh-file audit
checks 177 half-tick poses and 90 integer-tick triangle/contact samples, with
nonempty actual arm selections. It verifies each saved pose against R6 JSON
and the corresponding R5 source pose, including unchanged preparation/strike
and recovery at exactly half speed. Preservation, whole-arm continuity,
wrists, ground and sampled spear/body/shield and selected forearm/cuirass checks
pass. These samples do not prove continuous collision freedom or natural acting.

Render the complaint proof with `render.py -- --recovery-proof-only --pitch
level --variant overhand`, then run `proof.py`. Inspect its matched cameras and
elapsed time before full clips. Render each pitch with `render.py -- --pitch
level --variant overhand` (also up/down). `compose.py` uses R3's unchanged double
poke renders, encodes the actual longer overhead motion, decodes all GIFs and
checks 3.7-second playback. Review includes game and true-side views, sequence
sheets and a matched R5/R6 recovery proof.

Author verdict, 2026-10-03: "Great, this works". The displayed level-aim cycle
and overhead recovery at source `5107489` are approved; preserve this timing.
Up/down share the retiming and passed sampled checks but were not separately
displayed in this verdict. `approval.json` records exact source/review hashes.
Native cadence/contact integration, export, installation and live QA remain pending.
