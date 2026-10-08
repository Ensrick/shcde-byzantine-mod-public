# Vanguard current-model visibility correction R123

Author live result: "Ok, well last test I didn't see your model in-game. It was the old one."
Follow-up: "I want to see the Vanguard in the game".

R122 installed the approved melee and celebration only. Its explicit preservation
of old idle/movement pixels meant normal play still showed the old appearance.
This is a packaging/coverage defect in the delivered visible result, separate
from the repaired Script Extender ABI incident. Latest available session loaded
R122 successfully but drew native idle slots from the preserved older banks.

R123 exports previously approved R37/R121 sword rest/alert, R105/R108 equipped
rest/alert, R90/R92 sword walk/sprint and corrected-grip R106 equipped walk/sprint.
All eight directions, model-derived team masks, geometric shadows, and actual
half-phase movement alternates are included. Idles use a separate visual clock
to retain the approved 6.5-second loop rather than compressing it into the native
two-second idle. Old optional fidget banks are bypassed when the new idle banks
are available; they remain a separate export task. No weapon/armor/pose edits.
Dormant javelin objects in the earlier sword source scenes are explicitly hidden
in memory for the no-javelin kit; original scenes and meshes remain unchanged.

R122 melee/Cheer stay intact. Digging remains blocked. Climb, throw and deaths
are still separately approved sources awaiting current-model export; this does
not claim full-unit completion. No damage, speed, native hooks or other-unit
graphics changes are intended. Native carrier units must remain unchanged.

Run `prepare.py --out OUTPUT` once to preserve the actual failed installed
baseline, source snapshot and latest log and resolve the frozen scene manifests.
Run headless Blender with `render.py -- --plan OUTPUT/plan.json --group NAME`,
then the existing Hoplite sprite finishing script for each named group. Heavy
outputs stay outside the checkout. Inspect the exact finished frames before
packing/building. Build from committed inputs over the preserved actual installed
sources; verify unrelated compiled bodies and assembled-stack compatibility.
Install under the shared lock, only with the game closed, with rollback and
before/after whole-install checks. Author in-game acceptance remains open.

Self-review only; no independent review is implied.
