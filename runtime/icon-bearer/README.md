# Icon Bearer movement and attacks

The author's 2026-10-07 correction is the contract: Crossbowman speed and walking
by default; reserve the sprint for an editor setting a faster speed; remove
inherited Healer behavior so he can attack. State: INSTALLED0.1.0 from
`c7baa4980d` at 2026-10-07 14:04; in-game acceptance remains the author's check.

This separate add-on preserves the installed `ByzantineUnits` DLL, saves, voices,
armor/support aura and existing art. It reads exact identities from that owner's
`UnitPlacement.TryReadTag` and reads its loaded sprites. Only the key
`byzantine:icon_bearer`, a matching live global ID and carrier 79 qualify. A
recycled slot, stock Healer, dead unit, incomplete art, incompatible DLL or
multiplayer session retains native behavior. No table of shared carrier stats
or graphics is rewritten.

## Native route

Pinned CrusaderDE.dll SHA-256:
`FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2`.
The load-time code hashes and every used named unit-field offset are checked.
An existing inline detour at the Healer entry makes this add-on refuse to attach.

- Healer update `174100` dispatches to Swordsman update `1483F0` for qualifying
  units. Native engine active-unit global is `9302C4`; no carrier-ID spoofing.
- Spawn initializer `19A240` copies shared table `32B960` to unit offset `2CC`.
  Stock Healer value is 0; Swordsman is 1. Common targeting `195170` requires
  that flag. Set it to 1 only on the exact unit, remembering its original value
  for detach, identity loss and native death. The first update enables targeting
  for the next common engine pass.
- Healing state 7 and carrier alert state 2 return to fighter idle, without a
  patient scan or direct healing. Native fighter states 106/107 handle troop
  and building attacks. Native death states 108–116 keep the Healer handler,
  which selects the already-approved Icon Bearer death banks correctly.
- Existing roster balance supplies the exact Icon Bearer's sword damage and
  defenses. This add-on does not rebalance those values. Native common melee
  damage still runs independently of the visual attack sequence.
- Speed tiers run from 0 (fast) to 6 (slow). Carrier's stock tier is 1;
  Crossbowman's stock tier is 2. Native-baseline resets become Crossbowman pace,
  and the roster's existing one-tier carrier speed offset is preserved. Faster
  type-editor changes to the carrier remain relative to that baseline. Other
  per-unit speed overrides are retained when they differ from the native base.
  Selecting sprint uses effective tier < live Crossbowman tier. A per-unit
  edit equal to the carrier baseline cannot be distinguished from a native
  reset; use the type editor or an override of the final movement tier.

## Approved art and reproducible export

The accepted scenes, meshes, materials, grips and cloth caches are read-only.
The new `unit_icon_bearer_attacks.py` inherits the final-scene renderer. It
samples R94 source frames 85–157 and R85W frames 61–205 at 64 phases, with
eight frozen-mesh facings each. It preserves the R96 material albedo and full
strength team mask; no painted sprite recoloring or new AI art.

Private atlas `IconBearerAttacks/body_bedouin_healer`: thrust slots 0–511,
cut slots 512–1023. Native cut delay 12 and thrust delay 6 approximately match
the approved 4.8 s and 2.4 s actions. Native variant change/counter wrap resets
the visual clock. Native renderer tint, positioning, sorting, fading and
chopped-feet material selection remain intact.

Use headless Blender with the repository runner, setting
`ICON_BEARER_ATTACK=thrust` or `cut`, one process per bank:

```powershell
& art/varangian/gear/run_blender.ps1 -Script runtime/preview/tools/render_identity_sprites.py `
  -Tag icon_bearer_attack_thrust -TimeoutSec 2400 -ScriptArgs `
  '--unit','icon_bearer_attacks','--out',"$PWD/runtime/preview/out/icon_bearer_attacks",`
  '--blocks','thrust','--samples','8','--resume'
& runtime/icon-bearer/build_attacks.ps1
```

The approved source junction and corresponding `blendcache_*` folders must
exist as described in `art/icon_bearer/CODEX_HANDOFF_2026-10-07.md`. Never move a
scene without its caches. Source and gear provenance remain in the generated
`sources.json`; the third-party sword retains its recorded license.

## Install and test

Commit the add-on inputs, then run `install.ps1 -GamePath <Steam game folder>`.
It builds and runs native checks from `git archive`, verifies 1024 private
frames and all file hashes, checks the installed owner ABI, and refuses a
running game. Only its own plugin folder is installed; the receipt records all
files, source commit, provenance hashes and backup. `rollback.ps1` moves this
folder aside and restores a previous version if one existed. No game launch.

The isolated console harness loads the actual native DLL in a separate process.
It uses test doubles for Unity/API/identity hosting and stubs map queries,
facing/bookkeeping and final damage during the acquisition fixture. Native
target acquisition, attack-state entry, both fighter sequences, Healer
trampoline, fingerprints and inline detour removal execute real code. It does
not assert live mouse orders, damage balance or Unity rendering.

Author's live checks:

1. Place/recruit an Icon Bearer next to a Crossbowman. Move both over level
   ground: comparable pace, Icon Bearer walks; check several directions.
2. Attack an enemy troop and building. Verify thrust/cut, facing, recovery and
   actual damage. He should no longer approach friends to perform healing.
3. Optional: set a faster speed through the editor and check the sprint; return
   to Crossbowman tier and check walking. Stock Bedouin Healer must still heal.
4. Check idle/deaths, aura and save/load remain as before. Report acceptance
   against I-05 and I-06; do not infer it from compilation or the offline tests.
