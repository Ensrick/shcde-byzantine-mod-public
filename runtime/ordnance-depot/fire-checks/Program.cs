using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantineOrdnance;

if (args.Length != 3) throw new ArgumentException("candidate Units DLL, game folder, receipt");
string game = Path.GetFullPath(args[1]);
AssemblyLoadContext.Default.Resolving += (context, name) => {
    foreach (string folder in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed", "BepInEx/plugins/ByzantineSdk" }) {
        string path = Path.Combine(game, folder, name.Name + ".dll"); if (File.Exists(path)) return context.LoadFromAssemblyPath(path);
    } return null;
};
var scenarios = new List<object>(); string failure = null;
void Check(bool value, string name) { scenarios.Add(new { name, passed = value }); if (!value) throw new Exception(name); Console.WriteLine("PASS " + name); }
try { Run(); } catch (Exception e) { failure = e.ToString(); Environment.ExitCode = 1; Console.Error.WriteLine(failure); }
File.WriteAllText(args[2], JsonSerializer.Serialize(new { passed = failure == null, failure, scenarios,
    candidateSha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(args[0]))),
    boundaries = "Actual production FireCombat/Range constructors, actual registered SE projectile wrapper and SupplyApi, private mapped native image with explicitly stubbed leaf callees. Core supply adapter callbacks substitute for OrdnanceRuntime identity/refill/payment/UI. Cadence completion is cleared by harness. No game process, paid native refill, live UI or whole depot lifecycle acceptance."
}, new JsonSerializerOptions { WriteIndented = true }) + "\n");
unsafe void Run()
{
    using var fixture = new StartupFixture(game, args[0]);
    CooldownContract.Require(fixture.ImageBase, fixture.Image);
    Check(true, "actual_cooldown_field_type_offset_and_native_body_contract");
    byte[] changed = (byte[])fixture.Image.Clone(); changed[0x178350] ^= 1;
    bool refused = false; try { CooldownContract.Require(fixture.ImageBase, changed); } catch (InvalidOperationException) { refused = true; }
    Check(refused, "changed_native_cooldown_body_refused");
    var host = fixture.Candidate.GetType("ByzantineUnits.UnitsPlugin", true).GetField("placement", BindingFlags.Static | BindingFlags.NonPublic);
    object previous = host.GetValue(null); host.SetValue(null, fixture.Placement);
    try
    {
        var identity = new SupplyIdentityBridge();
        fixture.Spawn(8, 1008); fixture.Unit(8)->r_CurrentHealth = 100;
        Check(identity.Read(8, out var exact, out _) && exact.Global == 1008 && exact.Kind == SupplyKind.Fuel, "actual_legacy_tag_contract_exact_siphoner");
        fixture.Spawn(9, 1009, false); fixture.Unit(9)->r_CurrentHealth = 100;
        Check(!identity.Read(9, out _, out _), "stock_carrier_is_not_supply_unit");
        fixture.Unit(8)->r_UnitChimp = SHCDESE.Interop.eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER;
        Check(!identity.Read(8, out _, out _), "wrong_native_carrier_refused");
        fixture.Spawn(8, 1008); fixture.Unit(8)->r_CurrentHealth = 0;
        Check(!identity.Read(8, out _, out _), "dead_exact_tag_refused");
        fixture.Unit(8)->r_CurrentHealth = 100; fixture.Unit(8)->r_GlobalId = 2008;
        Check(!identity.Read(8, out _, out _), "recycled_slot_global_refused");
        object[] catalog = { "byzantine:vanguard", null, null };
        Check((bool)fixture.Candidate.GetType("ByzantineUnits.UnitCatalog", true).GetMethod("TryFind", StartupFixture.Fields).Invoke(null, catalog), "actual_vanguard_catalog_variant_exists");
        fixture.Spawn(10, 1010, false); fixture.Unit(10)->r_CurrentHealth = 100;
        fixture.Unit(10)->r_UnitChimp = SHCDESE.Interop.eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER;
        fixture.Identities.GetType().GetMethod("Add", StartupFixture.Fields).Invoke(fixture.Identities, new object[] { 1010, catalog[2] });
        Check(identity.Read(10, out exact, out _) && exact.Global == 1010 && exact.Kind == SupplyKind.Javelins, "actual_legacy_tag_contract_exact_vanguard");
        fixture.Unit(10)->N00000206 = 0; CooldownContract.Block(fixture.Unit(10));
        Check(fixture.Unit(10)->N00000206 == 2, "actual_field_block_when_empty");
        fixture.Unit(10)->N00000206 = 200; CooldownContract.Block(fixture.Unit(10));
        Check(fixture.Unit(10)->N00000206 == 200, "actual_field_preserves_active_cooldown");
    }
    finally { host.SetValue(null, previous); }
    object flames = fixture.CreateFlames(Path.Combine(game, "BepInEx/plugins/ByzantineUnits/units"));
    object combat = fixture.CreateCombat(flames);
    Type api = fixture.Candidate.GetType("ByzantineUnits.ByzantineSupplyApi", true);
    IDisposable supply = null;
    try
    {
        Check((bool)api.GetProperty("FireBackendAvailable").GetValue(null), "actual_constructor_advertises_fire_backend");
        fixture.Spawn(1, 1001); fixture.Spawn(2, 1002, false); fixture.Spawn(3, 1003);
        fixture.SetTick(100);
        var ledger = new SupplyLedger(); var soldier = new Soldier(1001, 1, SupplyKind.Fuel, true);
        ledger.Observe(soldier); ledger.TagDepot(10); long serial = 0, last = -1; int spends = 0, refunds = 0;
        bool May(int slot, uint global) => slot == 1 && global == 1001 && ledger.Read(soldier, out var stock) && stock.MayRelease;
        bool Spend(int slot, uint global) { if (!May(slot, global)) return false; last = ++serial; spends++; return ledger.CommitFuel(soldier, last); }
        void Refund(int slot, uint global) { if (slot == 1 && global == 1001) { refunds++; ledger.RefundRejectedFuel(soldier, last); } }
        supply = (IDisposable)api.GetMethod("Register").Invoke(null, new object[] { (Func<int, uint, bool>)May, (Func<int, uint, bool>)Spend, (Action<int, uint>)Refund });
        int Bursts() => ((IDictionary)StartupFixture.Get(combat, "bursts")).Count;
        int Pending() => (int)StartupFixture.Get(flames, "pending").GetType().GetProperty("Count").GetValue(StartupFixture.Get(flames, "pending"));
        void Complete() { ((IDictionary)StartupFixture.Get(combat, "bursts")).Clear(); StartupFixture.Get(flames, "pending").GetType().GetMethod("Clear").Invoke(StartupFixture.Get(flames, "pending"), null); }
        long native = fixture.ProjectileCalls;
        Check(fixture.ReleaseThroughSE(1, 0x22) == 0 && fixture.ProjectileCalls == native && Bursts() == 0 && Pending() == 0, "empty_fuel_actual_SE_release_denied_without_grenade_or_visual");
        object range = StartupFixture.Get(combat, "range");
        Check((int)range.GetType().GetMethod("Acquire", StartupFixture.Fields).Invoke(range, new object[] { StartupFixture.Get(range, "manager"), 1 }) == 0, "empty_fuel_primary_acquisition_denied");
        Check((int)range.GetType().GetMethod("InRange", StartupFixture.Fields).Invoke(range, new object[] { StartupFixture.Get(range, "manager"), 1, 2 }) == 0, "empty_fuel_primary_readiness_denied");
        Check(fixture.ReleaseThroughSE(2, 0x22) == 73 && fixture.ProjectileCalls == native + 1, "ordinary_firethrower_native_once_preserved");
        Check(ledger.Refill(soldier, new Arsenal(10, 1, true, true), () => true), "core_paid_tank_fixture");
        Check(fixture.ReleaseThroughSE(1, 0x22) == 0 && Bursts() == 1 && Pending() == 1 && spends == 1 && ledger.Read(soldier, out var v) && v.Count == 5, "actual_stream_acceptance_spends_once");
        Check(fixture.ReleaseThroughSE(1, 0x24) == 0 && spends == 1 && Bursts() == 1, "duplicate_active_release_does_not_spend_again");
        Complete(); ledger.Hold(soldier, true);
        Check(fixture.ReleaseThroughSE(1, 0x24) == 0 && spends == 1 && Bursts() == 0, "held_fuel_preserved_no_stream");
        ledger.Hold(soldier, false);
        for (int i = 0; i < 5; i++) { Check(fixture.ReleaseThroughSE(1, 0x22) == 0 && Bursts() == 1, "fuel_burst_" + (i + 2)); Complete(); }
        Check(spends == 6 && fixture.ReleaseThroughSE(1, 0x22) == 0 && Bursts() == 0 && fixture.ProjectileCalls == native + 1, "six_bursts_then_empty_without_unpaid_grenade");
        ledger.Refill(soldier, new Arsenal(10, 1, true, true), () => true);
        StartupFixture.Set(flames, "disposed", true);
        Check(fixture.ReleaseThroughSE(1, 0x22) == 0 && Bursts() == 0 && refunds == 1 && ledger.Read(soldier, out v) && v.Count == 6 && fixture.ProjectileCalls == native + 1, "failed_visual_capture_refunds_and_suppresses_unpaid_grenade");
        StartupFixture.Set(flames, "disposed", false);
    }
    finally { supply?.Dispose(); ((IDisposable)combat).Dispose(); ((IDisposable)flames).Dispose(); }
    Check(!(bool)api.GetProperty("FireBackendAvailable").GetValue(null), "dispose_withdraws_fire_backend_capability");
}
