# R139 Vanguard correction delivery

The author's October11 review failed R138/.66. Historical install receipts and
3D motion approvals remain preserved; live acceptance is FAILED. This revision
does not close that review or claim the whole Vanguard is complete.

First candidate: **Units0.1.67, gait-only author QA**. Standard Crossbowman base
delay selects the existing approved walk; a faster configured base delay selects
run. Two existing drawing/refresh callers share the same exact-identity read and
selector. Native speed, cadence, AI, inventory, other units, sounds and art bytes
remain protected. Capped assignment records expose native/art slots and bank
reuse; they do not certify a later hook's final camera output.

**Installed October11 at13:10 America/Chicago:** exact Units0.1.67 SHA256
`9773471b01a79776bff8b180652b0914fbef002f29afd14050d88bc3ed96d0b9`, source
`84ecbb54b9110a7c6b03418b162c538462e1031d`. The guarded two-file receipt and
rollback are in [install_receipt.json](install_receipt.json).4588 other
plugin/config files and137 existing Vanguard asset files are hash-preserved.
Whole27-assembly native ABI/readback passes with0broken/errors and5 existing
warnings. No game launch or desktop action. Author gait verdict is pending.

The extra fresh candidate-target gate was invoked incorrectly and its hash
assertion failed; orchestration wrongly proceeded despite it. The installer
candidate binding and final whole-stack readback passed. This failure, exact
scope and checked runner correction are recorded in
[DEPLOYMENT_GATE_REVIEW.md](DEPLOYMENT_GATE_REVIEW.md), without rewriting the
historical result. Use `guarded_install.py` for the next deployment, never
separate unchecked prerequisite/installer calls.

Still open:0/finite/depot-only ammo and the placeable Arsenal/native building
menu; missing current throw/climb/death appearance; actual melee bank/final
output trace; deeper 3D team materials; matching triangular back and diagonal
paint. The source depot's independent audit is a blocker to enabling it as-is.

Full action coverage is executable and intentionally RED. Gait-only QA is a
bounded correction, not a full-unit release. Art corrections are proposed
source previews awaiting the author's verdict; no full sprite export starts
before that review. No game launch, desktop input or foreign process changes.

First author check: at normal settings the Vanguard should walk. Increase his
configured base speed to confirm run, then restore normal speed to confirm walk.
Check multiple directions and a save/load; ordinary Skirmishers remain unchanged.
The capped `VANGUARD_ROUTE` log records assignment at our hook, not final camera
acceptance. The inherited startup text may say .66; BepInEx metadata/info/hash
identify this .67 correction.

Source previews pending author review:
- R140: `D:/CodexArtWork/vanguard-r140-team/team_comparison.png`.
- R141: `D:/CodexArtWork/vanguard-r141-render-r4/shield_comparison.png`.
Neither preview is installed. Preview soil disk remains absent from production.
