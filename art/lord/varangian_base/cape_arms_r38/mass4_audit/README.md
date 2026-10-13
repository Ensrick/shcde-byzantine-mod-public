# Mass4: completed five-phase saved contact observation

Exact saved candidate:
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1/Lord_R38_Tailored_Cape_Walk.blend`,
SHA256 `48a17bb7d19b54ff79c5eed3bf10ffa7efc32eec2268e84d497da9a8f59befe0`.
Source remains certified arm-v2 `33d6584…1c04`; the flat V5 input is unchanged.
`FREEZE.json` binds the completed native/source/build/setup/raw/actor hashes
and the scoped probe before dispatch. No earlier frozen audit or source was
edited. The probe is a separate copy of the proven V3 five-phase observer.

The headless job exited 0 with 43.922 seconds of work. Loading was allowed
separately under a 600-second external bound; work had its own 90-second cap.
At frames 240, 270, 300, 330 and 360, every one of the 34 native collider
surfaces plus five additional nonempty actor surfaces was actually tested
against the complete 2 mm shell, both sheets and rim: zero measured body
crossing pairs. All 41 original actor IDs stayed in each source-phase hash.
The original empty donor IDs `Male_Peasant_Feet` and
`Varangian_Armour_Torso` were explicitly **NOT CHECKED**, not clearance passes.

There were four actual shell self-crossing triangle pairs at frame 330, near
world position `(-0.251, 0.350, 0.879)` metres. These are **one local boundary
fold**, represented by two sheet triangles (1801/4430) crossing two rim
triangles (5388/5389), not four remote folds. The sheet's source face 1801 has
vertices `[888,153,864]`; the rim is boundary edge `[154,155]`, owned by source
face 1802 `[154,155,864]`. The parent source faces share vertex 864. The probe
excludes triangles sharing their actual original vertex IDs, so that rim does
not carry the parent's 864 and is tested. Actual intersection coordinates
are preserved in `FRAME_330.json`; this distinction prevents a misleading
claim of distant material self-intersection. The native midsurface cause was
not established, and no adjacency policy was changed to hide the finding.

Saved controls observed in every sampled phase:

- `Scene.use_gravity = true`.
- `render.frame_map_old = 100`, `render.frame_map_new = 100`.

These are the final reopened saved scene's controls. They do not independently
certify the temporary native solve's controls unless those are also observed
in its own setup. The native profile's “mass4” is a fourfold solver mass
multiplier (`mass = 0.00759377` per vertex), not calibrated four-kilogram cloth.

Actual result:
`D:/CodexArtWork/Lord_Cape_Arms_R38/mass4_audit/saved_v1/RESULTS.json`, SHA256
`60a7e3782ff367741ab55ba1ea03a7f40f46af0599968fba9b60e04133c99eb8`.
An exact copy of that receipt and frame 330 is preserved here. All native and
source inputs stayed unchanged. No source recapture, scene save or Cloth
solve was performed by this audit.

Only five integer phases were tested. Continuous/half/other-phase contacts,
coplanar/inside-volume contacts, shared-vertex self adjacency, full 121-frame
clearance, complete clothed-scene typed preservation, loop closure, natural
drape and author acceptance remain separate. Root decides whether complete
contact sampling is useful after inspecting the candidate's actual pixels.
