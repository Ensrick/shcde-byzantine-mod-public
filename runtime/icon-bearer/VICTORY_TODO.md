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

## Victory review, 2026-10-07

The author requested two sword raises with a little banner waving. A complete current-outfit native-cloth R5 candidate is PROPOSED for author 3D review: [review](../../art/icon_bearer/review/victory_r1/README.md), [current](../../art/icon_bearer/review/victory_r1/CURRENT.json). Exact palms/fingers/feet/geometry and approved team treatment are preserved; the small sewn shoulder-edge garment contact is disclosed. No sprite bank, developer playback or installation is added in this round. The absence facts above describe the installed baseline. I-11 remains OPEN.

## Vigorous synchronized victory review, 2026-10-07

More vigorous synchronized sword/banner R7 is PROPOSED for 3D review: [review](../../art/icon_bearer/review/victory_r6/README.md), [current](../../art/icon_bearer/review/victory_r6/CURRENT.json). R5/R6 peak timing fails the saved-action regression; R7 passes. No sprite bank, developer playback or installation added. The absence facts above still describe the installed baseline. I-11 remains OPEN.

## Natural banner victory review, 2026-10-08

More effortful synchronous sword/banner R11 is PROPOSED for 3D review: [review](../../art/icon_bearer/review/victory_r8/README.md), [current](../../art/icon_bearer/review/victory_r8/CURRENT.json). R7 hanging geometry passes, but its duplicate print fails display. R8/R9 passed the former zero-goal check but failed native hanging/display checks; R11 preserves original stable native material/constraints/forces and hides the obsolete duplicate print. Both arms remain synchronous. No sprite bank, developer playback or installation added. The absence facts above still describe the installed baseline. I-11 remains OPEN.

## Approved cheer delivery, 2026-10-08

Author approved exact R11 on2026-10-08: "Fine good enough, get it installed". INSTALLED 0.1.5: 136 phases at30fps x eight facings, source team masks R96 .374/full strength and native cloth throughf220. Private companion playback reads the existing developer Cheer clock and exact living Icon Bearer identity; no Healer state7 or new native hook. Actual0.1.4 Paint RED/candidate GREEN,2190 production managed loader/paint checks in desktop and installed game Mono, protected compiled native/combat/pace/size38 methods unchanged; complete atlas and dependency gates. Native-menu BroadCheer enabled at installation. Existing attacks, movement, deaths, aura, voices and other units preserved. Author in-game verdict remains pending. See runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md and art/icon_bearer/review/victory_r8/CURRENT.json. Whole-install ABI BLOCKED by ByzantineUnits 0.1.56.0; cheer controller itself passes. Shared owner migration belongs to Sentinel chat; no parallel owner install. See CHEER_INSTALL_VERIFICATION_2026-10-08.json.
