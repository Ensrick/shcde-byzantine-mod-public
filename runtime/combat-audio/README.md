# Melee hurt audio trial

Requested on 2026-10-01: ordinary nonfatal melee hurt vocals play with a 25%
independent chance across units. Existing weapon impacts and death reactions stay
at their current frequency. This is a separate BepInEx plugin; the shared animation
preview DLL, sprites, spear sound pack and other plugins are not rebuilt or changed.

The audited native contact sound entry is RVA `0x196D30`, length `0x24D`,
in the pinned CrusaderDE.dll recorded in `src/MeleeHurtRoute.cs`. Its eight unwind
fragments comprise one function. Vocal branches cover the eight male hurt banks
and female grunt bank. Wood impacts for native types 39, 40, 41, 58, 59, 61 and 77
are forwarded unchanged; existing silent conditions are preserved. The separate
damage/death entry at RVA `0x199110` is never hooked. This matters because fatal
damage can use the same sound banks; globally suppressing clips would mute those
reactions too. A contact cue may precede a killing strike: its chance is reduced,
but that strike's damage/death audio path still runs normally.

The callback only reads the target record and either forwards the original sound
call or suppresses it. It writes no unit state, health, animation, damage or native
random state. A private, locked RNG supplies each trial. Guard failures leave stock
audio active: the full DLL hash, whole function fingerprint, extender layout and
live first 32 bytes must match before attachment. The plugin logs successful
activation; runtime activation and listening remain pending the user's game start.

Build and verify:

```powershell
dotnet build runtime/combat-audio/ByzantineCombatAudio.csproj -c Release
dotnet run --project runtime/combat-audio/checks/Checks.csproj -c Release
python runtime/combat-audio/audit_native.py
./runtime/combat-audio/install.ps1 -DryRun
./runtime/combat-audio/install.ps1
```

The installer requires the game closed, backs up prior owned files, verifies all
other BepInEx files except logs by SHA256, and records `installed.json`. It adds only
`BepInEx/plugins/ByzantineCombatAudio/ByzantineCombatAudio.dll` and
`BepInEx/config/ByzantineCombatAudio.cfg`. Existing trial config is preserved on
subsequent installs. Set `[Audio] NonfatalMeleeHurtPercent = 100` for the native
baseline at the next game start (no hook installed), `25` for the requested trial,
or `0` to mute ordinary melee pain vocals. No ranged hurt redesign, new contact
sounds, speech changes or sound pool changes are included.
