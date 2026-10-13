# Fold002 full walk: contact evidence

The exact candidate remains `pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend`
under `C:/CodexArtBackups/lord-varangian/cape_arms_r38/`, SHA256
`e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53`.

The completed observer is `single_pass_v3/audit.py`, frozen SHA256
`08dccd27d6446c638446893fa0b734f802c684d5e9d3eedc87a9a9b098257e40`.
It exited 0 after 193.156 seconds of work. At every scene integer frame
240–360, it measured the actual complete 2 mm shell (both sheets and rim:
2,826 vertices, 5,648 triangles) against 39 nonempty physical surfaces. Those
are all 34 native colliders plus the five visible extras. There were zero
measured body crossing pairs across 4,719 surface/phase observations.

Both intentionally empty original donor IDs, `Male_Peasant_Feet` and
`Varangian_Armour_Torso`, were explicitly **NOT CHECKED** at all 121 frames,
not counted as physical clearance passes. All 41 actor mesh IDs and the
four original rigs stayed in the original source-phase hash at every frame.
The same cached world meshes used for that comparison were used for each
frame's contact measurements.

Fixed native topology, saved UVs/raw keys and eight original binding
authorities passed preflight. Every integer phase also matched the actual
raw replay, original spine target transform and pin position. Maximum
integer replay error was 3.7253e-9 m; maximum target/pin error was
6.6407e-8 m. The raw archive contains 481 actual native samples, with samples
360–480 selected. No synthetic closure or motion filtering was added.

Self contacts were checked only at frames 240, 270, 300, 330 and 360: zero
measured pairs. All other frames explicitly say self was not checked.
Pairs sharing actual original fabric vertex IDs were excluded as adjacency;
the predicate also does not certify coplanar or inside-volume contacts.

Full 121-phase shell bounds, in metres:

| Bound | X | Y | Z |
| --- | ---: | ---: | ---: |
| Minimum | -0.379726052 | -0.211816639 | 0.191193357 |
| Maximum | 0.404900402 | 0.523122787 | 1.468244195 |

The loop remains a review item: endpoint maximum gap 11.140 mm, RMS gap
1.706 mm; maximum endpoint velocity disagreement 16.304 mm per frame.
Saved gravity is true and render frame mapping is 100/100. These describe
the reopened saved scene, not an independent certificate of temporary solve
settings or natural drape.

The completed exact result is
`D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_audit/full121/single_pass_v3/saved_v1/RESULTS.json`,
SHA256 `6021f254681117250626f48e8dc0edbc90d237db77d83643ff113cc1feef849b`.
`single_pass_v3/RESULTS.json` is an exact copy. Its manifest hashes all 121
external per-frame receipts. `single_pass_v3/FINAL_RECEIPT.json` verifies
each receipt and frozen file again and tabulates actual per-object coverage.
No source recapture, file save or Cloth solve was performed by this observer.

## Preserved incomplete observers and reuse

The original `full121/audit.py` job suffered high latency under memory
pressure. Root directed stopping only its verified owned PID 17808.
`STOP_LATENCY_V1.json` preserves the stop-time record and exact command;
the old code, freeze, logs and partial outputs remain untouched. At stop it
had genuinely finished all 121 actor/rig phases and all 241 integer/half
raw/fixed replay phases, including integer binding targets. Its contact scan
had completed 27 frames through frame 266, so it has no complete contact
verdict. The complete actor and replay stage receipts are retained here:

- `V1_ACTOR_ACTUAL121.json`, SHA256
  `80398a0cd29186d8d2fa14756bbd554dc3a0bd690197f9a91db0f96b691dbd0d`.
- `V1_REPLAY_ACTUAL241.json`, SHA256
  `408cd9067d496e6905296dd7ef5d5f70eded9d2746cc6068d62cb740409ab30d`.

V3 freezes their hashes and validates their phases, original actor hashes,
fixed triangle signatures and replay/pin tolerances against the same e19
candidate and raw authority. Half replay is this separate completed proof;
it is not a half-phase body-contact observation.

`single_pass_v2` was frozen but never launched. Final review caught its
binding rig reference being reused as a loop variable. V3 preserves that
attempt and uses a distinct `binding_rig`, with a preparation guard that it
is not a loop target. This avoids depending on incidental rig sorting. V3
also combines actor hashing, integer raw/pin checks and contacts into one
physical traversal, reusing actual world meshes. Its dispatch waited for at
least 5 GiB free RAM and a 2 GiB reserve after the known 2.1 GiB peak. The
external driver enforced a 1,500-second total cap; its 1,200-second internal
work guard is cooperative at phase boundaries.

The original ArmV2 typed preservation proof is separate. These observations
do not certify full typed preservation of every newly clothed Blender field,
continuous or half-phase body contacts, all-frame self contacts, hidden
surfaces, other actions, coplanar/containment contacts, natural drape or
author acceptance. Root owns the separate candidate static proof and the
full rendered walk review.
