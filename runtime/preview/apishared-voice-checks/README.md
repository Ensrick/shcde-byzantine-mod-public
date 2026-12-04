# APIShared unit-voice route checks (Preview 0.1.18.1)

```text
dotnet build ApiSharedVoiceChecks.csproj -c Release
bin/Release/net481/ApiSharedVoiceChecks.exe <APIShared.dll> "<game folder>"
```

The project compiles the production `../src/ApiSharedVoiceRoute.cs` and binds it by reflection, as the
plugin does, to the APIShared.dll given. With 0.73.4 it checks member binding, the readiness gate
(offline the Troop.Dispatcher source is not ready, so the plugin would keep its native route), one real
registration and APIShared's duplicate refusal, and then drives APIShared's own internal
`UnitVoiceEvents.Dispatch` with constructed contexts: the Troop.Dispatcher filter, exact request fields,
veto plus single playback, original kept when unrouted, unknown unit type, routing and playback faults,
and `Disable`. With an APIShared older than 0.47 (for example 0.9.2) it checks the refusal that keeps
the native route. Not covered: native capture, Unity playback, audibility, in-game speaker identity.
