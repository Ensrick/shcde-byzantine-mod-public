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

Current state: **RENDERED / OFFLINE-STAGED, not installed**. The final atlas
contains 2,048 new renders, 1,024 private idle keys and 4,920 total rows. Exact
crop/mask round trips pass; R122 melee/Cheer and blocked digging are preserved.
All 407 assembled-art production checks pass, as do 135,122 selector cases and
the candidate's 23-assembly compatibility check with five existing warnings.
See `STAGED_REVIEW.json` and `FAILURE_REVIEW.md` for evidence and limits.

The shared dependency owner must complete the approved SE2.14.1 update first.
Then re-audit the actual installed unit source, rebase if another release has
advanced it, commit, build with the fresh complete dependency gate and run the
locked installer. The offline 0.1.58 number is provisional and reserves no
deployment version. This candidate is not permission to bypass the currency
gate or overwrite Sentinel/Fire changes. The author must close the game before
deployment; the agent does not launch it.

`test_fixtures.json` preserves original installed-snapshot editor images,
retired guard evidence and unchanged Cataphract recipe files required by the
production check runner. Build materializes and hash-checks them; gameplay
sources are still taken from the separate frozen baseline inventory.
