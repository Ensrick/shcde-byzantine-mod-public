# Finite native-buffer composition comparison

This executable links the actual production `NativeLayer.cs`, not a rewritten
compositor. It reads the saved native packets from `cache_probe.py` diagnostics,
then compares all13,248 sampled style/finish/coat/shield/palette combinations at
phases111/112 and facings0/2/4/6. Projected-shadow input is zero. It is not a complete
action, shadow, game or author-acceptance test.

Build with child-only `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false` and
`DOTNET_GENERATE_ASPNET_CERTIFICATE=false`, one MSBuild node, node reuse and shared
compilation disabled. Run the resulting `CompositionChecks.dll` with three
arguments: baseline packet directory, candidate packet directory, and a new JSON
result path. Preserve failures and source/input hashes. Review output extents,
mask changes and color differences; a hash mismatch alone does not identify a
material/pose change or a cache effect across independent render processes.
