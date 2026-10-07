# Border Rider equipment state rule (R122)

Current user direction, 2026-10-07: every spear-out action has its bow inside
the Mameluke curved case, mounted on the horse; never carried by rider bones.
Current corrected source inputs and outputs are in review/bow_case_r122/.
This rule is art-side, PROPOSED; it does not change game combat logic.

- Bow drawn: retain the current approved left-palm bow, flex and braced-string
  action. Do not apply the cased-bow display or hide the shooting bow.
- Spear drawn / spear salute: hide the old rider bow and its captured display
  copies, including animated visibility. Use the saddle case, native cavalry
  bow and string as one rigid assembly following AnimalArmature/Torso2.
- Falling: keep the bow cased. R122 releases that assembly during collapse
  and settles it on the ground using native Bullet; no rider attachment.

The native capture clock and the original action clock differ. Resolve the
phase from baked_source, frame_start, fps and duration in the action receipt;
compare the entire captured horse surface to the evaluated original. Do not
sample the retained hidden horse rig at the cloth warmup frame. That is a
common source of equipment drift. Do not infer a rigid horse anchor from skin
weights: this horse has no fully Torso2-weighted patch. R122 uses the actual
bone matrix and validates the source/capture correspondence instead.

Keep mount, hand socket and rig names explicit. Native horse-local assembly
invariance and preserved original action geometry are separate checks. A
correct mount cannot prove prop/body clearance: the source Mameluke fitting
was static, and the Border Rider's moving shield needed a measured 125-mm aft
adaptation. Inspect complete actions, including recovery and final corpses.
R122 leaves the existing cape caches unchanged; a future change near the cape
must separately check or resimulate its collision, never silently alter it.

Final exporter must resolve equipment states from the selected actions, not
from legacy object names alone. The code-built R40 and any future retained
spear action must obey this rule. Current shooting/idle/gallop source banks
are preserved; empty-case consistency across those banks belongs in the
final full-unit assembly pass. No historical candidate or approved source
file is rewritten to hide its old equipment.
