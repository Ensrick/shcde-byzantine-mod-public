# Livestock policy prototype

This isolated C# model encodes the owner's 2026-10-11 animal priorities,
Butcher cow toggle, Rawhide-only Tanner mode while a Butcher exists, candidate
twofold leather yield and Meat-then-Rawhide delivery for Hunters. It is **not**
loaded by the game, does not change native workers, and does not prove a unique
carcass hook or atomic game-stock transaction. See
`../../docs/design/LIVESTOCK_ECONOMY.md` for the full contract and open native
integration gates.

Run `dotnet run --project runtime/livestock/checks/LivestockChecks.csproj` from
the repo root. All yields other than direct cow = three suits are provisional.
