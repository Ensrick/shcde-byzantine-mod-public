# Border Rider owned-layer retirement, 2026-10-19

The actual DDS Border Rider owner could drop its binding after the same renderer
and unit identity changed to an unsupported native file, while leaving its private
sprite and material displayed. That branch now uses the existing current-request
restoration before removing the binding, only while the renderer still displays
the sprite owned by that binding. Another writer's output stays untouched.

The change is confined to `owners/border-actions/src/Plugin.cs`; the independent
`runtime/border-rider-actions/src` prototype, action clocks, selector policy,
approved art, anchors and loader are unchanged. Existing `Restore` behavior
forwards the current lower/upper native file and image, clears an empty native
layer, and retains existing recycled-global-ID restoration.

## Focused actual-source proof

A bounded private check compiled the whole actual owner Plugin, PreviewBridge and
ActionRouter sources against the maintained Border Fixture/Boundary projects.
It executed the real `Driver.LateUpdate -> Runtime.Tick -> Restore` path. The old
source produced exactly eight assertion failures; the two-line correction passed
all 52 checks across unsupported lower and upper files, empty file and image,
third-party lower and upper output, and replacement global identity. The checks
also require binding and unused-clock removal, no retained retired action, no
duplicate restoration on the next tick, and no hidden failure cleanup.

The explicit test-only art boundary records `Trim` input; `Get`, `Sprite` and
startup bootstrap throw if entered. Unity, unit identity, original native painting
and Preview reflection contracts are controlled by the existing maintained test
world. This is a lifecycle regression proof, not a production SDK build, live
native/GPU execution, art acceptance or a measured performance improvement.

The first and only qualification pair closed successfully: six expected-result
commands, old 44 PASS / 8 FAIL, corrected 52 PASS, Job0, all typed handles closed,
stable source/compiler/reference inputs, 3.390 seconds and 72,826,880 bytes peak
owned commit under a 1 GiB / 30 second envelope. Raw old failures are preserved.
The exact production candidate is
`c191cd4419c78212912a885a8dbbf7fc707c9aa481bbf04342b1ed8bf49807cd`.

## Maintained regression and remaining gates

`checks/LayerRetirementChecks.csproj` links the actual three owner sources and the
existing `runtime/border-rider-actions/checks/{Fixture,Shim}` projects. Its Program
and finite ArtBoundary bytes are identical to the qualified private components;
it does not compile the prototype Plugin. No duplicate framework or art payload
is introduced. The new project's committed-path/wiring execution is **pending**;
the preceding 52-check result belongs to the qualified direct-source pair.

Run with the repository's normal .NET 9 SDK and an explicit report destination:

```powershell
dotnet run --project runtime/troop-dds-20261012/owners/border-actions/checks/LayerRetirementChecks.csproj --configuration Release -- <absolute-report-path.json>
```

For isolated qualification use a private source capsule or private build paths
for all three projects, the existing bounded job/handle runner, and the offline
NuGet configuration. Do not write shared bins/obj during parallel work.

Ignored proof location:
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/remaining-offline-audit-1/border-transition-1/qualification-1/`.
`REQUEST.json`, `RESULT.json`, `EXECUTION.json`, `BASELINE.json` and `CANDIDATE.json`
preserve source/reference pins, raw outcomes and closed ownership evidence.

Source admission does not install this owner. Whole owning-five compilation,
dependency/coexistence gates and author action-transition validation remain
separate; B-03 stays open for those requirements and the remaining art/native
behavior. Current installed SE 2.14.2 and approved assets are untouched.
## Committed maintained-project check, 2026-10-19

The previously pending project wiring is now qualified from exact commit
`6d5a8112d3073f52403c314c9606891836e7ff8c`: the maintained project linked the
actual three owner sources and both existing boundary projects, compiled all
three projects with the normal SDK, and passed 52/52 checks. Build and runtime
both returned zero; all input and generated-consumer pins stayed stable, the
owned Job reached zero active processes, and all typed handles closed. The
bounded run took 8.141 seconds with 204,296,192 bytes peak owned commit, under
1 GiB / 30 seconds. Actual three Csc invocation lines, input readback and the
MSBuild binlog are retained under ignored `_work/bc7-dds-20261012/b03-port1`.
Generated compiler inputs/analyzers not in the finite preexecution lock set are
explicitly post-build evidence; no complete SDK-import freeze is claimed.

The first committed-path attempt is preserved as a real MSB3883 build failure:
Windows refused to start the main compiler in its overlong working directory.
No main check executed there. The continuation changed only the private output
root to a shorter owned path; all ten committed source/project bytes and the
maintained project itself remained identical. The source fix, original eight
old failures and explicit fake-world/nonloading-art boundaries are unchanged.
No full owner/SDK provider rebuild, game, native/GPU acceptance or installation
was performed by this check. Whole owning-five and author QA remain separate.
