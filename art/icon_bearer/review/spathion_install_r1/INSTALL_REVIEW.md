# Spathion release review (Sol, self-audit)

The author approved the equipped R3 sword/sheath and requested integration with
the previous sword's behavior. Approval of its static fit is distinct from
review of the exported actions and acceptance in game.

| Requirement | Production evidence |
|---|---|
| Exact approved gear | R3 scene SHA and derived rigid meshes in `asset.json`; unchanged shared asset and source scenes |
| Same hand/hip attachment | Swap `.data` on original objects; preserve parent, bone, basis, inverse, action, visibility and modifiers |
| Same deaths | Visible keyed sword plus hidden baked sword-helper meshes replaced; original mesh-local coordinates agree within 0.001 mm; original drop keys/visibility retained |
| Same motion and cloth | All eight source scenes remain hash-identical; no saved scene, rig, key, native cloth collision helper/settings, cache or timing change |
| Same gameplay | All 108 compiled methods, 27 types and field contracts match installed 0.1.6; only 0.1.7 metadata/startup version label changes |
| Complete presentation | All existing 10 blocks, phases, facings and movement alternates exported; pack readback and dedicated atlas checks |
| Team color/shadow | Existing 3D material mask, neutral palette, full mask strength and geometry shadow; new metal/leather is not team-masked |
| Same units/config | Only Icon Bearer banks and controller version files written; whole plugins/config hash comparison |
| Safe deployment | Committed proof, fresh official whole dependency bundle, whole-install ABI before/after, game closed, shared lock, journal, backup/readback |
| Shared receipts | Isolated real-Git regression preserves different foreign HEAD/index/live rows and staged files; only Icon Bearer row set changes |

Export incident: relative Blender output path failure is preserved in `smoke.log`.
Absolute-path repeat succeeds without changing the shared renderer. The approved
asset/pose was not revised as a workaround.

The former full controller installer pins exact old thrust pixels; it is not
reused for a gear replacement that intentionally redraws both attack banks.
The scoped bundle installer replaces the base, attacks and Cheer together,
checks slot sets against the actual installation and keeps all timing methods.

No third-party dependency is updated. Pre-existing ABI native-site warnings are
recorded, not presented as newly resolved. No gameplay activation, rendered
preview or passing offline check is described as author live acceptance.

Review coverage: complete-action phase/facing geometry and atlas checks plus
representative sprite/contact sheets and motion clips. This is not a new
anatomical certification or a fresh cloth simulation. The old collider/cache
shape for native cloth remains the original one; the gear swap follows its
approved motion. Hidden rigid-body sword helper mesh pointers are substituted;
their baked cache is retained and the 48-phase death audit checks its output.

Author checks after install: hand fit during idle/walk/cut/thrust/Cheer, sheath
at the belt and sword drop in both death types. Existing attack cadence, pace,
size, aura and voices should remain as before. Melee audio remains open I-09.

Death-cache audit: both keyed visible drops have no rigid body; hidden `_RB_Sword`
helpers retain active baked simulation. All48 sampled death phases preserve
every visible object matrix, every rig bone matrix and every visible non-gear
evaluated vertex buffer exactly. See `death_cache_audit.json`; no rebake/save.
