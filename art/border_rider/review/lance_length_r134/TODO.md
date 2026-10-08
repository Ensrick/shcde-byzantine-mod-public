# Border Rider delivery checklist — 2026-10-08

This supplements the unit's `ANIMATION_CHECKLIST.md` and the U-BOR items in
`PROJECT_WORK_ITEMS.json`. It does not replace historical approvals or close
issues on the strength of previews. The latest author requirement supersedes
earlier transition notes: **instant equipment swaps; no swap animation needed**.
The same gameplay contract is intended for the later Mameluk.

| Work | Current state / next verification |
| --- | --- |
| Spear + shield riding, bow cased | R133 shown motion 3D-APPROVED (2026-10-08); R134 longer-lance geometry PROPOSED. No export/install. |
| Slower riding playback | Check the native carrier's slower-speed cadence. It has no independent walk/jog art block; do not invent a missing native slot or label retimed galloping as a new walk. |
| Spear-ready stationary rest/selected presentation | Still open. Preserve approved bow-rest and selected sources, fit spear/shield/cased bow for their melee equipment state. |
| Bow-in-hand states | Approved standing/moving eight relative aims retained. R131 matching empty saddle case approved on the shown forward standing action; propagate to remaining applicable poses/actions without changing grips. |
| Low/medium/high lance attacks | Shown R130 one-second motions approved. Final attack pairing, native hit phases, recovery and rendering routes remain open. |
| Victory and both deaths | Source approvals retained. Final current equipment/variants/cape/shadows, corpse layering and blood/grounded props must remain correct in export. |
| Cape and shield completeness | R133 loop reviewed separately. Preserve accepted fits on remaining actions; resolve any outstanding aim/cloth verdicts instead of repeating accepted animations. |
| Directional sprite export | Eight horse facings × eight relative bow aims in both standing/moving banks, independent gait/shot clocks, native upper/lower layers and pivots. All ordinary states need every supported facing. |
| Variants | Six approved horse coats, Sentinel shield patterns, independent non-repeating pools, persistent selections. Validate team masks, shadow and representative combinations in the final bank. |
| Automatic hybrid gameplay | Shared Border Rider/Mameluk prototype exists with headless checks; default-off and uninstalled. Verify native paths/orders/presentation and exact private identities before activation. |
| Explicit attack | Reachable troop or structure: pursue with lance visibly out and bow cased. Inaccessible/wall target: shoot. No manual toggle or equipment animation delay. |
| Autonomous engagement | Defensive/aggressive may acquire reachable nearby targets and move into melee with appropriate leash. Hold-ground must not start a chase. Ordinary travel allows passive shooting until the valid melee-threat condition takes priority. |
| Order lifecycle | Preserve and resume interrupted travel/defensive post, obey fresh orders, handle blocked routes, target death/loss, stance changes, ownership and save/load without state leakage. |
| Native animation events | Align projectile release and melee hit events with production native timing. Verify slower movement and instantaneous state changes during continuous gameplay. |
| Audio | Correct native voice bank and mounted/bow/spear effects, including nonlethal spear hits. Validate actual playback and any pending voice-slot replacements in-game. |
| Stats/economy | Effective private-unit configs and requested speed/combat/cost balance remain component QA. This art change does not alter balance or settle horse-supply choices. |
| Delivery and acceptance | Commit approved final inputs, export complete banks, protect stock Horse Archers and other troops, install with rollback, then author editor/recruitment/skirmish/save/load QA. |

Mounted ladder/digging and independent high/low bow-shot carrier blocks are not
missing animations in the audited Horse Archer carrier. Separate selected and
victory presentation require explicit custom routing. The melee high/medium/low
targets are authored source choices whose actual selection still needs routing.

U-BOR-01 through U-BOR-10 remain the project tracking records. R133 advances a
scoped locomotion/equipment source tasks; it does not mark the Border Rider or
Mameluk game-ready.

R134 adds the same +36cm tipward shaft extension to fifteen current source copies.
The author must review the new length; all final native facings/layers/variants
remain part of the final export gate. Original motion and source files are frozen.
