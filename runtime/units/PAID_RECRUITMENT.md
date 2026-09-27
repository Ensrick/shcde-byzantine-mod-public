# Six-unit Imperial Garrison receipt bridge

`ByzantineUnits` 0.1.10 connects its six keys (Vanguard, Sentinel, Fire
Siphoner, Cataphract, Icon Bearer and Varangian) to the separate
`StrongholdStaticPreview` Imperial Garrison purchase route. The other two keys,
Hoplite and Border Rider, belong to `ByzantinePreview` and are not registered
by this assembly. The Map Editor's native troop tools still work when the
structures add-on is absent.

The bridge checks the structure assembly's public `NativePurchaseReserved`
receipt signature and `GarrisonRecruitmentProviderApi.TryRegister` /
`Unregister` signatures by reflection. It subscribes to the receipt event
before registering providers. Each provider's readiness callback is false
until the exact-ID save route and that unit's verified art are installed;
Varangian requires all three loadout atlases. The Garrison must call readiness
before both native affordability query and each payment. It may never spend
resources for an absent provider. These prerequisites are enforced by the
building add-on; the consumer cannot undo a paid native purchase.

On a verified paid receipt the bridge checks the key, carrier, gold
nonnegativity, exact goods counts, horse flag and all live IDs before tagging.
`UnitPlacement.TryTagPaidReservation` checks the live Stone Barracks ID/global
ID, player, alive reservation ID/global ID, transformation target and, for a
Cataphract, the linked stable horse. Only then does it add the global ID to
the existing `ByzantineUnits.Identities` save handler. Ordinary native
Barracks/Bedouin purchases have no Garrison receipt and retain native art.

Varangian Garrison purchases use a separately saved three-card bag per player:
one random loadout, then the other two in random order, then reshuffle.
Only a successfully tagged paid receipt advances the bag. Editor buttons
choose their named loadout directly. The bag has its own
`ByzantineUnits.VarangianRecruitmentOrder` save key and rejects malformed
payloads without importing partial state.

This is **identity/recruitment wiring**, not implementation of the proposed
unit statistics in `../BYZANTINE_BALANCE_CANDIDATE.md`. The exact-ID health,
damage, speed, resistances, abilities and final prices still need a separate
runtime and in-game QA. The separate building add-on's native purchase
fingerprint and provider gates must be verified with this same build; neither
an offline compile nor a receipt test proves live recruitment.

Offline checks:

```powershell
dotnet build runtime/units/ByzantineUnits.csproj -c Release --no-restore
dotnet run --project runtime/units/receipt-checks/ReceiptChecks.csproj -c Release
```

In-game QA on a disposable map: all eight Garrison buttons in author order;
no charge when a provider/art is unavailable; single and bulk purchase for
each available key; ordinary Barracks and Bedouin controls unchanged; exact
new art after transformation; Varangian three-loadout cycle; save/load before
and after a Varangian purchase; wounded unit identity persistence; and
deleting/replacing a unit slot without transferring its Byzantine identity.
