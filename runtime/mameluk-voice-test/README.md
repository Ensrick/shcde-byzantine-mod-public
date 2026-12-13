# Mameluk cavalry

Version 0.2.2 has the Mameluk in the Arabian tent's eighth slot and on the editor's
Arabian troop tab, with saber or lance and scale or lamellar armour. See the
[current installation and verification record](TENT_INTEGRATION.md).

## Earlier editor voice prototype

The notes below describe version 0.1.0.1.

This adds **Place Mameluk (voice test)** below the existing developer buttons on
the editor's troop pages. The unit temporarily uses **Horse Archer art and native
stats**. It is not the completed Mameluk gameplay unit or a paid recruitment path.
Select this explicitly placed unit and issue orders to hear the actor's Arabic
recordings. Normal Horse Archers and Border Riders keep their existing speech.

The 19 closed native Horse Archer dialogue slots route only for live, local,
singleplayer, exact saved Mameluk global identities. The 20th recruitment line is
included in the bank for later paid recruitment; editor placement does not play it.
Saving/loading preserves identities with a separate versioned save key. Map clear,
deletion, carrier mismatch, remote/dead units and slot reuse cannot grant a voice.

ByzantinePreview remains the sole native speech-hook owner. Its guarded named
managed bridge is composed with a Harmony postfix which only fills a null result;
existing Border Rider results win. The clip prefix handles only `Mmlk|` tokens.
No stock WAV, voice table, stats, art, game assembly or existing plugin is replaced.
There is no impact/armor/weapon SFX producer. Multiplayer is excluded.

Source audio is the author's human VA pack in the private Mameluk design commit
`190f0ce31`, `art/mameluke/audio/received_20261023`. Bank SHA-256 is
`3a592ee2bc66ffe19a6da269ebaa3d2a8ac9aa3a43c5525e717fbc78f08bb286`.
The parser requires all 20 known clips and rejects malformed/trailing data. Native
filenames resolve case-insensitively; own tokens and bank names are exact.

`tests` compiles the actual policy, save codec and bank parser. Runtime binding
guards the actual installed bridge argument/return signatures. Its private named
engine lock and HUD instance have explicit presence/type contracts. The normal
Unity driver retries a missing bridge for at most 45 seconds and logs a failure.
`[MMVOX]` and `BZSTAT` lines identify the bank, composition, placement, routing,
clip readback and bounded counters. Unexpected exceptions disable custom routing.

The diagnostic probe is inert in ordinary play: it requires batch mode, the
maintained selftest runner's exact run token, `-byz-selftest` and scenario S1.
It uses the actual editor click/mapper/create path for a custom and ordinary unit,
tests all 19 routes through the patched installed bridge, selected/clicked
speaker rules, the production save codec, and all 20 Unity AudioClip PCM readbacks.
It does not claim audible playback or native speech-detour execution in batch
mode (that owner intentionally disables its native audio hooks there). G0 separately
verifies the installed candidate's normal managed frontend/render startup.

Build/install from an exact committed export with `release.py`; it pins installed
dependencies, uses child-only .NET settings, runs offline tests/ABI, and stages
the bank from its recorded private commit. Install with the maintained shared
installer, receipt, rollback, and whole-install ABI; never overwrite a running game.
The author's interactive audio acceptance remains pending after silent checks.
