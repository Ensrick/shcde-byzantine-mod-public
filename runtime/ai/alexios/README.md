# Alexios I Komnenos — first Byzantine AI lord

Status: **authored design and dialogue, not a playable custom lord**. This is
the very-hard lord the author asked to build first. The four silent 348×348 VP8
reaction videos already exist in `../media/alexios/`; no speech recordings,
native `.lordjson`, native `.aivjson`, `lordmeta.json`, or installed AI controller
are claimed by this folder. [`assets/avatar_candidate.png`](assets/avatar_candidate.png)
is a 144×144, 46,617-byte still extracted from the author's neutral video for
the native lobby; it is a candidate, not an approved portrait.

## Character and play style

Alexios is a patient, forceful ruler who treats war as a campaign of supply,
fortification, feints and timed combined-arms attacks. He speaks directly,
without a herald, and calls his polity the Romans or the Empire rather than
using the later label “Byzantine.” He should sound composed even when losing;
anger is controlled, not comic. He is **very hard** because his economy supports
repeated mixed armies and his castle is difficult to rush, not because he gets
free resources, impossible construction, or hidden stat bonuses.

His exact local registration name remains
`Byzantine_Alexios_I_Komnenos`, with the `Alexios` Byzantine Lord appearance.
He must actually recruit **all eight** distinct Byzantine troop types in a
normal funded match. The existing provisional target counts live in
[`../profiles/alexios.json`](../profiles/alexios.json); the [pure planner](../README.md)
is not connected to the game.

## Reviewable parts

- [`CASTLE.md`](CASTLE.md): one distinct layered fortress, ordered construction,
  Garrison/Depot anchors and troop posts. This is the source for an eventual
  native castle export, not a fake `.aivjson`.
- [`CASTLE_CAPTURE_AND_PREVIEW.md`](CASTLE_CAPTURE_AND_PREVIEW.md): how to use an
  author-built Free Build save as a castle reference or author directly in the
  official editor, then preview the real AIV before any AI integration.
- [`ECONOMY.md`](ECONOMY.md): native food/weapon/horse production and purchase
  policy, exact-unit recruitment priorities, attack/defense behavior and
  failure behavior.
- [`dialogue.json`](dialogue.json): an English recording draft for every known
  `AILordMessageType` slot, with delivery and reaction-video choices.
  `Unk21` and `Unk22` are explicitly unwired; the eight `Nickname` slots are
  draft short forms pending trigger validation.
- [`DIALOGUE_FOR_RECORDING.md`](DIALOGUE_FOR_RECORDING.md): copy-friendly
  reading script generated from the JSON. Speech files are not present.

The first native milestone is one actual Alexios castle, authored in Firefly's
Castle & CPU Lord Editor or reconstructed there from an author-built Free Build
reference, then decoded and round-tripped with the Script Extender's AIV
decoder. Its exact checksum and orientation must then be bound to the
Garrison, Depot, defenders and cavalry route. A native personality must be
authored from an inspected `.lordjson` base so its worker/economy choices are
real game fields. `lordmeta.json` can be assembled only after recorded audio
exists; it must pair each silent video with a separate speech path.

## Gates before a game test

1. The shared paid AI Garrison placement and exact-unit recruitment services
   acknowledge owner, payment, identity and save/load. Their current source
   plan does not establish that they work in-game.
2. Medium armor and native horses are available to Alexios's owner. Vanguard
   javelin and Fire Siphoner fuel/refill services must be verified before their
   advanced targets activate. Missing services pause those targets; they never
   silently become vanilla troops.
3. Native AIC/AIV/package parse and path-length checks pass on the current
   installed game and Script Extender. The author then reviews ordinary-start,
   constrained-resource, blocked-site, castle-loss and save/load matches.

No file in this folder should be copied into `CustomLords` as-is. Work on
Strategos, Logothete and Isaac follows Alexios's accepted native route, in
that difficulty order.

Primary format references: [Firefly's Castle & CPU Lord Editor announcement](https://fireflyworlds.com/2026/02/03/create-your-own-lord-the-winter-update-now-live/),
the [Script Extender custom-lord guide](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/blob/main/docs/guides/extended-ai-modding.md),
and the local `SHCDESE.AIVDecoder` README. The dialogue slot names are checked
against the local `AILordMessageType.cs` enum by `validate_dialogue.py`.
