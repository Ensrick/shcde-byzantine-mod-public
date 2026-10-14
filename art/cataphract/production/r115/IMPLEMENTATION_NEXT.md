# Approved Cataphract: concrete next implementation work

The author's2026-10-14 verdict approves the shown R114 corrections and asks to
proceed toward in-game. Approval commit99f700f30e; production-input checkpoint
61adcae579. Inputs and retained approvals are in inputs.json. Do not reopen
approved armor colors or generate another gilded motion preview.

## Current artifacts

The fourteen actual native source scenes are hash-pinned and read-only audited.
They cover both gaits, two lance attacks, the mace attack, two weapon cheers,
ordinary/arrow deaths for both weapons, gentle rest, rare head-shake rest and
upright-lance walking. Source hand coordinates agree on all fourteen. Individual
fitting/appearance authority differs by action; source list alone is not blanket
equipment clearance. The approved current rest is the R114 native actor with the
four actual forearm-support **CURVE** objects, not just its37 visible meshes.

The R115 rest renderer exports that approved actor at all eight native facings,
72 samples at20fps over3.6 seconds, with an endpoint144 closure check. Native
evaluated meshes retain UVs, material slots and original deforming geometry before
the facing turn. No live hierarchy rotation. No new pose or finger edit. Beauty,
3D-authored transparent team mask and projected shadow are separate validated
outputs. Finished frame numbers are **relative to the action**, not native Knight
slots; never copy this action over walk slots or install it as the whole unit.

probe_fit_transfer.py verifies topology/UV/material indices, selected actual skin
weights, actual rest-bone matrices and original/fitted coordinate states before
transferring the approved left/right cuff patches. A failed compatibility result
must stop that transfer. Original right wrist visibility must also be retained.
Death equipment retains its approved independent release/ground motion; do not
replace that with a permanently bone-parented rest mount.

## Runtime gaps to implement in our assemblies

1. **Appearance state.** Current CataphractVariantState.cs stores four coats,
   weapon and Steel/Gold finish; its enum named Lamellar is a finish, not an armor
   style. Add separate shield and lamellar/scale style and the approved six-coat
   pool. Preserve exact unit identities and existing save compatibility. Each
   pool exhausts before refill; fresh weighted finish bags are six steel/one gold.
   Maintain joint coat/weapon/gold quotas as well. With six coats the old56-cycle
   becomes84 with12 gold, one for each coat/weapon pair. A flat23-shield bag gives
   each design once per23, not equal one-third frequency for9/7/7 shield shapes.
2. **Current-owner materials.** Apply R114 materials.py in3D during export.
   Black alone has0.43 linear team depth; other seven native team settings remain.
   Yellow alone changes fourteen fixed gold-art designs to white, preserving
   other fixed detail. Choose these banks from the unit's current owner color,
   including owner changes. They are not recruitment cosmetics or a global
   palette change. Team indices Yellow4/Black6. Fixed gold paint is independent
   of the armor's one-in-seven gilding. Blue star remains blue.
3. **Complete source cadence.** Do not fit128 source gait frames into one native
   sixteen-phase movement pass. The actor has four identical32-phase gaits with
   a longer128-phase cape/plume loop. Preserve all four windows and advance the
   secondary window on a real native gait wrap, with state/global-ID reset and
   pause/reverse/repaint tests. Primary and x sample rows stay phase-major.
   Complete rest/cheer/combat/death banks need their own simulation-tick mapping
   and recovery/corpse tests; do not speed them up merely to fit old native tables.
   Preserve native combat stats, damage, sounds and ordinary units. Existing
   CataphractWeaponSlots already removes dependence on unit-index parity.
4. **Bounded resources.** installed_art_audit.json measures the actual installed
   page dimensions and hashes. One current bank is352MiB of RGBA color/mask data.
   Eagerly loading the full appearance product is not viable. First implement
   bounded action/variant loading or verify a source-faithful shared component
   export/composition route. Component masks must be authored on the3D surfaces,
   with actual all-angle reference/composite pixel and occlusion review; a
   manually painted sprite mask is not an acceptable shortcut. Do not assume
   independent body/horse/shield layers preserve lighting/alpha without testing.
5. **Activation evidence.** Emit bounded BZSTAT exact-identity/profile/first-draw,
   chosen appearance/bank/source phase, owner changes, readback and fallback/error
   counters. An atlas hash or “loaded” line alone does not prove current art is
   shown. Verify ordinary Knights remain native and that death/cursor/selection,
   unit recycling, save/load and competing hooks retain their intended behavior.

## Production and install sequence

Finish source-compatible fitting on every actual action; preserve failed inputs
before any repair. Validate complete native equipped actions and current cloth,
then render the remaining approved actions with the same source-snapshot path.
Validate all requested slots/facings, mask alpha/team/shadow, stable pivots, native
timing and complete death holds. Do not promote the old R96/R98 diagnostic pilots.

Use the actual shared installed baseline and our committed-source build/patch
recipe. Retain the audio quarantine/bow-only exception and other chats' compiled
changes. No broad rebuild from the dirty checkout, private Script Extender fork,
third-party binary alteration or implicit dependency swap. Recheck official
currency, compatibility and the install journal. Hold the install lock, require
game closed, back up the exact owned replacement files and preserve rollback.
Run complete AbiCheck after any game write and fix/roll back any BROKEN result.

Report **INSTALLED** only after the committed complete package is actually in the
game with a receipt. The author then tests editor placement, recruitment, all
facings, gentle/rare idle, walk/canter, both weapons, death/arrow/blood, team colors,
all appearance pools and save/load. Author live acceptance is a separate stage.
Never launch a visible game or touch the desktop to obtain that verdict.
