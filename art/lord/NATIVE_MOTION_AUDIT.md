# Lord death and melee motion audit, 2026-09-26

The staged 1,936-slot Lord remains unchanged and is **not installed**. This
audit used the installed game's stock `body_lord` sprites read-only (asset SHA-256
`9567EBDCE10EF16BAF12CF49A9CBDFA064D6B159CDBF3B2D180EA6D04C79730A`)
and the already-rendered private Lord raw frames. The comparison overlays each
sprite on a 256×256 canvas using its true ground pivot, without scaling or
recentering. Run `audit_native_motion.py` with the bundled Python 3.12 from
`CARRIER_LORD.md`. Its report, stock comparison sheets and cadence GIF go only
to ignored `art/lord/out/audit/`; they contain Firefly pixels and must not be
committed or shipped.

## Death silhouette

The reported 153-versus-123 pixel width compares the widest **stock Sprite
rectangle** in any death phase with the widest **tight alpha crop** of our
draft. On the same tight alpha basis, stock peaks at 149 px for any alpha and
140 px for alpha ≥128; the draft peaks at 123 and 120 px. These peaks depict
different actions: the stock Lord's widest frame is phase 22, facing 4, with
the released axe and shadow left of his splayed arms. The draft's widest frame
is its final side-lying corpse. The native Lord ends kneeling/hunched, while
our draft deliberately reaches the ground; a target width of 153 px is not a
like-for-like measure of the corpse.

At final phase 28, facing 3, stock alpha ≥128 spans x=35–154 (119 px, including
the dropped axe); the draft spans x=128–248 (120 px, including the grounded
figure and sword). The draft's final pose lies on the opposite side of the
fixed ground point. Across all eight final facings the minimum draft canvas
margin is only 7 px. Global scaling, a wider camera crop, or a 30 px horizontal
stretch would risk clipping, and would also enlarge the approved walk and
greeting. Keep 72 rendered px/m, the (128,80)-from-bottom pivot and the model
scale fixed.

The draft's fall is comparatively late: it is still upright at phase 22 and
reaches the side-lying pose by phase 28, with most visible descent in phases
24–28. Death displays one table entry for three 40 Hz updates (13⅓ phases/s),
so this final descent occupies about 0.30 s; the final pose is then held for
roughly 4.7 s. If that looks abrupt in game, a safe retime would **start the
grounded descent earlier, around phase 21**, sampling fractional poses from the
existing `Lord_Rough_Defeat` action into a separate candidate action. Retain
the current final pose and all other actions. A retime must check every phase
and facing for ground penetration, hands/weapon contact and at least a 2 px
canvas margin before replacing a single death slot. This has not been applied:
the current width comparison alone does not justify modifying the approved
fall, and pose interpolation may change contact during the kneel.

## Melee spin at game cadence

The native swing-B table is 28 entries over 1.4 s at 20 displayed entries/s:
phase 22 held six entries, phases 23–38, phase 38 once more, then 39, 40, 41,
43 and 47. The ignored `melee_spin_native_20fps_stock_left_draft_right.gif`
uses exactly that order and 50 ms per entry; duplicate GIF frames may be
coalesced but total playback time is 1,400 ms. `melee_stock_vs_draft_native.png`
shows eight matching samples at 1:1 size.

Both motions turn through a full sweep, but the draft reads as a mostly
upright figure rotated around its vertical axis. The stock Lord crouches,
leans, lifts and sweeps the weapon, and lets the cloak flare while the legs
reposition. Adjusting one root-yaw curve would not resolve those whole-body
differences and may make the phase 41→43→47 skips visibly jerkier. A proper
revision should use a full-body attack source or filmed reference, maintain
foot support and sword grip, then bake into the existing 22–47 phase window.
The held phase 22 and shared guard at phase 47 must match their neighboring
swings. Validate the actual sparse table order at 20 fps, all eight facings
at native 256×256, edge margins and unchanged slot/pivot contract. Keep other
five Lord actions byte-for-byte equivalent. That is substantive animation
work, so no quick spin candidate was integrated in this audit.

## Reproduction and boundaries

`audit_native_motion.py` checks the installed asset hash, verifies all 224
stock death slots and phases 22–47 of melee facing 3, measures alpha bounds at
thresholds 1/128/240, and writes the read-only comparison. It succeeded on
2026-09-26 with 250 measured stock/draft pairs. The generated GIF's frames
sum to 1,400 ms. The committed Lord blend, atlas, portrait, action names and
runtime package were not touched; no game process was started.
