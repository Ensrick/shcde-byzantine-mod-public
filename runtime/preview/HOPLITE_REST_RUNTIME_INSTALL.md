# Directional Hoplite relaxed-idle install

The approved installed Hoplite rest uses 32 front-facing frames. The directional version
requires a matching runtime DLL and 256 normal atlas slots (32 phases × eight facings).
Never install the new atlas alone: the old DLL has a 31-slot maximum and rejects it.

The selective route in `install_hoplite_art.ps1` replaces exactly
`ByzantinePreview.dll` and `units\Hoplite\body_pikeman_rest\*`. It verifies every
existing installed file against `installed.json`, checks atlas hashes, PNG decode,
slot coverage, scale and team mask, then backs up the complete prior plugin and
receipt. Every other file, including Border Rider and Lord, is copied from the
verified installed package and checked against its original hash. Config is retained.

Before deploying, finish the 256-frame atlas at
`out\hoplite_rest_8f_darker_candidate\units\Hoplite\body_pikeman_rest`, review all
eight facings at game size, and build the DLL from the reviewed directional rest
source. Run `dotnet build runtime\preview\ByzantinePreview.csproj -c Release` and
`dotnet run --project runtime\preview\checks\PreviewChecks.csproj -c Release` from
the repository root. The installer checks the assembly identity and new hash but
does **not** itself prove the source or tests are approved; record the build/check
result before running it.

The preflight is read-only and may run while the game is open:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\install_hoplite_art.ps1 `
  -OnlyRest `
  -RestAtlasPath runtime\preview\out\hoplite_rest_8f_darker_candidate\units\Hoplite\body_pikeman_rest `
  -RuntimeDllPath runtime\preview\bin\Release\net481\ByzantinePreview.dll `
  -AllowRestExpansion -DryRun
```

After the game closes, use the same command without `-DryRun`. The installer
checks the game process again immediately before moving files. It never launches
the game. The receipt stores the new DLL and atlas hashes, source paths and
backup location. Use `runtime\preview\rollback.ps1` if in-game QA fails.

Test the installer without changing the real game:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\checks\test_rest_runtime_install.ps1
```

That fixture tests a rejected incomplete atlas, a dry-run with zero writes, a
successful selective swap retaining representative Hoplite/Border Rider/Lord
files, and fault-injected post-move rollback. Its fake 256-frame atlas repeats
the old pose to test packaging only; it is deleted after the test and must not
be used as production art.
