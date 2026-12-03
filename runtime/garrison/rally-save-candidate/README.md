# Garrison rally save candidate (Codex garrison-rally-save-candidate-1; versioned, not wired in)

GarrisonRallyDestinations stores rally targets per owner slot, origin Garrison GlobalId and offer key,
matches units to their origin through GarrisonIdentityStore, re-checks live owners and map bounds before
returning a saved tile, and refuses malformed save input without touching the current state (32,000
destination limit for both read and write). No save handler is registered, nothing calls it, and the
file is not in StrongholdStaticPreview.csproj, so the plugin build does not include it.

CODEX_README.md is Codex's own note (folder prefixes replaced by placeholders): it lists the native
admission work a live caller still needs (training-tile origin from inside the SDK RouteRallyCore lease,
stock path rules, the preserved draft rally save format).

Checks: GarrisonRallyDestinationChecks.csproj links the real GarrisonIdentityStore.cs through
`-p:GarrisonIdentitySource=<path>`. Codex's run (cpu-runs garrison-rally-save-134-1) passed 4/4 against
identity-store blob 8f01ce1be (also main's blob when this was versioned); see MANIFEST.json.
