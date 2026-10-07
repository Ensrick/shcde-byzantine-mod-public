# F-04 / F-05: flame aim and direct-damage review

State: **FAILED live review of 0.1.49; 0.1.51 candidate tested offline, not installed.**
F-02 remains open. F-03 attack sounds remain withdrawn, with no replacement.

Author: “8 directions of aiming doesn't really allow for the flame to be directed
at a unit very well, we may need to shorten the range. The stream of fire itself
does no discernable damage, only the fire on the ground. Log these issues and
attempt a fix and diagnostics”.

## Preserved failure

Read-only collection at 2026-10-07 18:36:48 America/Chicago, before any install:

| Evidence | SHA256 |
|---|---|
| Installed 0.1.49 DLL | A4289025483D1566E725F9FB2E9A06058FC707AC172A5E4558EF78F8D55B140D |
| Session log | 380AAD36AAB5036B06416948C3559DF328413C21810A4CF86AB2C303C0EC74B5 |
| Local installation receipt | 7628C035F33DFB760AD01CBDD9EC2FFB913FEA61EF55BBE5AB8FB80D6F120C66 |
| Plugin configuration | 4442D95DF2D8A6F94257A76BAD6A1CAA1A2983D6F3AC9589D330E36B4E3992A7 |

All five collected files had identical pre-copy/captured/post-copy hashes.
The log header and current session were retained; no restart, process inspection,
game input or desktop action occurred. Raw files remain ignored under
`_work/fire-siphoner/incident-20261007-r1`. Source: 496e1e5ecd, installed 17:18.

## Findings and confidence

1. **High, reproduced aim defect:** the combat ray tracks exact native target
   coordinates, but `FireSiphonerFlames.Draw` used only the baked nozzle axis.
   Between facings the maximum world-direction discrepancy is 22.5 degrees.
   At 84 fine units this is about 32 fine units laterally, exceeding the strip's
   8-fine-unit end radius. Existing tests validated sockets and geometry in
   isolation; they did not require Draw to consume the actual combat ray.
2. **Observed direct damage, insufficient target coverage:** first samples removed
   8/6 HP from victims 26/12/10. The same session's placement and roster records
   identify all three as exact Fire Siphoners. Requested 75 becomes 8 after
   90% resistance, and 6 after the Icon Bearer's further reduction. Later totals
   include 63,768 HP removed by direct contacts. Those totals do not establish
   damage to the author's intended ordinary targets or distinguish all victims.
   No claim that the reported failure is resolved follows from these counters.
3. **Medium, audit-discovered lifecycle defect:** a cancellation before any emission
   could send `BurstTicks=0` to FlamePlan.Validate and disable the visual for the
   session. Zero-emission streams now expire before visual sampling.

Hypotheses still open: intended targets may be missed by width/height/obstruction,
the native burn may skip a protected record, or resistant victims may make health
loss hard to see. None is diagnosed universally by the previous four samples.

## Candidate and protected behavior

- Reduce acquisition/contact range from 10.5 to **7 tiles** (56 fine units).
- Publish exact direction, slope and target distance in the existing immutable
  engine-to-Unity snapshot, guarded by unit ID/global ID/attack token.
- Project through the game's current `mapGameTileToTilemapCoord` and grid basis;
  preserve the baked nozzle attachment but point the separate 2D stream through
  the projected intended target. Fractional movement/elevation and nozzle offset
  are included. The model still has eight facings; no new 3D art was made.
- Keep 75 HP per six ticks (500 raw HP/s). Do not increase damage to disguise an
  unexplained miss. Keep 90% Siphoner resistance and Icon aura composition.
- Retain ignition windows/chance, native burning deaths and native damage calls.
- Keep the withdrawn extra attack-audio producer absent, and all other units,
  art, voices, config, stats and native hook attach/detach unchanged.

The visual originates at the displayed nozzle; collision retains the original
native feet/height origin. The rays converge on the target. Near-nozzle width,
visual overhang at obstructions, map rotations and target movement need live QA;
the projected endpoint tests do not certify those pixels.

## Production path and diagnostics

Installed plugin config → exact identity → Pre projectile release → guarded
native range/collision → held attack → six-tick contact strip → native burn
routine → shared damage hook's scoped victim override → resistance/aura → native
HP/death cleanup. Unity LateTick reads the immutable ray snapshot and draws
separate native `body_fire` sprites at the approved nozzle socket.

- `fire_contact`: source/target/victim IDs and globals, players, native/mod key,
  HP before/after, requested amount, final hook amount and resistance route.
  At most **16 distinct source/victim pairs per map**, held in a capped set.
- `fire_target_miss` / `fire_stream_stop`: at most **8 combined per map**.
  Includes range/obstruction/order reasons; misses after travel time include
  along/across distance and ray/victim height. Early travelling-front misses
  are counted but do not consume a miss sample.
- `fire_visual`: at most **8 per map**, after an actual enabled draw with guided
  snapshot, slot, range/stop, projected ray and particle count.
- Existing 30-second totals separately count intended-target checks/misses,
  damaging hits/HP and ground-fire creation calls. These counters are always on,
  with constant integer overhead inside the existing six-tick scan; no per-hit
  log or audio, no new file I/O, no unbounded queues. Only the capped first samples
  perform extra tag/diagnostic string work.

`burn_route=exact` with an ordinary troop should normally report 75 HP removed;
`exact+siphoner_resistance` reports 8, and with `+icon_aura` reports 6.
`native_skipped_or_hook_rejected` plus zero loss is an actionable unresolved burn
failure, not a successful contact. Lethal cleanup/reused records can alter the
final HP observation; lifecycle/global guards remain required.

## Offline evidence

Baseline RED ran against the preserved **actual installed DLL**: Draw did not
consume TryGetAim/FireAimRule. A separate contract run also rejected its 84-fine
range. Candidate edits had begun before these preserved-baseline runs; this is
not claimed as a strict test-first sequence.

Candidate: 10,463 checks on actual compiled handoff, the real TryGetAim getter
(synthetic immutable snapshots; no constructor/native/Unity startup), production
projection/particle code across four synthetic grid bases, 72 headings, three
heights and three target distances; invalid inputs, recycled identities, changed
attack tokens and cleared snapshots. **404 production checks** and **11 pinned
native burn/cadence harness cases** pass, with zero compiler warnings/errors.
The native harness simulates the managed callback; it does not prove the live
detour. Grid bases are controlled fixtures, not captured game pixels.

Scope audit preserves **737 unrelated compiled methods / 156 type layouts**;
only five flame types may differ. Two existing exact-range adapter constants
change to 7 and 56-squared; all their other instructions and attach/detach remain.
The shared FireDamageHook constructor, native guards and Dispose are IL-identical.
No new dependencies or attack-audio calls. `FireSiphonerMelee` is fully preserved.

## Release and review gates

The committed release descriptor supplies 0.1.51 in an isolated copy of the
actual installed source; it does not overwrite the shared 0.1.50 metadata held
by the concurrent Sentinel R70 release. `build_fire_stream_incident.ps1` refuses
an unreviewed changed installation. The current candidate targets 0.1.49 and
must be rebased/audited after Sentinel's pending 0.1.50 release before deployment
so neither chat invalidates the other's installation plan.

**Formal self-audit — Sol, 2026-10-07:** preserved actual baseline/log/config;
identified code defect separately from observed resistant HP loss; no speculative
damage buff; bounded diagnostics and real production getter regression; checked
complete owned diff, ordinary code preservation, native ABI/byte guards/detach,
no added audio, invalid/cancelled inputs and source version isolation. No
independent review took place. No unresolved new native write or detour conflict
was introduced. Current state is PROPOSED, **not installed or accepted**.

Acceptance pending on the corrected installation:

| Requirement | Author test / evidence |
|---|---|
| Aim between facings | Ordinary target at 4–6 tiles, especially halfway between facings; rotate map and move target. Stream passes through target. |
| Direct damage | Ordinary Spearman/Maceman on nonflammable ground: health decreases before ground fire exists; inspect intended HP logs. |
| Range | Fire within seven tiles, approach a target outside seven; no persistent out-of-range hold. |
| Resistance | Siphoner comparison retains 90% resistance; resistant 6/8 loss is expected, ordinary loss must be separately observed. |
| Line/elevation | Units along/beside ray, a wall and elevated/downward target; no obstruction leakage or unrelated damage. |
| Lifecycle/audio/isolation | Move/cancel/death/load stop stream; no stale zero-emission disable, no extra attack-SFX spam; ordinary Fire Thrower unchanged. |

Do not close F-04, F-05, F-02 or U-FIR-02 without the author's corrected-version
verdict. Installation/rollback must be recorded separately once actually performed.
