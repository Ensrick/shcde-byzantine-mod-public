# Garrison paid-path pieces (versioned, default off, not on main)

This branch versions Codex's paid-recruitment and protected-identity Garrison work so it is no longer
only in untracked folders. Nothing here is on main, built into a release or installable.

| Piece | Commit on this branch | State |
|---|---|---|
| Queued paid-command pair affinity (`pair-affinity/`) | first | Codex managed run: baseline 44 pass / 2 expected failures, candidate 46/46 (CLOSED_QUALIFICATION, 2026-12-03 09:44Z). Its production bytes are already inside the combined source below. |
| Protected-stock combined source join (`combined/`, `src/`) | second | The 26-source tree behind Codex's combined DLL 18b49c4b (installEligible false, native payment not connected). |
| Provider readiness recheck (`provider-readiness/`, `src/GarrisonRecruitmentProviderApi.cs`) | third | IsReady refuses a provider that was replaced or unregistered during its own Ready callback. Static ABI runs passed on SE 2.14.6 and 2.15.0; the 75-case managed run is recorded only in Codex's notes. |

Why it stays off main: paid recruitment needs a Script Extender inline factory (AddInlineFactory) that
the official SE 2.15 does not have, and native payment needs APIShared #135. The combined tree also
references a develop-only APIShared build (pinned hash in combined/MANIFEST.json) and a private
ByzantineSdk build.

Version numbers: the combined tree's StonePreviewPlugin.cs still says BepInPlugin 0.5.5.4 (the
installed release's number, different bytes). Main took 0.5.5.5. Any build from this branch must take
a fresh number (0.5.5.6 or later) first.
