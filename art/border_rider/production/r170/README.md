# Border Rider delivery audit and runtime corrections - 2026-12-08

**Source corrections verified; not installed or ready for an author game test.**
The author requested the finished Border Rider in game using the current
workflow. This audit found that the earlier export never finished. A newer
loader or a successful fixture cannot substitute for those missing assets.

## What is verified

- All 29 frozen R164 source scenes are accessible through the preserved source
  map and match their approved SHA-256 pins. No geometry, pose, material,
  original texture, animation, camera or lighting was edited.
- R169's scoped standing assembly approval remains intact. Historical R165
  progress is 11/29 fully processed base actions; standing_aim_3 additionally
  has recovered complete raw/finished/atlas output but still needs its semantic
  gate. Twelve raw receipts declare full pair counts. This inventory does not
  re-certify their pixels or turn that into 12 completed actions.
- All six coats and seven Sentinel round patterns remain mandatory. There are
  no completed R166 changed-layer jobs: 0/319. The complete catalog requires
  377 entries, including the 58 exact base aliases, for 42 independent pairings.
- Current installed Preview member contracts and selector routing pass the
  actual-metadata check. The retired BorderRiderActions addon is still absent
  from the live plugins directory. No game or dependency files were written.

## Production runtime corrections

The public SE appearance-save handler is registered before graphics readiness
and before checking Preview's art pin. A graphics or identity-qualification
failure keeps the persistent save owner alive; normal driver teardown owns
unregistration. An unavailable native discovery query preserves the last valid
choices, remaining bags and RNG state, with a bounded diagnostic. Normal scans
run at most once per ten map ticks; first-visible identity misses and saving
force a complete sorted discovery.

Malformed payloads remain faulted for rendering. Payloads within the existing
1,000,000-byte parser bound are retained and returned as independent opaque
copies; they are never treated as a valid empty map. Oversized payloads are
explicitly refused. SE catches callback exceptions and can continue saving
without that blob, so preservation of oversized input is **not** claimed.
Native archive I/O remains outside the fixture boundary.

Load/unload callbacks publish a world epoch. Unity update/paint consumes it
before using presentation clocks, preventing reused global IDs from inheriting
old shot/idle timestamps after a synchronous reload at equal or higher ticks.

Independent 64-phase horse/rider seat correction previously retained as many
as 32,768 generated Sprite objects for one aiming action/shield bank. It now
retains currently referenced corrections plus at most 1,024 unused corrections
globally. Destroyed corrections are not retained in a second object list. The
existing texture target remains soft: this does not prove a hard total-memory
limit or acceptable full-bank residency in the game.

The user-authorized read-only reviewer found no further must-fix regression in
these changes after the epoch correction. This is source review, not runtime
or visual acceptance.

## Checks and boundaries

`evidence/verification.json` records the linked production-source checks and
their hashes. The five final suites cover 26,106 assertions:

| Suite | Assertions | Boundary |
|---|---:|---|
| Early archive/graphics fault/discovery/teardown | 22 | Native/Unity/archive callbacks are named fixtures |
| Incompatible Preview pin, save owner retained | 5 | Real production Begin, fixture Preview binary |
| Independent appearance pools/save/discovery | 104 | Production state/bridge, fake native unit store |
| Current installed metadata and routing | 25,882 | Actual deployed metadata, simulated native slots |
| 64-phase paired playback/lifecycle/cache/reload | 93 | Production driver/router/bank, fake Unity/native |

The warning-as-error diagnostic build succeeds. These checks do not establish
actual rendered pixels, native archive behavior, game FPS, native combat orders
or live initialization. The diagnostic launcher copies its child environment,
forces the two .NET first-use safety defaults false, and records registry
environment value/type digests before/after without exposing their values.

## Delivery gates still open

1. **Finish the render bank safely.** Preserve the old GPU queue and its 12 GiB
   stable launch floor. The latest whole-host sample was below that floor.
   Do not restart stale workers or adopt unreceipted partials. The Cataphract
   fast-export workflow is still on its separate resource-safety hold and is
   not a proven replacement. A separate CPU route would first need a qualified
   exact worker/Job envelope, reserve/deadline/watchdog/descendant supervision,
   refusal and finite-closure tests, and a small pixel-equivalence proof. No
   such unqualified native workload was launched in this round.
2. **Complete all appearances.** Render and qualify all 319 changed layers from
   the approved 3D material recipes; preserve source alpha/layout, upper/lower
   isolation, all eight facings, shadows, team masks and standing/moving seat
   anchors. Assemble extreme light/dark pairings for review. Do not offer a
   base-only test build.
3. **Converge on the current DDS loader.** The retired DDS owner loses the later
   variants and standing/64-phase fixes; do not copy it wholesale or repin its
   rejected R138 bank. Current VerifiedDdsPage does not qualify BorderActions
   as an owner. Use a reviewed legitimate capture path preserving exact logical
   bytes through upload/capture before returning a pooled buffer. Qualify the
   Heraldry companions and measure real active-bank residency and first use.
4. **Resolve dependency promotion.** A fresh official gate on this date reports
   installed SE 2.14.6.0 (`904f735a...`) OUTDATED versus official v2.15.2. The
   gate blocks promotion. The shared dependency owner must use the established
   named-version approval, complete compatibility/coexistence gate and atomic
   dependent-bundle transaction. This art task did not swap the cohort.
5. **Install and verify the exact candidate.** Build only versioned committed
   inputs, requalify the exact Preview pin, take the shared install lock with
   the game closed, record rollback/protected hashes, run whole-install ABI and
   supported silent G0/S1 checks. Preserve the installed MountedHybrid owner
   and its melee-first contract. Only then ask the author to review appearance,
   all variants, shooting pairs, lance attacks, shadows and save/load in game.

`U-BOR-04` and `U-BOR-06` remain open. No new visual approval, full export,
installation, silent installed-candidate launch or author acceptance is claimed.
