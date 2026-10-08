# I-11: Icon Bearer victory / developer Cheer

**OPEN**, author report 2026-10-07: "Is there no victory animation for icon
bearer? Cheer test button does nothing for him". No correction or installation
is claimed by this record.

Confirmed absence, rather than an existing clip failing to play:

- `art/icon_bearer/ANIMATION_CHECKLIST.json` lists approved idle, walk, run,
  thrust, cut and deaths; it has no authored/approved victory row.
- `art/hoplite/CARRIER_BEDOUIN_HEALER.md` documents that native Healer 79 never
  celebrates. State 7 is healing, so it must not be reused as a cheer.
- Installed Units source `2e5aa0ee0f` has `EditorCheerSequence.HasVictoryArt`
  restricted to GM 18/39/42/43/44; Icon Bearer is GM 209. The shared developer
  audition consequently has no Icon Bearer slot/bank to select.
- The legacy developer Cheer button calls the broad audition. The separate
  native-menu auxiliary callback depends on Preview's `BroadCheer` setting;
  currently false means that callback auditions only Hoplite/Pikeman. Enabling
  it alone would still not supply missing Icon Bearer art.

Required delivery: author/review a complete victory motion on the current
approved outfit, grips, sword, standard and simulated cloth; export every
facing/team mask; add an exact-identity private cheer route shared by the
developer audition. Preserve native Healers, attacks, pace, aura and saves.
The audition must end by recovering to the previous presentation without
writing healer/combat AI state, manufacturing a healing animation, or freezing
the cape/standard. Review pictures/GIFs before game export, then require the
author's actual in-game verdict. No victory voice line was requested.

Tracked as I-11 and U-ICO-11. Current complete-unit acceptance must include
this explicitly missing required action; approval of attacks is preserved.
