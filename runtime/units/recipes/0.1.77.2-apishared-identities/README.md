# ByzantineUnits 0.1.77.2 / ByzantinePreview 0.1.18.3: APIShared exact identities (U-06, #86) and the paint decision (FW-26)

Lead-directed step 3 (2026-11-27): move Preview and Units onto APIShared develop services with capability
detection, adopting a service per site only where measured equal or faster, identical visuals and identities,
no save change, one hook owner per site, and nothing user-visible until an APIShared release with those services
is installed. The target is develop `d2c9e9f`, which builds as **APIShared 0.76.0** (its info.json and
PluginVersion; the version bump to 0.75.0 was followed by 4f7dc6f to 0.76.0).

Status: **staged, not installed**. Bundle `_work/apishared-identities-20261127/bundle` (rows in
[`new-files.json`](new-files.json)), six rows, every `replaces` checked against the installed bytes:

| Plugin | Version | Branch / commit | Built on | DLL | Replaces (installed) |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.2 | `claude/units-01772-apishared-identities-20261127` `01775edf` | 0.1.77.1 `bcd53564` | `C1ECA5D8...` | 0.1.77.1 `9B16AF35...` |
| ByzantinePreview | 0.1.18.3 | `claude/preview-01183-apishared-identities-20261127` `6c81fc5b` | 0.1.18.2 `0f52e3e4` | `60AF9D20...` | 0.1.18.2 `65256C0B...` |
| ByzantineCataphractTest | 0.1.1.2 | `claude/cataphract-01112-units-binding-20261127` `4069f815` | 0.1.1.1 `f5c59e5f` | `7E35F53A...` | 0.1.1.1 `B2E48C96...` |

Both new versions carry PERF-02 (0.1.77.1 / 0.1.18.2) and Preview the 0.1.18.1 APIShared voice route. **Not
carried forward in this step:** the uninstalled Preview 0.1.19 candidate and the Units 0.1.78/0.1.79 candidates;
each must later carry 0.1.18.1 + 0.1.18.2 + 0.1.18.3 (Preview) or 0.1.77.1 + 0.1.77.2 (Units).

## Identities (#86, plan P8-02 U-06): adopted, additive

`runtime/shared/ApiSharedUnitIdentities.cs` (compiled into both plugins) binds by reflection only; neither plugin
references APIShared at compile time, so AbiCheck stays PASS on the installed 0.73.4.

- **APIShared 0.73.4 (installed):** `TryBind` finds no `ModApiClient.UnitIdentities`, one log line says
  "APIShared exact unit identities unavailable (...); private exact tags only", no tick handler is subscribed and
  no mark call exists. Every private path runs as in 0.1.77.1 / 0.1.18.2; the only added work is that startup
  probe, one static assignment in Awake and null checks at the tag sites.
- **APIShared with UnitIdentities (develop):** at the ready callback, posted to the Unity thread captured in Awake
  (APIShared refuses registration on any other thread), Units registers its eight catalog variants as
  `ByzantineUnits` (`byzantine:vanguard`, `sentinel`, `fire_siphoner`, `cataphract`, `icon_bearer`, and
  `byzantine:varangian/danish_axe`, `/sword_shield`, `/one_hand_axe`; carrier = catalog chimp) and Preview
  `byzantine:hoplite` (Pikeman) and `byzantine:border_rider` (Arab Horseman) as `ByzantinePreview`.
- New exact tags (paid Garrison reservations, editor placements) are marked right after the private tag is added,
  under the engine lock the tag path already holds. Pending paid peasants are accepted by APIShared as pending.
- **Legacy migration:** after each successful private load the restored tags are marked at the next native ticks
  once `IsCurrentWorldReady`, up to 16 marks or 0.5 ms per tick; unload or a rejected load cancels the queue, a
  new load restarts it. A repeat mark of an already restored identity succeeds; a conflict or refusal is counted
  and logged (first four), and changes nothing in the plugin.
- **Real multiplayer never marks.** Units and Preview make no new tags there, and publishing restored tags on
  some peers only would split APIShared's simulation-relevant record.
- Private tags, their save records and every art, voice and stat decision are unchanged and stay authoritative.
  No save format of ours changes; APIShared writes its own `APIShared.UnitIdentities.v1` record.
- **Read side not adopted:** the paint paths need native AI state and facing under the engine lock anyway, which
  the identity snapshot does not provide; `TryGet` would add a lookup without removing the lock.

Proof: [`runtime/shared/identity-checks`](../../../shared/identity-checks/README.md), 21/21 PASS against the real
0.73.4 and develop DLLs: 0.73.4 refuses, develop binds every member; the ready callback posts the registration and
the real ForMod -> UnitIdentities -> TryRegisterVariant path runs offline (APIShared then refuses with "Register
troop variants on the initialized Unity startup thread", inside the route); all ten IDs valid and registered once
in APIShared's own registry, duplicates refused, Units IDs equal its built catalog; 12 publisher behaviours.

### Measured cost

| Item | Cost |
|---|---|
| Idle publisher tick (no request, no queue) | 10.8 ns |
| Reflection shape of one `TryMark` call | 356 ns |
| APIShared `UnitIdentityRegistry.Mark` (real code, fake native reader) | 57 us per mark near 150 existing marks, 223 us near 640, 441 us near 1,500, 1,009 us near 3,000 (0.35 to 0.4 us per existing mark: each mark republishes every row) |
| One migration tick | at most 0.5 ms plus one mark (16 unbudgeted marks would cost 1.5 ms at 256 and 9 ms at 2,048 existing marks) |

The per-mark republish is APIShared's design (immutable published dictionaries). A new tag in a world with 2,000
marks costs about 0.45 ms once; worth raising with the framework owners if worlds with thousands of marked units
become normal.

## Startup cost (lead question after G0 run-20261127-144413)

Preview Awake rose from 1,551 ms (0.1.18.2, run-141408) to 2,075 / 1,817 ms (0.1.18.3, runs 144413 / 144633). The
identity probe is not the cause: Awake only stores Unity's SynchronizationContext; FindLoaded + TryBind run in Start
and cost 5.8 ms cold / 0.010 ms warm against the real 0.73.4 DLL (5.2 ms cold against develop; identity-checks
`time` mode, .NET Framework). Preview's own startup art work was the same 744 operations in all four runs, only
slower: metadata reads 545 -> 662 ms and DDS header reads 141 -> 251 ms (runs 141408 -> 144413). Unchanged plugins
slowed alike (naval 688 -> 807 ms, Hospitaller 250 -> 282 ms): file I/O under tighter RAM, not code.

## Paint broker (#26, FW-26): not adopted, measured slower

Both plugins must see every SetBodySprite call (each records every native paint of a renderer it tracks, so a
reused renderer never replays a stale request), so a broker registration would need `files: null`. Measured with
[`paint-bench`](paint-bench/Program.cs) on APIShared's real BodySprite broker (develop, bound through its own site
code to static stand-ins, as its PaintPerformanceTests do), consumer bodies equal to the always-run prefixes of
UnitSprites and SpriteSwap, .NET Framework 4.8.1 x64, 11 rounds x 200,000 calls, three runs
([`paint-bench-output.txt`](paint-bench-output.txt)):

| ns per paint | Untracked renderer | Tracked renderer |
|---|---|---|
| No hook | 1.9 to 2.1 | 1.7 to 2.0 |
| Units hook (today) | 18.7 to 20.2 | 25.5 to 27.8 |
| Units on the broker | 52.0 to 53.3 | 52.5 to 62.8 |
| Units + Preview hooks (today) | 45.1 to 48.7 | 60.8 to 72.0 |
| Units + Preview on the broker | 78.6 to 81.5 | 93.1 to 115.4 |

The broker costs about 33 ns more per paint in every case (0 B allocated). Per FW-26 both SetBodySprite hooks
stay private; no paint site changes, so visuals are identical by construction, and no `PAINT_SITE_REFUSED`
handling arises. Mono was not measured; the .NET result is already against adoption. Revisit if the broker's
receiving path gets cheaper or the consumers can use a file filter. Reproduce:
`dotnet build paint-bench/PaintBench.csproj -c Release -p:ApiSharedPath=<develop APIShared.dll>`, then
`PaintBench.exe --api <develop APIShared.dll> --game "<game folder>" --runs 3`.

## Other checks

- Each DLL built twice from its commit: byte-identical (`build_plugin_from_commit.py`, SDK 9.0.311, same `--with`
  folders and Heraldry/page-index inputs as 0.1.77.1 / 0.1.18.2).
- ParityGate against 0.1.77.1 / 0.1.18.2: changes only in the version, the placements' paid-tag, editor-create,
  load and unload callbacks, Dispose, the plugins' Awake/Start and the new identity members.
- AbiCheck `--native` PASS for all three against SE 2.14.6 with the installed APIShared 0.73.4 (Units 2 and
  Preview 1 pre-existing NATIVE-SITE-SHARED warnings, unchanged; CataphractTest 0).
- `tools/abi/find_dependency_pins.py`: the only installed file pinning a replaced DLL is CataphractTest 0.1.1.1's
  DLL (Units 0.1.77.1); CataphractTest 0.1.1.2 in this bundle accepts 0.1.77.1 and 0.1.77.2 under its unchanged
  0.1.77 file pin (`runtime/cataphract-test/units-binding-0.1.77.1`, 24/24 PASS; its own lifecycle checks exit 0).

Not established: installation, G0/S1, marks on a live world, identities after a real save/load, two-peer
behaviour, and APIShared release timing. On 0.73.4 a live G0 should show the "unavailable" line once per plugin.
