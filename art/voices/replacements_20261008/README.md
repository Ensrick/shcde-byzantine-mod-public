# Failed-order voice replacement bundle 2026.10.08.1

The author supplied nine new takes and requested that they be wired into the
game on October 8. These replace M4 for all eight Byzantine units and Sentinel
ATKNT. The two new Sentinel takes use Theos by the author's choice; the original
Sentinel voice remains unidentified. Vanguard is Yiannis (the author's Yannis),
and Varangian is Olaf. Individual file hashes and transcriptions are in the
[intake](../VOICE_REPLACEMENTS_2026-10-08.json).

Each new command take matches the median of its family's existing M1/M2/M3/M5
mastered replies. Mastering retains the new recording's exact decoded frame
count, with a 192 kHz peak limiter and a true-peak ceiling of -1 dBTP. There is
no trimming, speed or pitch adjustment. The other 170 recordings keep their
existing WAV and decoded PCM hashes, including recruitment, disband and moat
refusal recordings. The [manifest](manifest.json) freezes all 179 masters, the
nine raw sources and gains, and the eight installed baseline-bank hashes.

`art/voices/replace_invalid_orders.py rebuild` reconstructs all eight DAT/JSON
banks from those frozen masters. It verifies every PCM payload, the protected
170 hashes, clipping, source frame counts and exact raw-plus-gain reproduction
of the nine changed WAVs. The existing production C# voice checks separately
validate the closed native mappings, parsers and malformed-bank rejection.

`runtime/build_invalid_order_voices.py --source-ref <commit> --game <game>
--output <fresh directory>` exports committed inputs, builds the banks and the
two voice-check projects, and emits `bundle/new-files.json`. Deploy that bundle
through `tools/abi/install_abi_migration.py` after a fresh official dependency
currency check. It requires the game closed, a free install lock, exact baseline
hashes, backup and whole-install ABI checks; it records a rollback receipt.
Only the eight voice DATs are replaced. Runtime DLLs, custom-unit identity,
stock speech, sprites, gameplay, combat sound effects and settings are preserved.
The bundle has its own version; existing plugin DLL versions are unchanged.
`runtime/rollback_invalid_order_voices.py --game <game> --dry-run` validates
the current banks and their prior backups. Without `--dry-run`, it restores the
eight prior banks under the shared install lock with whole-install ABI checks.
Use this bundle-aware route: the legacy ABI rollback's new-file path removes
upgrades instead of restoring their saved originals.

The roster mastering workflow and Fire Siphoner/Cataphract conversion workflows
read the pinned replacement sources so later processing retains these takes.
Historical source and install receipts remain historical. The current correction
is tracked separately and requires the author's listening/failed-order verdict;
data/parser checks do not establish actual in-game voice triggering.
