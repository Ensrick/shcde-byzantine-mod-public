# Medium armor — current scope, 2026-10-03



**0.2.4 (2026-10-04):** Medium consumption is connected to Garrison 0.5.4 and
Units 0.1.43 using the same saved Armory stock as production/trading. Icon Bearer
uses sword + Medium; Cataphract uses mace + Medium + horse. Vanguard remains
sword + gold. Native failure/shortage consumes no Medium; every bulk purchase
rechecks stock. Artwork and save format are unchanged. Offline integration
passes; live author acceptance remains pending. See `medium_recruitment_installed.json`.

**Prior 0.2.3:** Medium's trade image is cropped and fitted to native market icon
bounds, retaining native margins. Leather and Medium now occupy separate Armory
display piles: Leather keeps native artwork, Medium alone gets lamellar. Other
goods retain their art. All prior GUI/world images remain unchanged; one market
crop is added. Offline checks pass; live visual review is pending. See the
install receipt for deployment and [Adding goods](ADDING_GOODS.md) for the
repeatable procedure and native identity constraints.

**Prior 0.2.2:** actual native trade screen; original gold/typography/navigation/back

controls; independent availability before a market is built; five-unit trades

(Shift 25), native success audio, stronger Heavy production checked image.

Medium is inserted between Leather and Heavy in manual trade navigation.

The former overlay and its extra title are removed. Manual singleplayer scope;

Medium auto-trade and multiplayer remain unimplemented. Production/carry/racks

and the observed base-two-plus-bonus yield are unchanged. See

[Adding goods](ADDING_GOODS.md) and [runtime detail](ARMORER_NATIVE_UI.md).

Offline checks pass; live UI/audio author review is pending. The install receipt

is the deployment authority. The earlier scope below is historical.



## Prior 0.2.1 scope





**Latest installed fix:** 0.2.1 was installed after the other worker

closed the game; all 30 file hashes verified. It separates Medium market availability from Heavy's native

flag, softens selection highlighting, includes the full Medium carry walk and

adds Medium stock to the native Armory rack display. The observed three-suit

batch is the existing base-two production plus native bonus, left unchanged.

All 3,208 offline checks pass; new runtime behavior still needs live validation.



**Latest runtime update:** `ByzantineArmorerUI` 0.2.0 now installs separate Medium

production batches, physical Armory allocations/shared capacity and native

manual market controls. See [current runtime evidence](ARMORER_NATIVE_UI.md).

The UI-only and unimplemented statements below describe earlier checkpoints.

Current provisional settings are two suits/iron, native forging time, buy/sell

30/15; they are configurable and are not recorded as author-approved balance.

The approved and installed GUI R10 camera uses a normal 50mm lens (39.598-degree

FOV), 30-degree turn, low 6-degree elevation and restored symmetric shoulders.

Actual native empty raised/selected buttons replace the prior approximate

parchment treatment; production normal/hover are identical. Live gameplay QA

remains pending. The original R3 checkpoint and world-art approvals are preserved.



Author: "I forked this chat so we could switch gears and work on the Armory new

armor, the Medium armor we'll be using for Scale Mail and Lamellar."



Use **Medium armor** as the player-facing name for one new armor good covering

scale mail and lamellar. Existing `Lamellar` paths and prototype identifiers

are historical implementation names, not a second stock item. Do not rewrite

the existing ledger save format merely to change its display name.



Latest confirmed consumers in DESIGN.md: Cataphract (mace + medium + native

horse), Icon Bearer (sword + medium). Vanguard retains its confirmed sword

requirement; a medium requirement is still a proposal. Hoplite keeps spear and

leather. Varangian remains gold only.



Production duration/yield and market prices remain under author review.

The current balance proposal is one iron -> two suits in 1.5 heavy forging

cycles, buy/sell 30/15 per piece. Those figures are not approved defaults.

The older prototype converts one completed native heavy deposit to two virtual

suits; it does not currently implement the proposed longer production time.



## Latest art direction and completed extraction



**Current approval update:** carry R3 static appearance, all 16 rack R4 stock

appearances and the GUI R10 normal 50mm torso with matching shoulders are approved.

The selected GUI sources are `art/medium_armor/gui/r10/` (see its hash manifest).

The prior R3 manifest at `art/medium_armor/gui/manifest.json` is preserved.

Do not use the rejected procedural icon or superseded GUI R1/R2. Full carry

animation assembly and live integration remain unfinished. Earlier extraction

notes below describe their original checkpoint; current status is tracked in

`art/medium_armor/approval_status.json`.



The author rejected the procedural candidate and requested **only the original

Viking lamellar chest used by the Varangian**. The chest-only steel candidate,

all 1,184 native Armorer/workshop color sprites, and 256 matching finished-armor

carry masks are now prepared locally. See [art review](../../art/medium_armor/README.md).

The chest is not yet composited onto the worker, approved or installed.



The author's next visual decision is to **override the leather armor look in

the Armory**. Native rack sprites `anim_goods 129`â€“`144` are now extracted and

previewed with the worker's shield-carry walk and workshop source sequence.

Use that existing rack as the storage-art target; a ninth visible rack is no

longer the selected art direction. Resource accounting remains a separate task.



The [in-depth study](MEDIUM_ARMOR_RESEARCH_2026-10-02.md) supersedes the earlier

deposit-only implementation assumption: native output exists inside the

workshop before pickup, carried quantities can receive bonuses, and native

Armory capacity sums all stored goods. A live implementation needs batch,

workshop, carry and per-storage-record accounting and shared capacity checks.



## Recovered state



- `art/lamellar/candidate/normal.png` and `hover.png`: uninstalled transparent

  100x100 icon candidates, with 50x50 display proofs. Procedural lamellar

  garment; source/rights in that folder's README. Rejected for this task by

  the latest author correction; preserved only as history.

- `LamellarLedger.cs`: offline per-player inventory, Armorer mode/identity,

  transaction receipts, trades, recruitment reservations and persistence.

  Fresh baseline run on 2026-10-02: all 97 assertions passed. This is not a

  live resource or UI.

- `LAMELLAR_ROUTE.md` and `DEPOSIT_HOOK_AUDIT.md`: architecture and native

  deposit research. Ordinary heavy armor must retain its native behavior.

- Current extender Armorer drop-off callback occurs after the native add;

  generic goodsyard event lacks the producing worker. Safe live conversion

  needs a verified worker/workshop/destination transaction boundary.

- Native goods arrays are fixed; no fabricated enum value may be passed into

  native goods APIs. A virtual resource needs its own UI, trade and saved

  inventory integration, plus Garrison and AI consumers.



## Next implementation dependency



The native Armorer Heavy/Medium selector is now installed in the separate

`ByzantineArmorerUI` 0.1.0 plugin; deployment receipt: `armorer_ui_installed.json`.

It uses real Noesis radio controls and saves the requested choice per workshop.

Medium output is explicitly unavailable; choosing it does not convert Heavy.

See `ARMORER_NATIVE_UI.md`. This fixes the missing controls, not the production

transaction dependencies below. Live in-game UI QA remains pending.



Resolve the exact-worker production, pickup and deposit boundaries before

crediting live Medium armor. Preserve output identity across mode changes;

account for bonus yield and occupied Armory space for both native and Medium

deliveries. Extend the ledger beyond its current per-player deposit prototype.

The 97-check baseline covers the old offline contract, not these additions.

UI/art can be reviewed independently. No game process was launched.

