using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    /// <summary>
    /// Pure evidence-classification tests. These fixtures do not load the game, native APIs,
    /// Noesis, hooks, or the installed Garrison; a passing fixture is not placement proof.
    /// </summary>
    internal static class S4GarrisonEditorTests
    {
        private const int Mapper = 71, NativeType = 72, Alive = 1, Player = 1;
        private const int Missile = 81, Light = 82, Heavy = 83;
        private static int passed, failed;

        internal static (int Passed, int Failed) Run()
        {
            passed = failed = 0;
            // Actual pure production selector. The metadata checker independently
            // binds its tokens/identities to real official assemblies; these
            // fixtures prove tuple/refusal behavior without loading providers.
            Case("reviewed legacy S4 cohort retains its original phase binding", () =>
                SelectCohort(S4GarrisonCohort.Legacy).Token(0x06000520)==0x06000520);
            Case("reviewed official S4 cohort uses the audited phase binding", () =>
                SelectCohort(S4GarrisonCohort.Official215).Token(0x06000520)==0x06000524);
            Case("every reviewed cohort rejects each altered identity component", () =>
                RejectChangedComponents(S4GarrisonCohort.Legacy) && RejectChangedComponents(S4GarrisonCohort.Official215));
            Case("individually reviewed providers from different cohorts are refused", () =>
            {
                var old=S4GarrisonCohort.Legacy; var current=S4GarrisonCohort.Official215;
                return CohortRefuses(()=>S4GarrisonCohort.Select(old.SeSha,old.SeMvid,current.RedBirdSha,current.RedBirdMvid,old.PreloaderSha,old.PreloaderMvid)) &&
                    CohortRefuses(()=>S4GarrisonCohort.Select(current.SeSha,current.SeMvid,current.RedBirdSha,current.RedBirdMvid,old.PreloaderSha,old.PreloaderMvid)) &&
                    CohortRefuses(()=>S4GarrisonCohort.Select(old.SeSha,old.SeMvid,old.RedBirdSha,old.RedBirdMvid,current.PreloaderSha,current.PreloaderMvid));
            });
            Case("unknown and other-module tokens have no S4 SE fallback", () =>
                CohortRefuses(()=>S4GarrisonCohort.Legacy.Token(int.MaxValue)) &&
                CohortRefuses(()=>S4GarrisonCohort.Official215.Token(int.MaxValue)) &&
                CohortRefuses(()=>S4GarrisonCohort.Official215.Token(0x06000096)));
            Case("finite route accepts asynchronous spawn posts and completes after cleanup", () =>
            {
                var f = new Fixture(); f.Control(); f.Cancel(); f.Custom();
                return f.Contract.Step == S4Step.Cleanup && f.Contract.FinishCleanup(true, 0, 0, false) &&
                    f.Contract.Step == S4Step.Complete && string.IsNullOrEmpty(f.Contract.Failure);
            });
            Case("area accepts its edges and refuses a crossing or empty footprint", () =>
            {
                var a = new S4Area(100, 200);
                return S4Area.Width == 17 && a.CursorX == 108 && a.CursorY == 208 &&
                    a.Contains(100, 200, 17) && a.Contains(116, 216, 1) &&
                    !a.Contains(116, 216, 2) && !a.Contains(100, 200, 0);
            });
            Case("production editor reservations fit every tile of the qualified160 diamond", () =>
            {
                var a=S4Area.EditorControl; var b=S4Area.EditorGarrison;
                return S4Area.EditorMapSize==160 && S4Area.Width==17 &&
                    a.X==376 && a.Y==376 && a.CursorX==384 && a.CursorY==384 &&
                    b.X==408 && b.Y==408 && b.CursorX==416 && b.CursorY==416 &&
                    b.X-a.X==32 && b.Y-a.Y==32 && a.X+S4Area.Width<=b.X &&
                    AreaInsideEditor160(a) && AreaInsideEditor160(b);
            });
            Case("old rectangular56 and88 reservations are outside the qualified160 diamond", () =>
                !AreaInsideEditor160(new S4Area(56,56)) && !AreaInsideEditor160(new S4Area(88,88)));
            Case("a valid reservation cursor cannot substitute for all289 native-bound tiles", () =>
            {
                var edge=new S4Area(432,432);
                return InsideEditor160(edge.CursorX,edge.CursorY) && !AreaInsideEditor160(edge);
            });
            Case("side effects cannot be classified without reservation", () =>
                Refusal(null, f => f.Arm(false, reserve: false)) &&
                Refusal(f => Need(f.Arm(false)), f => f.Map(false, true, reserve: false)) &&
                Refusal(f => f.Control(), f => f.Cancel(reserve: false)));
            Case("reservation cannot overwrite an operation in flight", () =>
                Refusal(null, f =>
                {
                    Need(f.Contract.Reserve(S4Operation.ControlArm, 0, 1));
                    return f.Contract.Reserve(S4Operation.ControlArm, 0, 1);
                }));
            Case("custom-first and commit-before-preview routes are refused", () =>
                Refusal(null, f => f.Contract.Reserve(S4Operation.GarrisonArm, 0, 1)) &&
                Refusal(f => Need(f.Arm(false)),
                    f => f.Contract.Reserve(S4Operation.ControlCommit, f.Sequence, ++f.Tick)));
            Case("event reservation boundary cannot regress", () =>
                Refusal(null, f => f.Contract.Reserve(S4Operation.ControlArm, -1, 1)) &&
                Refusal(f => Need(f.Arm(false)),
                    f => f.Contract.Reserve(S4Operation.ControlPreview, f.Sequence - 1, ++f.Tick)));
            Case("reservation tick cannot regress", () =>
                Refusal(f => Need(f.Arm(false)),
                    f => f.Contract.Reserve(S4Operation.ControlPreview, f.Sequence, f.Tick - 1)));
            Case("reset reservation cannot predate the completed ordinary readback", () =>
                Refusal(f => f.Control(),
                    f => f.Contract.Reserve(S4Operation.Reset, f.Sequence, f.Tick - 1)));
            Case("raw event buffer must be ordered, finalized and bounded", () =>
            {
                bool future = Refusal(null, f => f.Arm(false,
                    e => Mutate(e, 0, x => { x.Sequence += 10; return x; })));
                bool duplicate = MapperRefusal(false, true, e => e.Insert(1, e[0]));
                bool overflow = Refusal(null, f =>
                {
                    Need(f.Contract.Reserve(S4Operation.ControlArm, S4GarrisonEditorContract.EventLimit, 1));
                    var events = new List<S4Event>();
                    for (int i = 0; i <= S4GarrisonEditorContract.EventLimit; i++)
                        events.Add(new S4Event { Sequence = i + 1,
                            Phase = i == S4GarrisonEditorContract.EventLimit ? 1 : 0,
                            Kind = i == S4GarrisonEditorContract.EventLimit ? S4EventKind.Start : S4EventKind.Validation,
                            Mapper = Mapper, Return = 0 });
                    return f.Contract.Arm(false, events, events.Count, true, 5, Mapper);
                });
                return future && duplicate && overflow;
            });
            Case("arm requires handler success and a fresh matching start", () =>
                Refusal(null, f => f.Arm(false, returned: false)) &&
                Refusal(null, f => f.Arm(false, e => Mutate(e, 0, x => { x.Mapper++; return x; }))) &&
                Refusal(null, f => f.Arm(false, e => Mutate(e, 0, x => { x.Sequence = 0; return x; }))));
            Case("reset must establish a fresh mapper-zero epoch", () =>
                Refusal(f => f.Control(), f => f.Cancel(e => Mutate(e, 0, x => { x.Sequence = 1; return x; }))) &&
                Refusal(f => f.Control(), f => f.Cancel(e => Mutate(e, 0, x => { x.Mapper = Mapper; return x; }))));
            Case("observed mapper-zero minus-one cancel advances a distinct reset epoch", () =>
            {
                var f=new Fixture(); f.Control(); int before=f.Contract.Epoch;
                return f.Cancel() && f.Contract.Step==S4Step.GarrisonArm && f.Contract.Epoch==before+1;
            });
            Case("cancel result must match the observed clear sentinel rather than arbitrary sign", () =>
                Refusal(f=>f.Control(),f=>f.Cancel(e=>Mutate(e,0,x=>{x.Return=0;return x;}))) &&
                Refusal(f=>f.Control(),f=>f.Cancel(e=>Mutate(e,0,x=>{x.Return=1;return x;}))) &&
                Refusal(f=>f.Control(),f=>f.Cancel(e=>Mutate(e,0,x=>{x.Return=-2;return x;}))));
            Case("clear sentinel still requires one fresh post-start and action-zero boundary", () =>
                Refusal(f=>f.Control(),f=>f.Cancel(e=>Mutate(e,0,x=>{x.Phase=0;return x;}))) &&
                Refusal(f=>f.Control(),f=>f.Cancel(e=>Mutate(e,0,x=>{x.Kind=S4EventKind.Mapper;return x;}))) &&
                Refusal(f=>f.Control(),f=>f.Cancel(action:5)) &&
                Refusal(f=>f.Control(),f=>f.Cancel(e=>e.Clear())));
            Case("custom arm cannot reuse the reset epoch", () =>
                Refusal(f => { f.Control(); f.Cancel(); },
                    f => f.Arm(true, e => Mutate(e, 0, x => { x.Sequence--; return x; }))));
            Case("mapper raw arguments retain editor preview and committed-click semantics", () =>
                MapperRefusal(false, true, e => Mutate(e, 0, x => { x.InGame = true; return x; })) &&
                MapperRefusal(false, true, e => Mutate(e, 1, x => { x.X++; return x; })) &&
                MapperRefusal(false, false, e => Mutate(e, 1, x => { x.Mouse = 0; return x; })));
            Case("mapper requires one ordered pre and post pair", () =>
                MapperRefusal(false, true, e => e.RemoveAt(0)) &&
                MapperRefusal(false, true, e =>
                {
                    long sequence = e[0].Sequence;
                    Mutate(e, 0, x => { x.Sequence = e[1].Sequence; return x; });
                    Mutate(e, 1, x => { x.Sequence = sequence; return x; });
                }));
            Case("final skip preserves native preview and control but intercepts custom commit", () =>
                MapperRefusal(false, false, e => Mutate(e, 1, x => { x.Skip = true; return x; })) &&
                MapperRefusal(true, false, e => Mutate(e, e.FindIndex(x=>x.Kind==S4EventKind.Mapper && x.Phase==1), x => { x.Skip = false; return x; })) &&
                MapperRefusal(true, true, e => Mutate(e, 1, x => { x.Skip = true; return x; })));
            Case("commit cursor must match its observed preview", () =>
                Refusal(f => { Need(f.Arm(false)); Need(f.Map(false, true)); },
                    f => f.Map(false, false, areaOverride: new S4Area(101, 100))));
            Case("readback area must match the cursor actually committed", () =>
                Refusal(f => f.ToControlReadback(), f => f.Readback(false, areaOverride: new S4Area(101, 100))));
            Case("spawn join requires all four fresh posts", () =>
                SpawnRefusal(e => e.RemoveAt(e.Count - 1)));
            Case("duplicate spawn identity cannot masquerade as the fourth building", () =>
                SpawnRefusal(e =>
                { var duplicate = e[e.Count - 2]; duplicate.Sequence = e[e.Count - 1].Sequence; e[e.Count - 1] = duplicate; }));
            Case("extra spawn post in the attempt refuses the join", () =>
                SpawnRefusal(e => { var extra = e[e.Count - 1]; extra.Sequence++; extra.Return += 100; e.Add(extra); }));
            Case("spawn post must join the independently read native record", () =>
                SpawnRefusal(e => Mutate(e, e.Count - 1, x => { x.Player++; return x; })));
            Case("main global identity cannot predate the placement attempt", () =>
            {
                var f = new Fixture(new[] { new S4Aux(100, 1000, Player, NativeType, 1, 1, 5, Alive, 0) });
                f.ToControlReadback(); return Refused(f, f.Readback(false));
            });
            Case("independent main samples must keep identity and advance beyond commit", () =>
                ReadbackRefusal(false, (ref S4Building a, ref S4Building b, ref S4Building c) => b = With(b, global: b.Global + 1)) &&
                ReadbackRefusal(false, (ref S4Building a, ref S4Building b, ref S4Building c) => a = With(a, tick: a.Tick - 1)) &&
                ReadbackRefusal(false, (ref S4Building a, ref S4Building b, ref S4Building c) => b = With(b, tick: a.Tick)));
            Case("main sample retains native owner, alive state and footprint", () =>
                ReadbackRefusal(false, (ref S4Building a, ref S4Building b, ref S4Building c) => a = With(a, owner: Player + 1)) &&
                ReadbackRefusal(false, (ref S4Building a, ref S4Building b, ref S4Building c) => b = With(b, alive: Alive + 1)) &&
                ReadbackRefusal(false, (ref S4Building a, ref S4Building b, ref S4Building c) => a = With(a, scale: 4)));
            Case("grounds require exactly the three distinct qualified native types", () =>
                GroundsRefusal(g => g.RemoveAt(2)) &&
                GroundsRefusal(g => g[2] = With(g[2], type: Missile)));
            Case("grounds cannot share slots or global identities", () =>
                GroundsRefusal(g => g[2] = With(g[2], slot: g[0].Slot)) &&
                GroundsRefusal(g => g[2] = With(g[2], global: g[0].Global)));
            Case("grounds retain ownership and their native parent link", () =>
                GroundsRefusal(g => g[0] = With(g[0], owner: Player + 1)) &&
                GroundsRefusal(g => g[0] = With(g[0], parent: g[0].ParentMainSlot + 1)));
            Case("grounds footprint remains inside the reserved area", () =>
                GroundsRefusal(g => g[0] = With(g[0], x: 139)));
            Case("grounds identity is stable even though sample order may differ", () =>
            {
                bool changed = ReadbackRefusal(true, (ref S4Building a, ref S4Building b, ref S4Building c) =>
                { var g = Copy(b.Grounds); g[0] = With(g[0], global: g[0].Global + 100); b = With(b, grounds: g); });
                var f = new Fixture(); f.ToControlReadback();
                Need(f.Readback(false, (ref S4Building a, ref S4Building b, ref S4Building c) =>
                { var reordered = Copy(b.Grounds); reordered.Reverse(); b = With(b, grounds: reordered); }));
                f.Cancel(); f.Custom(); return changed && f.Contract.FinishCleanup(true, 0, 0, false);
            });
            Case("an auxiliary global cannot be reused from the native baseline", () =>
            {
                var f = new Fixture(new[] { new S4Aux(99, 1001, Player, Missile, 1, 1, 3, Alive, 98) });
                f.ToControlReadback(); return Refused(f, f.Readback(false));
            });
            Case("custom native records cannot alias the surviving control", () =>
                ReadbackRefusal(true, (ref S4Building a, ref S4Building b, ref S4Building c) =>
                { a = With(a, global: c.Global); b = With(b, global: c.Global); }) &&
                ReadbackRefusal(true, (ref S4Building a, ref S4Building b, ref S4Building c) =>
                {
                    var ga = Copy(a.Grounds); var gb = Copy(b.Grounds);
                    ga[0] = With(ga[0], global: c.Grounds[0].Global); gb[0] = With(gb[0], global: c.Grounds[0].Global);
                    a = With(a, grounds: ga); b = With(b, grounds: gb);
                }));
            Case("ordinary control is reacquired unchanged at a fresh tick", () =>
                ReadbackRefusal(true, (ref S4Building a, ref S4Building b, ref S4Building c) => c = With(c, global: c.Global + 1)) &&
                ReadbackRefusal(true, (ref S4Building a, ref S4Building b, ref S4Building c) => c = With(c, tick: b.Tick - 1)));
            Case("baseline inventory is a frozen copy rather than a caller-owned list", () =>
            {
                var existing = new List<S4Aux> { new S4Aux(100, 1000, Player, NativeType, 106, 106, 5, Alive, 0) };
                var stale = new Fixture(existing); existing.Clear(); stale.ToControlReadback();
                bool refused = Refused(stale, stale.Readback(false));
                var empty = new List<S4Aux>(); var fresh = new Fixture(empty);
                empty.Add(new S4Aux(100, 1000, Player, NativeType, 106, 106, 5, Alive, 0));
                fresh.Control(); fresh.Cancel(); fresh.Custom();
                return refused && fresh.Contract.FinishCleanup(true, 0, 0, false);
            });
            Case("building samples copy their caller-owned grounds", () =>
            {
                var source = Grounds(10, 1000, new S4Area(100, 100));
                var b = Building(false, 4, source); source.Clear();
                return b.Grounds.Count == 3 && b.Grounds[0].Global == 1001;
            });
            Case("cleanup cannot complete an unexecuted route", () =>
                Refusal(null, f => f.Contract.FinishCleanup(true, 0, 0, false)));
            Case("cleanup requires detach, quiescence and no callback faults or overflow", () =>
                CleanupRefusal(false, 0, 0, false) && CleanupRefusal(true, 1, 0, false) &&
                CleanupRefusal(true, 0, 1, false) && CleanupRefusal(true, 0, 0, true));
            Case("abort during cleanup is terminal and preserves the first failure", () =>
            {
                var f = new Fixture(); f.Control(); f.Cancel(); f.Custom();
                f.Contract.Abort("first failure"); f.Contract.Abort("later failure");
                return f.Contract.Step == S4Step.Refused && f.Contract.Failure == "first failure" &&
                    !f.Contract.FinishCleanup(true, 0, 0, false) && f.Contract.Failure == "first failure";
            });
            Case("custom public-prefab evidence requires captured Pre and original-input echo Post", () =>
                MapperRefusal(true,false,e=>e.RemoveAll(x=>x.Kind==S4EventKind.Build)) &&
                MapperRefusal(true,false,e=>e.RemoveAll(x=>x.Kind==S4EventKind.Build && x.Phase==0)) &&
                MapperRefusal(true,false,e=>e.RemoveAll(x=>x.Kind==S4EventKind.Build && x.Phase==1)));
            Case("custom captured Pre and echo Post retain each exact exposed public input", BuildFieldRejections);
            Case("custom Build pair must be ordered and inside its reserved commit interval", () =>
            {
                bool reversed=MapperRefusal(true,false,e=>
                {
                    int a=e.FindIndex(x=>x.Kind==S4EventKind.Build && x.Phase==0);
                    int b=e.FindIndex(x=>x.Kind==S4EventKind.Build && x.Phase==1);
                    Mutate(e,a,x=>{x.Phase=1;return x;}); Mutate(e,b,x=>{x.Phase=0;return x;});
                });
                var pair=new[]{new S4Event{Sequence=10,Kind=S4EventKind.Build,Phase=0,Mapper=Mapper,Player=Player,X=106,Y=106,Size=5,Unknown1=0,Free=true},
                    new S4Event{Sequence=11,Kind=S4EventKind.Build,Phase=1,Mapper=Mapper,Player=Player,X=106,Y=106,Size=5,Unknown1=0,Free=true}};
                return reversed && S4GarrisonEditorContract.CustomBuildInputs(pair,10,11,Mapper,108,108,Player)!=null &&
                    S4GarrisonEditorContract.CustomBuildInputs(pair,9,10,Mapper,108,108,Player)!=null;
            });
            Case("ordinary native route is exempt from managed public-prefab Build evidence", () =>
            { var f=new Fixture(); f.Control(); return f.Contract.Step==S4Step.Reset; });
            Case("outer public-prefab events may precede our mapper Pre subscriber", () =>
            {
                var f=new Fixture(); f.Control(); f.Cancel(); Need(f.Arm(true)); Need(f.Map(true,true));
                return f.Map(true,false,e=>
                {
                    long first=e[0].Sequence;
                    var pre=e[0]; e.RemoveAt(0); e.Insert(2,pre);
                    for(int j=0;j<e.Count;j++) Mutate(e,j,x=>{x.Sequence=first++;return x;});
                });
            });
            Case("nested Build and Validation rows do not assert unobserved native behavior", () =>
            {
                var f=new Fixture(); f.Control(); f.Cancel(); Need(f.Arm(true)); Need(f.Map(true,true));
                return f.Map(true,false,e=>
                {
                    int outer=e.FindIndex(x=>x.Kind==S4EventKind.Build && x.Phase==0);
                    var nested=e[outer]; nested.Mapper++; nested.X++; nested.Phase=0;
                    var nestedPost=nested; nestedPost.Phase=1;
                    e.Insert(outer+1,nested); e.Insert(outer+2,nestedPost);
                    e.Insert(outer+3,new S4Event{Kind=S4EventKind.Validation,Phase=0,ForceBlock=true});
                    long first=e[0].Sequence;
                    for(int j=0;j<e.Count;j++) Mutate(e,j,x=>{x.Sequence=first++;return x;});
                    f.Sequence=first-1;
                });
            });
            Case("negative native cursor start result is refused", () =>
                Refusal(null,f=>f.Arm(false,e=>Mutate(e,0,x=>{x.Return=-1;return x;}))));
            Case("current action must be the building cursor action", () =>Refusal(null,f=>f.Arm(false,action:7)));
            Case("current subaction must match the admitted stone mapper", () =>Refusal(null,f=>f.Arm(false,subaction:Mapper+1)));
            Case("completed route cannot reserve or classify another operation", () =>
            {
                var f=new Fixture(); f.Control(); f.Cancel(); f.Custom(); Need(f.Contract.FinishCleanup(true,0,0,false));
                return !f.Contract.Reserve(S4Operation.ControlArm,++f.Sequence,++f.Tick) &&
                    !f.Contract.Arm(false,new S4Event[0],f.Sequence,true,5,Mapper) &&
                    !f.Contract.FinishCleanup(true,0,0,false) && f.Contract.Step==S4Step.Complete;
            });

            Console.WriteLine($"S4GarrisonEditorTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }
        private delegate void Samples(ref S4Building first, ref S4Building second, ref S4Building controlAgain);
        private static bool BuildFieldRejections()
        {
            Func<S4Event,S4Event>[] corrupt={x=>{x.Player++;return x;},x=>{x.Mapper++;return x;},
                x=>{x.X++;return x;},x=>{x.Y++;return x;},x=>{x.Size++;return x;},
                x=>{x.Unknown1=1;return x;},x=>{x.Free=false;return x;}};
            foreach(int phase in new[]{0,1}) foreach(var change in corrupt)
                if(!MapperRefusal(true,false,e=>Mutate(e,e.FindIndex(x=>x.Kind==S4EventKind.Build && x.Phase==phase),change))) return false;
            return true;
        }

        private static bool Refusal(Action<Fixture> prefix, Func<Fixture, bool> operation)
        { var f = new Fixture(); prefix?.Invoke(f); return Refused(f, operation(f)); }

        private static bool MapperRefusal(bool custom, bool preview, Action<List<S4Event>> mutate)
            => Refusal(f =>
            {
                if (custom) { f.Control(); f.Cancel(); }
                Need(f.Arm(custom)); if (!preview) Need(f.Map(custom, true));
            }, f => f.Map(custom, preview, mutate));

        private static bool ReadbackRefusal(bool custom, Samples mutate)
            => Refusal(f =>
            {
                if (custom) { f.Control(); f.Cancel(); f.ToCustomReadback(); }
                else f.ToControlReadback();
            }, f => f.Readback(custom, mutate));

        private static bool GroundsRefusal(Action<List<S4Aux>> mutate)
            => ReadbackRefusal(true, (ref S4Building a, ref S4Building b, ref S4Building c) =>
            {
                var ga = Copy(a.Grounds); var gb = Copy(b.Grounds); mutate(ga); mutate(gb);
                a = With(a, grounds: ga); b = With(b, grounds: gb);
            });

        private static bool CleanupRefusal(bool detached, int inFlight, int faults, bool overflow)
            => Refusal(f => { f.Control(); f.Cancel(); f.Custom(); },
                f => f.Contract.FinishCleanup(detached, inFlight, faults, overflow));

        private static bool SpawnRefusal(Action<List<S4Event>> mutate)
            => Refusal(f => f.ToControlReadback(), f => f.Readback(false, mutateEvents: mutate));
        private static bool Refused(Fixture f, bool result)
            => !result && f.Contract.Step == S4Step.Refused && !string.IsNullOrEmpty(f.Contract.Failure);

        private static void Need(bool condition)
        { if (!condition) throw new InvalidOperationException("Valid fixture prefix was refused"); }

        private static S4GarrisonCohort SelectCohort(S4GarrisonCohort c) =>
            S4GarrisonCohort.Select(c.SeSha,c.SeMvid,c.RedBirdSha,c.RedBirdMvid,c.PreloaderSha,c.PreloaderMvid);
        private static bool CohortRefuses(Action action)
        {
            try { action(); return false; }
            catch(InvalidOperationException) { return true; }
        }
        private static bool RejectChangedComponents(S4GarrisonCohort c)
        {
            string bad=new string('0',64);
            return CohortRefuses(()=>S4GarrisonCohort.Select(bad,c.SeMvid,c.RedBirdSha,c.RedBirdMvid,c.PreloaderSha,c.PreloaderMvid)) &&
                CohortRefuses(()=>S4GarrisonCohort.Select(c.SeSha,Guid.Empty,c.RedBirdSha,c.RedBirdMvid,c.PreloaderSha,c.PreloaderMvid)) &&
                CohortRefuses(()=>S4GarrisonCohort.Select(c.SeSha,c.SeMvid,bad,c.RedBirdMvid,c.PreloaderSha,c.PreloaderMvid)) &&
                CohortRefuses(()=>S4GarrisonCohort.Select(c.SeSha,c.SeMvid,c.RedBirdSha,Guid.Empty,c.PreloaderSha,c.PreloaderMvid)) &&
                CohortRefuses(()=>S4GarrisonCohort.Select(c.SeSha,c.SeMvid,c.RedBirdSha,c.RedBirdMvid,bad,c.PreloaderMvid)) &&
                CohortRefuses(()=>S4GarrisonCohort.Select(c.SeSha,c.SeMvid,c.RedBirdSha,c.RedBirdMvid,c.PreloaderSha,Guid.Empty));
        }
        private static void Case(string name, Func<bool> body)
        {
            bool ok; string detail = "";
            try { ok = body(); }
            catch (Exception e) { ok = false; detail = ": " + e.GetType().Name + ": " + e.Message; }
            if (ok) passed++; else failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} S4 {name}{detail}");
        }

        private static void Mutate(List<S4Event> events, int index, Func<S4Event, S4Event> mutation)
            => events[index] = mutation(events[index]);

        private static List<S4Aux> Copy(IReadOnlyList<S4Aux> source)
        { var result = new List<S4Aux>(); foreach (var b in source) result.Add(b); return result; }

        private static S4Aux With(S4Aux a, int? slot = null, uint? global = null, int? owner = null,
            int? type = null, int? x = null, int? y = null, int? scale = null, int? alive = null, int? parent = null)
            => new S4Aux(slot ?? a.Slot, global ?? a.Global, owner ?? a.Owner, type ?? a.Type,
                x ?? a.X, y ?? a.Y, scale ?? a.Scale, alive ?? a.Alive, parent ?? a.ParentMainSlot);

        private static S4Building With(S4Building a, int? slot = null, uint? global = null, int? owner = null,
            int? type = null, int? x = null, int? y = null, int? scale = null, int? alive = null,
            int? tick = null, int? registry = null, bool? custom = null, IReadOnlyList<S4Aux> grounds = null)
            => new S4Building(slot ?? a.Slot, global ?? a.Global, owner ?? a.Owner, type ?? a.Type,
                x ?? a.X, y ?? a.Y, scale ?? a.Scale, alive ?? a.Alive, tick ?? a.Tick,
                registry ?? a.Registry, custom ?? a.Custom, grounds ?? a.Grounds);

        private static List<S4Aux> Grounds(int mainSlot, uint mainGlobal, S4Area area)
            => new List<S4Aux>
            {
                new S4Aux(mainSlot + 1, mainGlobal + 1, Player, Missile, area.X, area.Y, 3, Alive, mainSlot),
                new S4Aux(mainSlot + 2, mainGlobal + 2, Player, Light, area.X + 10, area.Y, 3, Alive, mainSlot),
                new S4Aux(mainSlot + 3, mainGlobal + 3, Player, Heavy, area.X, area.Y + 10, 3, Alive, mainSlot)
            };

        private static S4Building Building(bool custom, int tick, IReadOnlyList<S4Aux> grounds = null)
        {
            var area = custom ? new S4Area(140, 100) : new S4Area(100, 100);
            int slot = custom ? 20 : 10; uint global = custom ? 2000u : 1000u;
            return new S4Building(slot, global, Player, NativeType, area.CursorX - 2, area.CursorY - 2,
                5, Alive, tick, 10, custom, grounds ?? Grounds(slot, global, area));
        }

        private static bool InsideEditor160(int x,int y) => x>=0 && x<800 && y>=0 && y<800 &&
            Math.Abs(x-400)+Math.Abs(y-400)<=S4Area.EditorMapSize/2;
        private static bool AreaInsideEditor160(S4Area area)
        {
            for(int y=area.Y;y<area.Y+S4Area.Width;y++) for(int x=area.X;x<area.X+S4Area.Width;x++)
                if(!InsideEditor160(x,y)) return false;
            return true;
        }

        private sealed class Fixture
        {
            internal readonly S4GarrisonEditorContract Contract;
            internal long Sequence;
            internal int Tick;
            private int commitTick;
            private S4Building control;
            private readonly List<S4Event> history = new List<S4Event>();

            internal Fixture(IReadOnlyList<S4Aux> before = null)
            { Contract = new S4GarrisonEditorContract(Mapper, NativeType, Alive, Player, Missile, Light, Heavy,
                before ?? new S4Aux[0]); }

            internal bool Arm(bool custom, Action<List<S4Event>> mutate = null, bool returned = true,
                int action = 5, int? subaction = null, bool reserve = true)
            {
                if (reserve) Need(Contract.Reserve(custom ? S4Operation.GarrisonArm : S4Operation.ControlArm, Sequence, ++Tick));
                var events = new List<S4Event> { new S4Event { Sequence = ++Sequence, Kind = S4EventKind.Start, Phase = 1, Mapper = Mapper, Return = 0 } };
                mutate?.Invoke(events);
                history.AddRange(events);
                return Contract.Arm(custom, events, Sequence, returned, action, subaction ?? Mapper);
            }

            internal bool Map(bool custom, bool preview, Action<List<S4Event>> mutate = null, bool reserve = true,
                S4Area? areaOverride = null)
            {
                var operation = custom ? (preview ? S4Operation.GarrisonPreview : S4Operation.GarrisonCommit)
                    : (preview ? S4Operation.ControlPreview : S4Operation.ControlCommit);
                if (reserve) Need(Contract.Reserve(operation, Sequence, ++Tick));
                if (!preview) commitTick = Tick;
                var area = areaOverride ?? (custom ? new S4Area(140, 100) : new S4Area(100, 100));
                var pre = new S4Event { Sequence = ++Sequence, Kind = S4EventKind.Mapper, Phase = 0,
                    Mapper = Mapper, X = area.CursorX, Y = area.CursorY, Size = 0, Player = Player,
                    InGame = false, Constructing = preview, Mouse = preview ? 0 : 1, Skip = false };
                var events = new List<S4Event> { pre };
                if(custom && !preview)
                {
                    var build=new S4Event{Sequence=++Sequence,Kind=S4EventKind.Build,Phase=0,Player=Player,
                        Mapper=Mapper,X=area.CursorX-2,Y=area.CursorY-2,Size=5,Unknown1=0,Free=true};
                    events.Add(build); build.Sequence=++Sequence; build.Phase=1; events.Add(build);
                }
                var post = pre; post.Sequence = ++Sequence; post.Phase = 1; post.Skip = custom && !preview;
                events.Add(post); mutate?.Invoke(events);
                history.AddRange(events);
                return Contract.Mapper(custom, preview, events, Sequence, area.CursorX, area.CursorY, Player);
            }

            internal bool Readback(bool custom, Samples mutate = null, Action<List<S4Event>> mutateEvents = null,
                S4Area? areaOverride = null)
            {
                var area = areaOverride ?? (custom ? new S4Area(140, 100) : new S4Area(100, 100));
                var first = Building(custom, commitTick + 1); var second = Building(custom, commitTick + 2);
                if (areaOverride.HasValue)
                {
                    var grounds = Grounds(first.Slot, first.Global, area);
                    first = With(first, x: area.CursorX - 2, y: area.CursorY - 2, grounds: grounds);
                    second = With(second, x: area.CursorX - 2, y: area.CursorY - 2, grounds: grounds);
                }
                var controlAgain = custom ? With(control, tick: second.Tick) : default;
                // The callback buffer is snapshotted at the second readback. Spawn posts can
                // legitimately arrive after the synchronous mapper call has returned.
                history.Add(Spawn(first.Slot, first.Owner, first.Type, first.X, first.Y, first.Scale));
                foreach (var ground in first.Grounds)
                    history.Add(Spawn(ground.Slot, ground.Owner, ground.Type, ground.X, ground.Y, ground.Scale));
                var events = new List<S4Event>(history); mutateEvents?.Invoke(events);
                mutate?.Invoke(ref first, ref second, ref controlAgain);
                bool result = Contract.Readbacks(custom, area, first, second, controlAgain, events);
                if (result) { Tick = second.Tick; if (!custom) control = second; }
                return result;
            }

            internal bool Cancel(Action<List<S4Event>> mutate = null, int action = 0, bool reserve = true)
            {
                if (reserve) Need(Contract.Reserve(S4Operation.Reset, Sequence, ++Tick));
                var events = new List<S4Event> { new S4Event { Sequence = ++Sequence, Kind = S4EventKind.Start, Phase = 1, Mapper = 0, Return = -1 } };
                mutate?.Invoke(events); history.AddRange(events); return Contract.Reset(events, Sequence, action);
            }

            private S4Event Spawn(int slot, int owner, int type, int x, int y, int scale)
                => new S4Event { Sequence = ++Sequence, Kind = S4EventKind.Spawn, Phase = 1,
                    Return = slot, Player = owner, Type = type, X = x, Y = y, Size = scale };

            internal void ToControlReadback() { Need(Arm(false)); Need(Map(false, true)); Need(Map(false, false)); }
            internal void ToCustomReadback() { Need(Arm(true)); Need(Map(true, true)); Need(Map(true, false)); }
            internal void Control() { ToControlReadback(); Need(Readback(false)); }
            internal void Custom() { ToCustomReadback(); Need(Readback(true)); }
        }
    }
}
