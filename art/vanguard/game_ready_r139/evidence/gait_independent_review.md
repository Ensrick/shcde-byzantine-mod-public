# Independent review: Vanguard R139 gait-only candidate

Reviewed October 11, 2026 by delegated reviewer
`vanguard_ammo_safety_review`, separately from the implementation/self-audit.

**Verdict: no native-memory, identity or new-hook safety blocker was found in
this narrow presentation correction. It can proceed to a guarded gait-only
installation for author QA, subject to the release conditions below. It is
not a complete Vanguard release, proof of live activation, or author acceptance.**

Exact reviewed candidate:
`C:/CodexArtWork/vanguard-r139-gait-candidate-r2/ByzantineUnits.dll`, SHA256
`dd8667c331ef8b7fc25713e3dc0bdcd237def07856869818498b50f334d8e1f6`.
Source commit: `b6a2d407159a1b0e91868e6c10847cdd50cd4515`.
Failed baseline .66 SHA256:
`eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c`.
The candidate's BepInEx plugin metadata/info version is 0.1.67; its assembly
identity remains 0.1.66.0 deliberately for the scoped transplant.

Only this report was written. No game launch, desktop control, process changes,
native/live file writes, shared runtime edits, ammunition activation or new
worker was used. I read the new source/build/patch/scope/regression/reader/ABI
records and independently decompiled the exact candidate and relevant installed
SE APIs. I did not rerun a game or pretend the fixtures were live tests.

## Complete path reviewed

The existing .66 initialization, `UnitPlacement` constructor/Install/save identity
handlers, `UnitSprites.Install` managed hook and Unity binding subscriptions,
frame loading, refresh entry, original callback, disposal and sound removals are
retained. The binary transplant changes exactly two existing bodies:

- `UnitSprites.SetBodySpriteHook`: after original forwarding, exact live tag and
  existing action remap, read the Vanguard base delay, apply shared gait selection,
  retain alternate-frame/material/conflict handling, assign the sprite and record
  a capped route observation.
- `UnitSprites.RemapChanged`: after exact live tag and existing action remap,
  use the same reader/selector to compare desired slot with `DrawnArtSlot`.
  The existing `RefreshVanguardAnimations` calls this and repaints through the
  same production hook when necessary. A changed speed can therefore change gait
  even while the native image itself holds.

The only new placement method is `TryReadVanguardMotion`; the only added type is
`VanguardGait`. No speed setter, unit state/ammo mutation, native hook, save key,
driver, dependency, existing type field or resource is added by this correction.
The installed SE APIs and current unit memory are read under the placement
owner's existing `EngineInterface.threadLock`.

## Findings and verification

### G1 — exact live identity/read branch is suitably narrow

`src/UnitPlacement.cs:144-157` rejects nonpositive slot/global, missing unit,
recycled global, nonalive native record, absent exact saved tag, another variant,
and wrong native carrier. It reads named `r_CurrentSpeed` and installed
`GetDefaultSpeed(CHIMP_TYPE_XBOWMAN)` and rejects values outside 0..32767.
Ordinary Skirmishers cannot acquire the new decision by carrier type alone.
Ownership is not used to select gait; the existing exact-unit appearance behavior
is retained for units of any player rather than making a player-specific override.

The actual compiled reader fixture executes candidate `TryReadVanguardMotion`,
candidate identities/catalog and installed SE `TryGetUnitById`/`GetDefaultSpeed`
against private arrays. Its 24 scenarios cover delays, unchanged memory bytes,
invalid/recycled/dead/wrong/untagged identities, another tagged unit, restored
identity, changed/invalid live Crossbowman default, unavailable unit array and
identity clearing. It supplies the singleton factory and placement constructor/
engine allocation; it does **not** execute real Awake/LibraryLoaded or map loading.
That boundary is accurately disclosed in `motion_reader.json`.

The new method does not create, own or dispose native pointers. It uses the
existing named SE read contract. No unresolved new write/detour risk analogous
to the separate ammunition prototype is introduced.

### G2 — selector matches the requested gait semantics

`src/VanguardGait.cs:10-25` treats native speed values as delays: smaller is
faster. Installed SE's decompiled `GetDefaultSpeed` reads the lower 16 bits of
the speed-default table; the native Crossbowman entry is 2 in this baseline.
The selector uses the live API value rather than hard-coding 2:

- delay equal to or slower than Crossbowman -> walk slots 0..255;
- faster configured base delay -> run slots 256..511;
- invalid identity/read/state/facing/slot/missing selected frame -> retain the
  preexisting mapped result;
- preserve native weapon kit, 16-phase gait index and actual live facing.

States 2/101/105/122/123 and movement requests while approaching dig/fill are
gated together with native slots 0..511. Nonmovement slots/states cannot turn
throw, melee, dig, climb, death or Cheer into a gait. Native base delay is used
deliberately; temporary terrain/native run bonuses in `r_CurrentSpeed2` do not
make the standard Vanguard display a run. Patrol/approach motion at a faster
configured base delay may display run, which is consistent with a speed-based
presentation rule rather than preserving every stock patrol flag's walk choice.

The unchanged .66 selector produces baseline RED: 25,088 calls and 8,960
failures against the intended rule. The actual compiled candidate produces
GREEN: 31,245 calls and zero failures. Those calls cover all phases/eight facings/
both native kits, faster/equal/slower delays and the stated negative cases.
The test supplies slot/identity/frame availability directly; it does not by
itself prove the production caller executed. Source and independent candidate
decompilation confirm both actual caller branches use the reader and selector.

This is a **gait presentation correction**, not a correction or measurement of
actual tile speed, native run bonus/substeps, distance-per-stride or walk cadence.
Those values are unchanged. Author QA must distinguish the displayed gait from
the broader requirement of Crossbowman-equivalent gameplay pace.

### G3 — assignment, alternate frames and competing hooks are preserved

The original `SetBodySprite` is still forwarded first. Exact identity/file/range
checks still gate the custom branch. Main paint still selects alternate frames
when requested (falling back to normal if absent), keeps the existing team
material/chop handling and refuses to replace a sprite already changed by the
original/downstream hook chain. The refresh decision uses the same gait formula.
`RelaxedIdle` runs afterwards but remains gated to idle ownership; it does not
replace valid movement with an idle under this change. Editor ghosts do not read
unit speed or receive live gait decisions.

The current captured 18 appearance banks contain all movement normal/alternate
keys, so remapping standard native run slots to walk has complete existing bank
coverage. No new sprite/mask/pivot export is required for this narrow correction.

Neither fixture executes a real Unity SpriteRenderer or a competing hook that
assigns another sprite after our hook returns. The new observation means
**assigned at this hook**, not observed by the camera or final after all hooks.
The preserved conflict guard and compiled scope support safe coexistence for
the narrow delta, but do not prove live coexistence or every later writer.

### G4 — compiled preservation is strong and correctly limited

`scope.json` pins the reviewed candidate and failed baseline and reports 887
unchanged existing method bodies, two changed callers, only the new reader/helper,
and unchanged existing metadata/resources/assembly references. The scope tool
checks actual Cecil bodies, exception handlers, locals, type/method contracts,
donor equivalence and one reader/selector call in each changed method. The patch
removes imported self-assembly references by mapping only exact existing local
types, rather than retaining an extra copy of Units. Independent candidate
decompilation confirms those reader/select branches and the original forwarding.

This preserves Sentinel R80, other unit mechanics, existing lifecycle and
compiled sound quarantine. The official dependency currency record is dated
17:38 UTC October 11. `whole_candidate_abi.json` tests the reviewed DLL in the
current whole plugin stack: 26 targets, zero broken, zero errors and five existing
warnings; native game SHA is FBCB9319. Those unchanged shared-site warnings are
not converted into an assertion that every live hook works. They are not new
gait detour conflicts because no gait detour or native patch site was added.

### G5 — route diagnostic is bounded but its `legacy` label is too strong

`VanguardGait.Observe` logs at most 64 first action/state/gait/base-reference/
alternate combinations per process. It performs no file writes/input/native
mutation and says `assignedAtHook`. It does not log every unit, phase or facing;
absence of a record for those cases is unknown, not successful coverage. The
per-process cap is not reset by map changes. That is acceptable for a first
launch diagnostic when these coverage limits are explicit.

However, `src/UnitSprites.cs:693-698` passes
`ReferenceEquals(frame, baseFrame)` as `legacy`. This proves only that the chosen
FrameArt object is reused from the **base bank**. The base bank itself contains
both current movement/actions and retained legacy appearance. If the shield
overlay failed and base art is selected, current base movement can be logged as
legacy=true. Conversely, object-reference comparison is not a source/action
provenance manifest.

**Action before calling this a provenance gate:** rename/document this as
`baseBankReuse` or `baseBankFallback`, and correlate native/art slot with the
actual current-bank coverage inventory. Do not decide that an animation uses
the old model from this boolean alone. This is a diagnostic interpretation
defect, not a native-memory or gait-output safety blocker in the reviewed DLL.

The inherited Units startup string still says 0.1.66 in unchanged code. Use the
0.1.67 BepInEx metadata line and exact installed SHA/receipt when matching the
author's next session; do not use that inherited string as the sole version gate.

## Release conditions and author checks

This limited correction need not wait for every Vanguard art/ammunition issue
to be complete, provided it is explicitly released and tracked as **gait-only
QA**. It must not be called a completed/game-ready Vanguard. Old throw/climb/
death appearance, finite-ammo/depot behavior, pale tint and shield defects remain
open and unchanged. The full required-art coverage gate remains RED and cannot
be waived into a complete release merely by this independent review.

Before the guarded two-file installation:

1. Commit the exact reader-fixture/review/evidence ownership records used for
   release; verify reviewed candidate SHA and current live .66 baseline SHA.
   Rebase rather than overwrite if another owner advanced the shared plugin.
2. Recheck the complete official dependency package, whole candidate native ABI,
   compiled nonowned/Sentinel R80/sound preservation and relevant existing asset
   baseline immediately before deployment. A one-assembly currency report alone
   is not the complete package gate.
3. Use the shared install lock, closed-game check, committed guarded installer,
   rollback and receipt. Never terminate the author's game or a foreign test.
   Read back installed bytes and whole native ABI after the transaction.
4. Keep author game acceptance pending. A new candidate hash after any patch
   requires its own current scope/regression/reader/ABI records; this report's
   exact binary verdict does not automatically cover an arbitrary rebuilt DLL.

The author-facing QA should be short: an exact Vanguard at standard settings
walks in both currently displayed native kits/eight facings; faster stat-editor
settings use the approved run; reverting speed returns to walk; stock Skirmisher
and other units remain unchanged; save/load/new placement keeps the gait decision;
existing attacks/idles/Cheer retain their prior routing. Read the resulting
0.1.67 session's actual route/conflict logs without input or desktop control.
Any missing execution sample or later overwrite is recorded as unknown/failed
and investigated, not treated as acceptance.

## Exact R3 addendum — October 11, 2026

Reviewed final candidate
`D:/CodexArtWork/vanguard-r139-gait-candidate-r3/ByzantineUnits.dll`, independently
hashed SHA256
`9773471b01a79776bff8b180652b0914fbef002f29afd14050d88bc3ed96d0b9`, from commit
`84ecbb54b9110a7c6b03418b162c538462e1031d`. Its paired `info.json` hashes to
`0c452a15b4e787cc95790f8108ab9b83171f2e5851ce3b999aee4ab86782a05a`.

I independently decompiled both complete R2/R3 assemblies. The full output is
identical after precisely substituting the `Observe` boolean parameter/local
references and JSON label `legacy` with `baseBankReuse`. `UnitPlacement` and
`UnitSprites` decompile identically without substitutions. The selector, exact
identity/native delay reader, both callers, entry/lifecycle and other gameplay
code therefore have no observed R2/R3 change. G5's misleading label is corrected;
the boolean still proves base-bank object reuse, not historical-art provenance
or final camera output.

The exact R3 receipts pass compiled scope (887 preserved methods/two callers),
31,245 selector calls with zero failures, 24 actual-SE reader fixture checks,
and whole-stack ABI (26 targets, zero broken/errors, five pre-existing warnings).
I inspected the actual scope-negative receipt and test script: deliberately
corrupted Sentinel body, identity metadata, reader and dependency copies were
all rejected by the real compiled gate. These results retain the fixture/live
boundaries described above; they do not execute the game or later rendering
hooks. Build metadata still says installation is pending.

**The conditional narrow gait-only QA verdict applies to this exact R3 binary.**
No new blocker was found. All guarded-install/readback conditions and the open
art/ammunition/full-unit acceptance limits above still apply. Only this owned
review report was updated; no live install or game/desktop action was performed.
