# Border Rider0.1.0 scope and self-audit

The author requested the approved Border Rider art in game. This release adds
one companion, not a replacement Preview or Units build. Source scenes/rigs,
weapon fit, cape captures, original fists and author approvals remain unchanged.
The installed game is not launched or controlled by the agent.

| Boundary | Evidence and practical limit |
|---|---|
| Exact identity | Production PreviewBridge, actual installed member/signature audit, DLL hash pin; fake native-store lifecycle includes owner changes, map/load/reset, recycled IDs, incompatible carrier and renderer discovery. Stock carrier lacks the tag and remains outside this route. Live save/load and other-plugin interaction remain author QA. |
| Managed paint | Original called once per paint; actual SetBodySprite metadata checked. LateUpdate invokes that managed route to present private frames. No CrusaderDE.dll RVA detours, unit-memory writes, order/target/damage/audio/resource changes. Fake MonoMod dispatch proves forwarding under its stated boundary, not live hook order. |
| Animation clocks | Production selector tests preserve all40 frames of each thrust, all64 of both falls, final grounded corpses, every heading/relative target pairing and independent shot/gait lookup. Native tables supply clocks. Real timing, combat and smoothness remain author QA. Hurt-audio counters are not damage events. |
| Materials and pivots | ArtBank hash-checks every asset and validates all phase/facing rows, paired masks/pages and PPU. Owner uses official named SE fields and native rider palette on both layers. Read-only saved hip rings supply moving-shot sprite-plane translation; no new anatomy solve. Real team shader and clip/transparency appearance remain author QA. |
| Readiness/failure | Actual Awake and persistent Driver.LateUpdate are invoked through named BepInEx/Unity test boundaries, including destruction of the plugin shell, delayed readiness and final output assignment. Diagnostic waiting/ready/first-action messages are bounded. Texture failure leaves the original result, logs once, and cleans partial allocations. Fatal initialization/driver failure restores owned sprites and removes its hook; other-mod sprites are retained. No claim that a ready message proves activation. |
| Cache | Pages load by action. Inactive tracks can be evicted above768MiB; active tracks/paired ghosts cannot. Many simultaneous active directions may exceed this target. Exact sprite pixels stay uncompressed. First use may briefly pause. Real performance remains author QA. |
| Deployment | A committed isolated extraction supplies the build/assets/tests. Fresh official SE currency, exact dependencies/candidate hashes, game-closed check, install lock, protected-file inventory, atomic owned-folder publication, rollback and whole-install ABI/graph checks gate installation. Five production-installer fixtures use explicit command/process boundaries and real temporary filesystem/locking/hash operations. |

Native-pixel static review inspected six states in eight facings, plus64 moving
forward-shot/gait combinations with fixed shot sample16. The exported waist
remains seated in those sampled combinations. This is not a complete motion,
all-aim clearance, real shader or live gameplay verdict. Separate production
selector playback plans/media document simulated native clocks and paired
pixels; any inspected landmarks are credited specifically, not as game QA.
The final review also inspected the sixteen standing/moving aim families at
native aim phase21 with horse facing3, plus six temporal landmarks in facings
1/3/7 for low/medium lance, ordinary fall, standing aims3/4 and moving aim0.
`all-aims-seated-proof.png` and the24-bank playback manifest retain that evidence.
This does not certify every contact, all native frame combinations or live motion.
GIF delays use10ms time units with cumulative rounding to preserve each
sequence's total native duration. Shot proof snapshots are50ms apart, and
thrust/fall proofs are25ms apart; these do not replace the live Unity frame loop.

This is a **Bay horse/Chi-Rho shield base art test**. The original saved visual
selections are preserved, but this art package does not show the six coats or
all shield patterns. Those exports, disease fall without blood and the separate
automatic hybrid melee-pursuit controller remain open. Do not install the
unreviewed mounted-hybrid native prototype as part of this package.

Review was performed by the owning agent; it is not an independent review.
Source approval, complete base export, installation and author in-game
acceptance are separate states. U-BOR is not complete after this installation.
