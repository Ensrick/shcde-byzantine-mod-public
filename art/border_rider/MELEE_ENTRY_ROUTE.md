# Border Rider melee-entry route (source design)

2026-09-26. No game process was started and no runtime or art was changed for
this note. This is a small route for the visible jump from bow in the left
hand / spear on the back to bow cased / spear in the right hand. The normal
Horse Archer melee block is 18 phases and loops; both unit melee and building
attack use it. There is no native equipment-transition block.

## Minimum visual-only implementation

Keep the 2,848-slot staged carrier atlases unchanged. Add a **private,
upper-rider-only melee-entry atlas** with 7 phases × 8 facings = 56 normal
sprites and matching team-mask page. It uses the existing upper-rider camera,
64 PPU, world-ground pivot, scale, colour and chop-foot material rules. The
horse/lower layer continues to use its current melee slots 128–183 during
these seven phases. Phase 7 of the entry must lead continuously into the
ordinary upper-rider **phase 8** (the first native hit); no extra attack time
or damage is introduced. A candidate action can use the first four phases to
release the reins briefly, case the bow and take the slung spear, then phases
5–7 to wind up. This is only 7 × 4 native updates, roughly **0.7 s** at 40
updates/s, so it needs a real native-size timing review before approval.

Select the entry art inside the existing `SpriteMapping.SetBodySprite` hook,
after the stock draw and the existing stock-sprite conflict check. The hook
already binds each renderer to a unit ID, reads the exact Border Rider global
ID, and sees the file/image/alternate request. For GM 194 only, convert
`image - 1` to a slot. Melee is slots 128–271; its phase and facing are
`(slot - 128) / 8 + 1` and `(slot - 128) % 8`. On a transition from a
non-melee upper-rider slot to melee **phase 1**, arm one entry pass for that
exact `(unit ID, global ID)`. Substitute private entry slot
`(phase - 1) * 8 + facing` only for phases 1–7. At phase 8, resume the
baseline private melee atlas. At the native 18 -> 1 repeat, the previous
state was still melee, so the draw does not replay. If the first observed
melee frame is later than phase 1, use the baseline atlas rather than a
partial entry. Both native state 106 and building-attack state 107 can use
this rule because they select the same image block.

The same snapshot should be used for identity and art selection. Clear the
entry flag when either layer leaves melee, the unit dies or changes global
ID, the visual is removed/recycled, the hook unwinds, or a save reload
invalidates the binding. Never tag by native Horse Archer type alone. A
missing/invalid entry atlas disables this optional overlay atomically and
leaves both current Border Rider layers intact. Extend startup preflight to
require precisely 56 normal upper-rider slots, zero alternates, valid hashes,
alpha, mask and pivot. The new art must stay in its own path and must not be
registered as a GM 194 carrier-wide replacement.

This proposal deliberately leaves native animation counters, hit timings,
damage, movement, projectile creation, and save data alone. It also avoids a
wall-clock transition that could keep animating during pause or desynchronize
at another game speed. A phase-1 entry has to be confirmed by a read-only
live trace before coding; the carrier's static table alone does not prove
that every melee entry is first displayed at phase 1.

## Cases this minimum route does not solve

- Leaving melee for ride, idle or shooting still stows the spear and retrieves
  the bow in one frame. There is no shared native exit block, and idle's first
  pose can be held for seconds. A timed exit overlay needs a measured native
  simulation clock or explicit native update event; the current Unity
  `PreviewDriver.Update()` is per render frame and is not a proven sim clock.
  Do not advance a gameplay transition from `Time.realtimeSinceStartup`.
- A shot can be interrupted at more than one pose. One entry beginning from
  the low bow hold cannot visually match a fully drawn bow. Before authoring
  variants, trace whether native combat actually enters melee mid-draw. If
  it does, add a separate upper-rider entry keyed by the last shot phase or
  accept the stock-style snap for that rare case. Do not let a variant show
  a later hit or different projectile timing.
- The native Horse Archer's first melee cycle triggers sword-like swish at
  counters 4 and 13, metal clash against some armored targets at 5 and 14,
  and target hit sound at 7 and 16 (phases 8 and 17). Building attack has its
  own sound at counter 15. A spear draw during phases 1–4 will make those
  first swish/clash cues particularly conspicuous. Audition them in-game;
  if wrong, use an **exact-tagged** event/call-site sound override for the
  Border Rider, not a replacement of shared sound IDs or a Horse
  Archer-wide change. Reuse an appropriate native lance/thrust cue where
  licensed/available. Sound work is separate from this art pass.

## Proof before integration

First render phase 1 from ride/idle carry, entry phases 1–7, ordinary melee
phase 8, ordinary phases 9–18, and the 18 -> 1 repeat at native sprite size
for all eight facings. Check the bow case, spear hand, reins and strap; the
horse/lower body remains the same during substitution. Then test an exact
Border Rider beside a stock Horse Archer with repeated unit and building
attacks, an interrupted shot, death during entry, save/reload, and pooled
renderers. If the seven phases cannot show a convincing change, leave this
optional overlay out and keep the honest baseline until a measured runtime
transition is available.
