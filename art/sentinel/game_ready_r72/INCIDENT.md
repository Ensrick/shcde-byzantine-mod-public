# R72 release audit — OPEN for actual in-game acceptance

The author's slow/decelerating horizontal report concerned previews; it is not
a newly reported live failure. R71 preview approval supersedes R53's old 2.2 s
timing while retaining historical path/look approval. Source correction and its
baseline RED/candidate GREEN evidence are in
`../review/axe_acceleration_r71/INCIDENT.md`.

R72 installs the exact approved R71 source at the verified 1.6 s / 64-pose
production rate. The overhead and guards are unchanged. Preserve walking,
85% size, stats, native axe kill cues, masks/pivots, all installed old frames and
other unit/plugin behavior. Corrected live paired melee, cancellation/re-entry,
standing/walking, shield colours and save/load remain for the author's verdict.

Sol (ChatGPT Codex) performs the self-audit; no independent review is implied.
Initial actual installed 0.1.52 was superseded by concurrent Fire Siphoner
0.1.53 before build. Collection pins the actual 0.1.53 DLL/receipt and unchanged
R70 Sentinel atlas; source snapshot must be copied from that latest installation.
Existing log was stable during collection but may predate this runtime.

Export orchestration initially duplicated a worker after a terminated setup
process continued to its next command; the second worker was rejected by the
exclusive log lock. Only the first worker rendered pattern two. A nested string
patch then failed a Python syntax preflight before use; corrected construction
uses Python repr and both expanded exporter layers parse. Neither attempt
changed installed bytes. The deployed package must pass actual export, pixel,
packing and compiled checks; syntax alone does not establish correctness.

The first complete 512-frame variant render then failed sprite finishing because
the reused shadow NPZ referred to a topology NPY in the output directory. The
cache optimization had omitted that dependency. The exporter now copies topology
NPYs while referencing unchanged shadow projections; pattern two was finished
again from its existing native colour/mask renders. Original failure log is
retained externally. All NPZ topology dependencies must resolve before finishing.

Compiled candidate: 72,151 selector assertions, full 320-update trace,
818 unrelated methods / 169 unrelated types preserved. The actual production
fixture checks returned slots while feeding held/ping-pong native frames,
pause/repaint, identity reuse, cancellation, rewind and incomplete banks.
Both guard joins retain <3 degrees local bone step and <1 mm local translation.
These offline boundaries do not prove native combat visibility in the game.

## Final export and pre-install self-audit

All 28 action banks / 8,960 native frames are complete. All 3,584 horizontal colour/mask pairs align; unchanged bounds and solid silhouettes pass. Each newly rendered shield bank differs from approved pattern-one alpha only at 137 fractional edge pixels across its 512 frames (maximum 39/255; four half-alpha threshold changes), with no bounds or solid-pixel loss. These measurements do not claim byte-identical antialiasing. All 5,376 reused overhead/guard crops, masks and pivots equal actual installed R70 entries. Every new packed crop roundtrips exactly; all 25,368 old rows and 11 pages stay identical. 18,175 inputs are frozen. Complete compiled pair / 224 shield-colour spots inspected. Gate passed for explicit requested installation; author live acceptance remains pending.
