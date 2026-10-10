# Hurt-only sound quarantine — 2026-10-09
**Bow-only exception reopened2026-10-09:** author: "Ok, get the bow sound working".
[The scoped bow release](../bow-reactivation/README.md) restores only BowShots.dat
and BowCustomRotation. All other quarantine instructions below remain current.
The original receipts remain history; the bow receipt records the later state.


The author corrected the scope: “I thought I asked for all removed from the game
till we figure things out”, then “Only the hurt cries for melee and projectiles
in”. All mod non-dialogue audio changes are withdrawn except the installed 10%
nonfatal melee/projectile hurt filters. Troop dialogue remains installed.
Stock game sound requests retain their native behavior. Future sound work needs
the author's explicit reopening; OPEN issues are not permission to reactivate it.

This supersedes earlier bow, shield, spear, armor, weapon-variant and custom UI
sound activation instructions. The 24-item issue inventory and prior receipts
remain historical evidence. No issue is closed by this removal.

## Scope and empirically checked production paths

| Path | Removal / protected behavior |
|---|---|
| CombatAudio | Set bow rotation false and sword custom percent 0; archive both SFX packs. `NativeSfxSwapRoute.Install` exits at `HasWork=false`, so no swap hook attaches. Its DLL and both 10% hurt paths remain byte-identical. |
| Preview spear / Hoplite kill mix | Archive `SpearImpacts.dat`. The installed constructor reads the pack before constructing the kill route; the guarded optional startup catches the missing file and leaves the instance null. Neither impact subscription nor kill detour can install. Preview DLL, art, gameplay and voices remain unchanged. |
| Vanguard / Varangian armor | Archive `ArmorOrders.dat`. Installed `UnitsPlugin` checks `File.Exists(pack)` before constructing the audio runtime. Therefore no order detours, native clank suppression, custom queue or playback occur. |
| Sentinel axe kill substitution | Replace audio-only `SentinelGameplay.OnMelee` with return and correct its startup diagnostic. Preserve its update hook, movement, visuals, combat and all other compiled methods. |
| Vanguard pitch sound | Remove only the positional sound invocation, consuming exactly its arguments/instance from the evaluation stack. Preserve pitch removal, movement, timing and interruption handling. |
| Custom troop / ruins page cues | Redirect the three calls to the inspected native animation half, preserving `scrollPosition` and Swish1/Swish2 storyboards while omitting only UI sound103. Game assemblies and stock/native UI paths remain unchanged. |
| Recruitment / rally custom SFX | Actual installed SDK and Garrison have no explicit sound API calls for these cues, unlike newer sibling source snippets. No SDK rewrite or speculative removal is made. Native purchase/mapper behavior remains native. |
| Fire Siphoner / other planned cues | Withdrawn producer remains absent; missing/unimplemented recordings and routes remain deferred. |

The two edited assemblies are our own code. The committed recipe transforms
the exact installed baseline instead of rebuilding unrelated dirty/shared source.
The corrected quiet-animation versions are Units0.1.60.2 / Garrison0.5.5.2.
Six existing methods change, plus one private animation helper in each module;
1,101 other methods and 228 type layouts, resources and dependencies are preserved.
The sources of truth for this temporary removal are the pinned recipes/tool and
the installation receipt, not an uncommitted sibling source build.

The initial0.1.60.1/0.5.5.1 removal also removed the menu slide animation.
Inspection of the actual managed method found the coupled behavior before final
handoff. `build_quiet_ui.py` builds the source helper from a committed export,
inlines it into our two assemblies and validates the private **named** Int32
`HUD_Main.scrollPosition` contract against the pinned actual managed game DLL.
No game assembly is modified.32 actual-helper transition cases compare against
the inspected native logic; HUD/Noesis output is modeled, not live acceptance.
The correction is installed from ff3cefd2fbc71ee4a5cf9b24dcd6a1b5501f4619 at
2026-10-09T21:16:26-05:00 and preserves all other quarantine inputs. The current
seven-file state and original rollback backups are recorded in
`../SOUND_QUARANTINE_CURRENT_2026-10-09.json`; the initial receipt remains history.

## Build, install and rollback

Run `transaction.py build --game <game> --source-ref <commit> --baseline <captured>
--out <fresh stage>`, then `transaction.py install --game <game> --plan <plan.json>
--receipt <receipt.json> --dry-run`. Installation without `--dry-run` requires
the game closed, no other installer, committed tools, fresh official dependency
currency, candidate and whole-install ABI checks and the shared install lock.
All seven before hashes are rechecked under the lock. Other plugin/config files
and all eight voice banks are hash-protected. Four SFX banks are moved outside
plugin scanning, never deleted. Every upgrade/config also has a verified backup.

`transaction.py rollback --game <game> --receipt <receipt.json> --dry-run` verifies
the current/backup hashes without restoring anything. Actual rollback reenables
the withdrawn effects and requires explicit author direction. The current
receipt covers all seven original inputs, including the final two DLL versions.
Its seven-file rollback dry-run and the separate quiet-UI two-file rollback
dry-run pass; no rollback was performed.

Every later install must preserve this quarantine: do not restore the four
archived packs, set bow/shield percentages back on, undo the six compiled removals,
or introduce new sound producers. Shared unit/building rebuilds must carry these
removals forward and update their scope/receipt before deployment.

## Verification and limits

`QuarantineTool` checks all type/method signatures and layouts, dependencies,
resources and unrelated instruction bodies, then checks the complete allowed IL
delta. Per-assembly negative controls reject the old baseline, unrelated-method,
edited-method, field-layout and version corruption. `test_transaction.py` runs
the real file transaction in disposable fixtures, with only process, currency,
ABI and artifact-check boundaries stubbed; it checks rollback after a failed
write, running-game refusal, config preservation and traversal refusal.

No game launch, input, focus, playback or new native hook is involved. Existing
native hook/layout guards remain untouched. This is a single-agent technical
self-review, not an independent review. Next-start author listening remains
pending; compiled/file absence and ABI checks do not establish audible acceptance.
