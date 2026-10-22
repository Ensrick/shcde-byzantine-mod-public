# Prepare-only identity checks

This BCL-only executable links the actual selftest guard, rejecting scalar source,
forwarder and pure identity policy. Its original 40 named cases use declared managed
Original stand-ins. It never loads the native owner or prepares/enables a hook.

Build `PlacementIdentityChecks.csproj` with the cached .NET SDK 9.0.311. Links are
relative to this repository; `SelfTestSourceRoot` can explicitly select another
reviewed source export. Run the resulting executable with two arguments: the
`tools/selftest/s3_prepare_cohort.txt` path and its independently admitted SHA256.
Normal mode requires all 40 original cases plus 17 factory-identity cases, including admission refusals, readless
sources, forwarding and cohort/pointer/range/preimage bounds.

Use the existing bounded offline launcher, private bin/obj/temp and copied child
environment; isolated CLI homes require `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false`
and `DOTNET_GENERATE_ASPNET_CERTIFICATE=false`. No game install is needed.

These checks do not establish actual Mono prepared identity, relocation, live
ownership, world lifetime or native forwarding. The prepare-only runner mode is
default off and must finish before the editor/map transition. Expected file and
loaded-location checks do not prove absence of every process hook. Diagnostic
cohort/native/harness hashing is intentionally cold, not a production hot path.

The 17 factory cases exercise the actual public-semantics policy with ordinary
managed delegates: fresh matching objects, different methods/targets/types, null
and multicast refusal, and zero callback invocations. `--factory-identity-only`
runs those cases alone. These cases do not claim Mono native-wrapper equality;
that remains an actual guarded probe observation. Native identity qualification
uses pinned factory/cache provenance and public delegate semantics, never method
name parsing, a private field or reverse-pointer extraction.
