# R138 0.1.0 rejected in-game installation

Owner/reviewer: Sol, self-audit. State: **FAILED author live review; correction
in progress, no replacement installed.** Historical installation receipts and
source approvals remain valid records of those earlier stages.

Author reports, 2026-10-09:

> The animations are flickering and not playing correctly when shooting from
> horseback it looks like there are two of him mounted.

> We don't have the proper shield variants. We don't have the horse color
> variants. We should see all the variants I requested.

> The clipping of the spear on the back when firing the bow is noticeable, the
> spear goes through the horse's body.

> When given an attack order, they shoot, they do not attack with the lance.

The agent presented an explicitly base-only art package for testing while
omitting required variant and gameplay work. That was not a complete delivery.
The old fixture passed using one-pixel textures and a simplified Preview
boundary; it did not validate isolated lower-layer content or actual composition
at independent horse/rider phases. Assertion totals did not establish that.

## Preserved baseline

Installed plugin: ByzantineBorderRiderActions 0.1.0, source
`454b13355089c70b82a6899b93e012ba3525fbb0`, DLL SHA-256
`11b793a30087b218b85655132e94b469e24df48b6c81bffe0c123fbf4ece4b51`.
All 180 installed files and the original receipt were copied into ignored
`../_work/incident_20261009_capture/installed`. Their hashes match the receipt.
The author's existing LogOutput.log was captured before any game write; its
before/after hashes match. Capture time, dependency hashes, session limitations
and inventories are in [capture.json](capture.json). Raw log and managed-game
inspection stay ignored. No game launch or desktop input occurred.

## Required correction and acceptance

| Requirement | Required evidence before another complete-delivery claim |
|---|---|
| One rider during all shooting | Lower horse/legs bank contains no duplicate torso/head/weapon; upper bank contains only its intended surfaces. Compare independent gait/shot offsets through all eight horse facings and eight relative aims, including entry/recovery. Verify final managed assignment and later overwrite behavior. |
| Correct playback | Complete shot draw, hold, release and recovery at native cadence, with coherent paired layer selection and no fallback flicker. Author must confirm the corrected version in game. |
| Back spear | A real back attachment and explicit spear/horse surface clearance throughout standing and moving shots, including independent lower/upper phase composition. Show close and game-angle motion before export; no claim that penetration is too small to notice. |
| Six horse coats | Bay, Black, IronGrey, Chestnut, Palomino and White from the approved 3D materials, on all relevant actions. Source: art/horse/kenchoo_coats/six_coats_r49 and approved darker Black R43. |
| Seven round shield patterns | All current approved Sentinel patterns: chi_rho, flower_border, crescent_star, tetragrammatic_cross, four_discs_cross, scalloped_star and diamond_ring. Preserve the current forearm fitting, rough surface and team mask. The later teardrop was rejected; do not revive it. |
| Independent variant pools | Random first pick, then remaining-pool picks until every option occurs once, repeated independently for coats and shields; exact identities and assigned variants persist across save/load. Do not change Cataphract distribution. |
| Melee-first commands | Implement docs/design/MOUNTED_HYBRID_COMBAT.md: reachable ordered unit/building uses lance pursuit/contact; inaccessible wall target uses bow. Defensive/aggressive nearby engagement prefers melee; stand-ground does not pursue. Opportunistic moving fire must not cancel an explicit melee order. No mode-switch animation or manual toggle. |
| Protection/deployment | Stock Horse Archers, other units, stats/audio/configs and other owners' files preserved; production-path regression and current dependency/ABI gates, committed source, closed-game lock, backup/receipt. Author acceptance remains necessary. |

## Findings and correction status

1. **P1, reproduced output defect:** the installed lower moving-shot layer
   already contains torso/head/bow pixels. The upper layer repeats those pixels.
   At matching phase they overlap; independent gait/shot phases expose two
   performances. [Separated baseline layers](layer-split-baseline.png) reproduce
   this from the installed atlas without launching the game. Export isolation,
   not just the runtime's identity and lifecycle, needs a regression.
2. **P1, confirmed missing scope:** package contains Bay/Chi-Rho only and the
   melee-priority controller was not installed. The omissions explain missing
   variants and ordinary Horse Archer attack-order behavior.
3. **P1, author-observed spear penetration:** source equipment and layered
   composition require explicit whole-action clearance. Cause is under
   investigation; historical equipment/cloth checks did not certify this.
4. **Unknown additional playback causes:** inspect native paired request order,
   current renderer offsets and overwrite paths. Log `first-action` proves bank
   selection, not coherent final output. Do not attribute every symptom to the
   first identified defect without testing.

No issue is closed. Next steps are a failed-export isolation reproducer,
corrected layer-isolation proof, spear-mount motion review, complete variant
bank/persistence integration, and completion/review of the native hybrid
controller before a replacement installation.

## Corrections reached in source

- Layer isolation: animated `hide_render` was reset inside the actual Blender
  render. Camera-ray visibility now isolates the lower pass in both exporters;
  the source's animated visibility and geometry are preserved. The two tested
  opposite horse facings contain 1,605/1,723 visible upper-layer pixels with the old
  exporter and zero in the corrected lower pass, using independent red/blue
  geometry classification. [Actual pixel regression](layer-pixel-regression.json)
  and [independent gait/shot composition](layer-isolation-correction.png).
  Complete-bank rendering/facings and live playback are still pending. Source
  hash/crop tests and coincident-phase preview inspection previously missed this.
- Gameplay: [mounted controller0.1.1 candidate](../../mounted-hybrid/review_20261009/README.md)
  routes reachable attacks to mounted pursuit, preserving wall-target bow behavior
  in the native-FSM fixture. Its old target-search hook collision is reproduced,
  then corrected at the Horse Archer caller. No gameplay or corrected art was
  installed. Full navigation/contact and second technical review remain required.
- Back spear, six horse coats and seven round shield patterns remain open.
  No review or deployment of those corrections is claimed by these regressions.

## Subsequent controller-only author trial

MountedHybrid0.1.2 is now installed from committed source1dda34a43f after the
independent native review, 100 committed checks and fresh dependency/whole ABI
gates. [Exact scope, receipt and rollback](../../mounted-hybrid/INSTALLED.md).
The native contact/completion probes resolve the missing continuation for a
bounded trial; real map movement and author gameplay acceptance remain pending.
This deployment did not replace the failed R138 artwork, back spear or variant
banks. Their reopened failures remain open.
