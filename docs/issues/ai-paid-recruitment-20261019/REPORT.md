# L-03 paid AI recruitment contract audit

Read-only source audit, 2026-10-19. L-03 remains open. No canonical source,
installation, build, test or target DLL execution changed in this audit.

The [existing planner](../../../runtime/ai/src/AiPlanning.cs#L84) already carries
owner, exact Garrison global ID and quote revision. Its 110 historical checks
cover synthetic planning. It requires acknowledged paid AI recruitment at
line 171; it does not dispatch or journal purchases. A second planner is not
needed.

The reviewed source has these concrete limits:

- [SDK CreateSession](../../../runtime/sdk/src/Api/GameRecruitmentAPI.cs#L110)
  receives predicates and a void reservation callback. `ValidOrigin` at line 198
  requires the local player. Public request methods at lines 207 and 225 accept
  building, offer and count, without explicit owner, order ID or quote revision.
- [Garrison OfferReady](../../../../stronghold-static-preview/src/GarrisonRecruitment.cs#L114)
  separately checks Medium stock for the local player. The public provider API
  registers readiness, not AI purchases. Medium's underlying stock/debit API
  already takes an owner.
- The [native delegate](../../../runtime/sdk/src/Api/GameRecruitmentAPI.cs#L69)
  already has `playerId`; query and purchase forward a captured building owner
  at lines 222 and 270. This does not prove native AI behavior, but supplies no
  reason to invent a new detour solely for owner selection.
- [Execute](../../../runtime/sdk/src/Api/GameRecruitmentAPI.cs#L255) checks native
  identity, payment and horse link, records origin, catches the void reservation
  callback's exception and returns success (lines 288–294). `RequestRecruitment`
  means queued; it is not an exact-unit commit. There is no public idempotent
  order/outcome lookup in this source API.
- [Garrison OnReserved](../../../../stronghold-static-preview/src/GarrisonRecruitment.cs#L133)
  debits Medium and broadcasts another void event. [Units.Handle](../../../runtime/units/src/GarrisonReceiptBridge.cs#L137)
  catches rejected exact tagging. Its result does not acknowledge the purchase
  transaction. The native peasant reservation still converts later.

These are source findings, not newly verified installed behavior. The sibling
[0.5.5 project](../../../../stronghold-static-preview/StrongholdStaticPreview.csproj#L14)
references fork-era `SHCDESE`; its source uses `SHCDESE.API`, with no current
`ByzantineSdk` reference or alias. The [port record](../../../runtime/sdk/PORTING.md#L57)
describes binary rebinding and requires the next source build to reference
`ByzantineSdk`. This sibling source is not proof of installed Garrison 0.5.5.3
behavior. The SDK C# alone likewise does not establish installed ED3B4AF6 public
metadata or native SE 577f9aab execution. Join their existing exact provenance
before treating a source correction as a current runtime correction.

The [recorded original Garrison input set has now been recovered](../garrison-source-recovery-20261019/REPORT.md): 27/27 hashes match the existing backup, including all 19 production C# files and the project. The original Sentinel 60+bow bill is explained by the later committed R78 change to 20+bow+leather. Missing original source is therefore not the current obstacle; a complete current C# port/rebuild is still unqualified.

The next step is an owner-controlled port of that recovered baseline plus its
recorded API, offer, quiet-UI and diagnostic deltas, followed by an extension of
the existing recruitment session with explicit validated
owner/origin, owner-specific effective quote and readiness, caller order ID,
and typed exact-provider acknowledgement plus queryable outcome. Repeated
orders must return the same outcome without another payment or variant draw.
Keep the human route and native carrier tables isolated.

Define recovery before unattended AI purchases. The reviewed API exposes no
native reservation abort/refund. [Scratch cost restoration](../../../runtime/sdk/src/Api/NativeRecruitmentCosts.cs#L15)
is not payment rollback. Returning gold alone cannot restore equipment,
peasant reservation, horse link and exact identity/variant state. Actual native
payment, conversion and recovery remain separate from managed state checks.

After the owner supplies the source contract, offline checks can exercise its
actual queue, owner/quote revalidation, duplicate orders, acknowledgements and
map cancellation. Native AI groups, castle/AIV packages, logistics and author
acceptance remain separate L-03 requirements.

[OWNERS.md](../../../OWNERS.md#L46) records the author's Garrison/building assignment to Claude; the [SDK plugin row](../../../OWNERS.md#L55) remains DRAFT, and [the AI row](../../../OWNERS.md#L30) records an unresolved scope ruling. This audit changes neither ownership nor acceptance. Other AI work is not declared blocked by this recruitment endpoint.
