# R98 read-only discovery and sampling limits

Initial discovery guessed config.json, period_geometry.py and
walk_steel_scene_receipt.json; read-only Get-Content requests failed with missing
paths. No scene/script/source was changed. The root failure-review guides were
read before correction. `rg --files`, the actual R96 renderer and its approved
source manifest resolve sprite_config.json, timing_probe_surfaces.py and the
actual walking receipt. Preserve these discovery misses instead of treating
filename guesses as source authority.

R96 sampled frames0,4,...124 across four repeats of the32-frame gait. This R98
diagnostic samples every native frame0..31 with one800ms gait and reports all
four candidate endpoint seams against actual source cloth/plume geometry. It
does not shorten, accelerate, re-solve or change approved secondary motion. Any
endpoint mismatch remains a production blocker, not a passed loop or permission
to install this diagnostic bank.
