# R82 process review

Implemented and actually exercised in this round:

- Freeze a walking source separately from its idle outfit. The raw idle armor
  had leg weights that moved it through the legs during the walk; rider pose
  approval did not approve those contacts.
- Read the actual contact receipt. R81's narrative said front contact passed,
  but its JSON already contained front failures. R82 reproduces the exact
  front counts before correcting them. Do not repeat the incorrect narrative.
- Diagnose source incompatibility before reusing cloth. The whole horse
  equality gate stays failed. The independent candidate requires exact trunk
  carrier matrices and unchanged target horse/rider poses, then checks its
  native cloth against the target's different leg gait. This is a measured
  local transfer, not a universal garment-retarget tool or new physics bake.
- Treat dependent sewn hems as part of the garment. After replacing front
  cloth, the surviving raw R15 hem independently failed actual leg contacts.
  The checker includes visible legacy hems; final display uses the native sewn
  trim, with original parts retained hidden for rollback.
- Resolve the CURRENT VISIBLE trim's material slot, including OBJECT versus
  DATA overrides. Hidden legacy R10 front leather was the wrong appearance
  donor; preserving every original shader network did not catch this new
  assignment error. Multi-angle before/after pixels caught it. The final
  derived front edge references the visible R15 gold material unchanged.
- For that single material correction, explicitly compare all4 evaluated
  garment surfaces at65 poses before/after/save-reopen. They are identical;
  disclose reuse of the existing geometric contact proof rather than claim
  the intersections were independently rerun. Protected actions and the gold
  shader were additionally checked after reopening.
- Copy `dst.objects=source_names[:]` when appending Blender library objects.
  Blender mutates the destination list into RNA objects. The initial alias
  error, exact recipe and log are retained; corrected actual append succeeds.

Unproven: continuous collision freedom, general inside-volume clearance,
all appearances/team colors, every facing, sprite layer ownership, runtime and
game behavior. The candidate is an author-review artifact, not game-ready.
This is Sol's self-review; no independent reviewer or interactive playback
is claimed. Native frame sequences and decoded GIF frames are inspected.
