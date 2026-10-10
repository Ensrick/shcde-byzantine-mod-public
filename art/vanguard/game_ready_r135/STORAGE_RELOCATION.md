# R135 staging relocation

The export drive fell to about 12 GB free while unrelated work continued.
Only this release's exporter and active finisher were stopped. No game or
unrelated process was touched.

The owned `vanguard-game-r135` output folder moved from the art drive into
`C:/CodexArtWork/vanguard-game-r135`. All 52,700 original files (3.2794 GiB)
were inventoried before moving and independently verified afterward: identical
file set, sizes and SHA-256 hashes. The original drive rejected creation of a
junction. No junction is assumed to exist.

After that verification, only the plan's output field and the build record's
source/DLL/info path fields changed. Original records remain in
`relocation_originals`; source-scene hashes, provider hashes and candidate DLL
and info hashes remain unchanged. Relative raw/finished frame records need no
change. The one-worker coordinator resumed from verified completed banks.

Detailed inventories and verification receipts remain in the output folder.
This relocation is storage maintenance, not an appearance or animation edit.
The game was still 0.1.60 and untouched at resume.
