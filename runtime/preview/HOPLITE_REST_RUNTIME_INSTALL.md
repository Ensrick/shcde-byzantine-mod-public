# Directional Hoplite relaxed-idle install

The original Hoplite rest used 32 front-facing frames. The directional version requires
a matching runtime DLL and 256 normal atlas slots (32 phases × eight facings). Never
install the new atlas alone: the old DLL has a 31-slot maximum and rejects it. After
the 256-frame version is installed, the same route can update **only the DLL** when
the supplied rest atlas is byte-identical to the installed one. Any changed rest art
is rejected in this mode.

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

For a DLL-only refresh, review the built source and verify the rest candidate is
exactly the installed atlas. The dry-run reports `0 changed/new` atlas files when
that is true. The game may append generated config defaults at the next launch.
The installer accepts only the exact default `[Hoplite]` (`MovementTrace=false`,
`LadderMode=Off`) or `[Editor]` (`BroadCheer=false`) blocks, and only when removing
those blocks in memory reproduces the prior receipt SHA-256. It never rewrites
the config; the new receipt records the current hash. Any other config edit stops
deployment.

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

## Replace only the 256-frame rest art

Once the directional runtime and complete 256-frame rest are installed, a visual
revision can be deployed without changing the DLL or any other unit. Use the
reviewed B5 atlas as the candidate. This mode refuses a 32-frame installed rest,
any missing or alternate slot, and changes to other tracks:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\install_hoplite_art.ps1 `
  -OnlyRestArt `
  -RestAtlasPath runtime\preview\out\hoplite_rest_b5_lateral_candidate\units\Hoplite\body_pikeman_rest `
  -DryRun
```

When the game is closed and the preview is approved, omit `-DryRun` to install.
The script validates the whole current receipt, records a backup of the full
prior preview folder and receipt, and verifies that the DLL, Hoplite main/alert/dig,
Border Rider, Lord and all other installed files keep their prior hashes. A
failed swap restores the original plugin and receipt. It never modifies the
game's config; any exact generated default addition is recorded in the new
receipt after verifying the prior config hash can be reconstructed.

Test the installer without changing the real game:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\checks\test_rest_runtime_install.ps1
```

That fixture tests rejected incomplete or changed art, exact BepInEx default
additions versus an unexpected value edit, a dry-run with zero writes, a 256-frame
DLL-only refresh, the original 32-to-256 upgrade, and the B5 art-only swap. It
verifies retention of Hoplite main/alert/dig, Border Rider, Lord, DLL and config
hashes, and fault-injected rollback for both runtime and art-only swaps. Its fake
32-frame old atlas is only a packaging fixture and is deleted after the test.
