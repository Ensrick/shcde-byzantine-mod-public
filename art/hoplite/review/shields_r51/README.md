# Hoplite shield review R51 — 2026-10-11

Author: “The shields are not right. Let's review the shields again”. U-HOP-04
is reopened. This does not reject the approved digging motion or alter R50's
historical installation receipt. No model, sprite, runtime or game files changed.

The read-only collector preserved the existing game log (unchanged during capture),
installed DLL/info/appearance table and the exact atlas pages/tables used for this
review under `C:/CodexArtReviews/hoplite_shields_r51/snapshot`. All 545 R50-owned
installed file hashes still match the receipt. All six frozen shield scene hashes
also match R50's inputs. This establishes byte provenance, not live visual quality.

Review media in `C:/CodexArtReviews/hoplite_shields_r51`:

- `source_six_shields_close.png`: existing Cycles red-team close-ups of the six
  frozen sources; this is source art, not installed-game screenshots.
- `installed_six_shields_teams.png`: actual installed front idle slot 192, native
  1×/2× pixels on the existing red/blue/yellow vanilla-player review palette.
- `installed_all_facings.png`: actual installed alert slots 0–7, all eight
  directions for every clean-beard design, red team, nearest-neighbor 2×.

Acceptance requirements retained: six eligible designs; no blank spawn; smooth
surface without boss; white flower/crescent; bright cream-gold Chi-Rho/crosses;
full-width/full-height crosses with larger Bs and spaced discs; clearer star;
team-color fields and optional black beard. Current author correction takes
precedence. Specific wrong design/feature and live selection behavior remain
unknown; no speculative correction has been made.

Same-agent visual inspection covered all three decoded sheets. The source
close-ups identify the intended design shapes, while installed images show the
loss of detail at native resolution. Byte substitution is not reproduced.
The prior coarse small preview and numerical checks did not establish author
acceptance. A defect-specific reproducer and corrected candidate depend on
identifying the visible problem. No game launch or live spawn observation.

Installed baseline: ByzantinePreview 0.1.9, R50 source
`9fd6e0f752e3c5fd0b8bf8bad18d9250bcdb463c`; rollback retained in the R50 receipt.
All corrections and author acceptance remain pending.
