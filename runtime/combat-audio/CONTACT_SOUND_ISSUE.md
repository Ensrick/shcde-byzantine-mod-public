# A-03: varied combat contact sounds and fewer hurt vocals

## Current failure report - 2026-10-08

**OPEN / FAILED live review:** the author reports constant ow noises and lost reduction. Installed config is100%; the captured startup explicitly leaves both hurt filters unhooked. The old active-trial wording below is historical. Dedicated [melee#34](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/34) and [projectile#35](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/35) are OPEN, along with all material-feedback requirements. [Full24-issue audit/evidence](NON_DIALOGUE_AUDIO_AUDIT_2026-10-08.md). No game/config/implementation change in this audit.

Opened 2026-10-01 at the author's request. **Open.** The frequency trial is active;
the broader contact sound design remains open. Tracked in the project's
[issue ledger](../../ISSUES.md), alongside existing audio-family work A-02.

## Requested behavior

Repeated nonfatal "ow/ah/eh" voices overwhelm melee fights. Across the roster,
retain occasional pain vocals and audible contact feedback on each relevant hit.
Use varied sounds matched to attacker weapon and defender equipment: a sword
striking a Pikeman's wooden haft, wooden shield hits, metal armor contacts, and
cloth/leather impacts. The author can create high-quality custom effects with
ElevenLabs and has already supplied custom spear combat effects.

A haft or shield contact sound is cosmetic feedback; it does not create a block,
miss, damage reduction, or other new combat mechanic. Keep kill/death reactions
distinct, preserve speech, and avoid layering a second impact over an existing
spear sound for the same strike. Exact Byzantine equipment variants should select
their actual material when available; other troops need sensible stock fallbacks.

## Trial history

- 2026-10-01: independent 25% playback chance installed for ordinary melee hurt
  vocals across units. The native damage/death route and wood/spear impacts stay
  unchanged. Release build and policy/native fingerprint checks passed.
- Latest game startup log confirms the 25% hook activated. Author reports it
  appeared to work in-game, but hurt vocals remain too frequent.
- Next comparison: 10% chance in `ByzantineCombatAudio.cfg`; configured for the
  next game start. Acceptance and subjective crowd/duel checks remain pending.
- 2026-10-04: 0.1.x per-hit contacts rejected and reset. 0.2.0 replaces them with
  swap-only routing: custom blade-on-shield hits fill 50% of the game's own sword
  impact requests (banks 65/66); nothing is added. Pain vocals default to vanilla
  (100%). See [README.md](README.md) and [CHANGELOG.md](CHANGELOG.md).

## Follow-up work and acceptance

2026-10-04 installed 0.1.2 adds the supplied seven sword/wooden-shield effects:
occasional additional contacts on actual nonfatal sword damage against equipped
shields, alongside native blade cues. Exact loadouts are read from the installed
identity owners. Spear, axe and mace attackers are excluded, so existing spear
audio is not doubled. The same 10% vocal setting is extended to nonfatal native
projectile pain, including sling stones. Release build, actual native projectile
emulation, bank/identity/weapon guards and shuffle checks pass. Installation is
verified, with existing config/bow pack and protected files unchanged; live
activation and listening remain pending. See
[implementation details](SWORD_SHIELD_AUDIO.md). Other material families remain
unimplemented.

- Settle the vocal chance by listening to duels and crowded fights. Consider
  per-victim cooldown and a vocal budget if independent probability still crowds
  the mix; those are proposals, not active behavior.
- Capture attacker/defender context before native audio enters the managed queue.
  Prove contact-to-damage association and event ordering before claiming one
  sound per actual HP-losing hit. Do not filter shared hurt clips globally: fatal
  reactions sometimes use the same banks.
- Create short, isolated custom material strikes with several variants, matched
  loudness, clear onset, short decay and no embedded vocals/music. Avoid immediate
  repeats. Recording family counts and final prompts remain flexible.
- Establish one owner for contact effects so current spear cues are retained or
  replaced deliberately, never doubled. Verify male/female vocal branches and
  siege impacts separately.
- Test death reactions, ordinary stock troops, exact Byzantine identities,
  crowded fights, save/load and interaction with other audio/gameplay plugins.
  Combat stats, attack timing and gameplay RNG must remain unchanged.

Evidence: [research JSON](../../art/sfx/melee_audio_research.json),
[read-only research script](../../art/sfx/research_melee_audio.py),
[trial implementation and controls](README.md), and [installation receipt](installed.json).

Primary API references: [Script Extender sound API](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/sound-api.html),
[melee damage event](https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/lua-reference.html#onunittakemeleedamage),
[ElevenLabs sound effects](https://elevenlabs.io/docs/overview/capabilities/sound-effects).
