# Hoplite action preview and carrier limits

The Hoplite is an exact-tagged Pikeman in the Map Editor. Ordinary Pikemen keep their own
sprites. `SpriteSwap` already draws the installed B3 atlas only for the tagged global unit IDs.
The source tree now includes a **Cheer** button beside the editor's preview unit tiles. It appears
only on the three Map Editor Units tabs, when Hoplite art and identity routing loaded. Clicking it
plays one 3.5-second *visual audition* of the installed victory sprites for currently idle tagged
Hoplites. It does not write to the unit's AI state, animation timer, orders, combat data or save.
Natural post-battle cheers still use the native Pikeman state 3 without this button.

The button follows both measured native victory tables: slots 128-191, eight facings, 40 updates
per second, five updates per table entry. It reads each Hoplite's live `r_Direction` and accepts a
unit that was already selected when the button was clicked. It cancels if that unit's selection
changes, it takes an order, enters combat, dies, loses its exact identity, or the editor popup/tab
closes. The renderer is restored to its latest native sprite request on cancel or completion;
visual removal restores the pooled renderer before dropping its identity binding. This path has
passed offline build and checks, but **has not been installed or tested in the game**. The button
is for animation QA, not a gameplay command.

## Remaining animation routes

- **Eight-facing alert.** The current Pikeman carrier idle has only 30 front-facing slots
  (192-221) and advances them at one update per pose. B4's 30-pose/eight-camera candidate cannot
  be installed by replacing that stock range: it needs a private 240-frame atlas and a tagged-only
  renderer selection using `r_Direction`, plus a clock independent of the Pikeman idle table. First
  review the B4 motion itself: its head/neck turn while the body stays steady addresses the
  author's complaint that the earlier idle swung the whole body. Its slower right-pause-left
  timing and all eight facings still need in-game QA. Do not integrate it yet.
- **Jog.** The Pikeman has one 16-phase walking gait and no run slots; changing its sprite file
  alone cannot add a second gait. B3 has an isolated 16+16-frame jog candidate. A private atlas can
  index it by the existing walk phase/facing, but a tagged-only switch needs a defined movement
  speed/intent trigger and timing to match the planned between-Archer-and-Crossbowman speed. The
  engine's movement speed must be balanced separately; substituting art does not accelerate him.
- **Ladder.** Native Pikeman logic has no ladder-climb state or permission. A shield-on-back
  animation needs a carrier/engine behavior extension first, then a private climb atlas and
  opposite-facing fall. The shared ladder source currently targets the Vanguard and Sentinel.
  Do not claim this is solved by filling unused Pikeman sprite slots.

The slot evidence is in `art/hoplite/CARRIER_PIKEMAN.md`; art review is in
`art/hoplite/actions/b4/README.md` and `art/hoplite/actions/README.md`. All future private tracks
must remain gated by exact Hoplite global IDs and restore the stock/Pikeman renderer on identity
reuse, visual removal, save reload, or preview failure.
