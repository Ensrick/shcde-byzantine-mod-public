# R138 art-bank integration contract

This is an export contract, not an installed runtime implementation. The current
preview loader validates the sparse native Horse Archer slot set. Do not copy
these separate action atlases over that set and call the unit complete.

`pack.py` writes the existing ten-column TSV format, with local action slots
`phase_index * 8 + horse_facing`. `export_id` is an internal bank identifier,
not a value to write to native unit memory. The manifests retain action names,
full source clocks, phase indices and ground pivots; private runtime selection
must map actual states and counters to them explicitly.

Required integration checks:

- Route only the exact Border Rider identity. Preserve ordinary Horse Archers,
  other private troops, editor ghosts, save/load and recycled unit IDs.
- Preserve the automatic hybrid order contract: reachable explicit targets use
  the lance; inaccessible/wall targets use the bow. Defensive/aggressive may
  pursue reachable nearby targets; hold-ground does not chase. No manual mode
  button and no equipment-swap delay. The requested upright spear lift is a
  rest presentation, not a required combat delay.
- Standing/moving aim indices are relative to the horse; horse direction and
  target direction must remain independent. The two banks each contain eight
  relative aims times eight horse facings. Do not reuse only the forward bank.
- Horse gait and upper shooting clocks must be independent. R80/R109's source
  horse period is0.8s; its complete shot/cape capture is4s (3.6s shot plus0.4s
  recovery). A32-sample4s capture visits gait indices `(sample * 5) % 32`.
  All32 gait poses are present; the inverse lower-layer lookup is
  `(gait_index * 13) % 32`. Playing that lower sample order directly as a single
  gait is wrong. Verify actual saved lower surfaces/images against this mapping
  and attachment/pivots before activating it; the algebra is not a live test.
- Preserve grounded bow/case/spear, blood and held final frames in both falls.
  Disease is also required by the global death contract: reuse the ordinary
  fall with its blood/splatter disabled in3D. R138's29-action base list contains
  the two approved falls; the disease art variant is a remaining delivery item,
  not a reason to invent a different death motion.
- Preserve real shot-release and melee-contact phases when mapping the sampled
  source clocks to game updates. Native Horse Archer events are documented in
  `art/hoplite/CARRIER_HORSE_ARCHER.md`; a complete export does not wire events.
  The listed melee counters are sound events, not proof that damage happens
  there. Follow the combat-audio requirements; do not play impact sounds per
  HP-loss update or add a new damage cadence while wiring sprite timing.
- Keep owner/team colour on both layers, including saddle cloth and harness.
  The native horse layer normally receives a horse palette index rather than
  the owner. Our horse coat is baked separately; blanket tint must receive the
  actual team colour. The shield's symbol and blanket's cream/gold pattern stay
  outside the team mask.
- Apply the approved six-coat selectors and current Sentinel shield patterns
  in3D. Preserve independent shuffle bags and persistent selections. R138's
  base proof uses Bay/Chi-Rho; it does not certify all variant combinations.
- Observe action changes at game scale using existing approved cape states.
  Reopen cloth art only if an actual unacceptable pop/contact appears; do not
  ask the author to review the already-approved cape loops again.

The full export job checks input/script hashes, every geometry bound and
nonempty sampled team selection, then finishes and packs each action. Every
packed beauty/mask crop must round-trip exactly. The job stops on an error and
retains its logs and `progress.json`; those checks do not establish native
timing, variant coverage, successful installation or author game acceptance.

At completion: audit the resulting action manifests, render a native-scale
animation/variant proof, implement and check private routing, commit that
version, then stage/install with the repository's dependency/ABI/rollback gates.
The author launches and tests the game.

October9 integration: the29-action Bay/Chi-Rho bank is fully exported and
hash-verified in `runtime/border-rider-actions/assets`; the companion's README
and review records define its source/installation/live-acceptance gates. R138's
raw `target_facing` is nominal export metadata, not a native heading assignment.
The source positive-Z relative turn corresponds to decreasing native facing:
native target = `(horse - relativeAim + 8) & 7`. The companion uses the reverse
lookup `(horse - target + 8) & 7`; it never reads that nominal metadata as native
unit state. Additional variants/disease/hybrid pursuit remain open.
