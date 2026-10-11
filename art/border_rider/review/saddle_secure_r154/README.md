# R154 closer saddle-supported lance

**Source preview only. Strict contact checks fail; author review pending. No
export, runtime, installed asset, active-bank replacement or game change.**

The author rejected R153: “Too, loose. It's not secured. The butt of the spear
should be on the saddle.” Then: “Get it closer in”. The new saddle requirement
supersedes the former lower anchor beside the horse's right flank. Rejected
R153 sources/media remain unchanged and hash-bound by AUTHOR_REJECTION.json.

Three separate protected R147 actor copies cover forward `standing_aim_0` (I),
maximum right/clockwise turn `standing_aim_3` (G), and rear `standing_aim_4` (G).
Camera facing is distinct from relative shooting direction. Original209 mesh
datasets/hosts,80 materials/texture bindings,35 actions and9 evaluated actor
poses per clip are checked against the protected source. Fists, bow/shield,
horse and source body motion have not been reshaped for this correction.

## Attachment and physical limits

Actual evaluated tack component7 is the rear cantle. The support sits at its
top at reference(-0.03,0.03,1.534604)m; the butt is24mm higher inside a leather
socket, whose20mm floor and short ties contact the saddle. This replaces R153's
lower tip roughly0.69m from the rear saddle. Horse forward is-Y, anatomical
right is-X. The canonical2.76m pole remains a rigid mesh. Its axis is fitted
against actual back/gear geometry, with a saddle-fixed butt and body-guided
upper support. **This is constrained fitting, not free coupled rigid-body
physics or proof of a historical lance-carrying arrangement.** The snug torso
band is coherently surface-fitted geometry; do not call it simulated leather.

Complete fitting revealed that the original captured cape crosses the new
saddle attachment. Original cape data/keys/UV/materials remain intact, but it
is hidden in these candidate copies and replaced visibly by a separate native
Blender Cloth copy. Simulation uses actual captured body/shield/horse/tack/pole
Collision surfaces in a dedicated scene: gravity9.81, wind/turbulence0,
quality10, collision quality6,49 original sewn pins, other goals0.55,45 preroll
frames plus one warmup action cycle, then120 retained unfiltered samples.
Original subdivision/thickness, UVs and materials are reused. The raw native
end-to-first gaps remain166–210mm; settling/loop continuity still fail.

Forward G timed out during band fitting after saving its complete native cloth
cache. H reconstructs the deterministic pole fit and replays that cache with
nine protected goal checks below1µm. H's quick whole-row band projection made
visible shoulder kinks and was rejected internally. I keeps that source's pole,
cape and actors, replacing only the kinked band with full coherent fitting.
The cache does not store G's pole collider arrays, so its exact collider replay
provenance is incomplete. This is recorded, not treated as a physics pass.

## Review coverage and remaining work

Each selected saved source has a full four-second native Cycles preview from
right, rear and front-quarter cameras, whole horse/lance framing, plus close
views. Sprite lighting comes from the frozen render_config.json. Composition
only adds gray backing and labels. Every40-frame close-view sheet and the
four-phase close sheet were inspected. Exact selected media/hashes and checks
are in review_manifest.json and SELF_REVIEW.json.

Independent saved-source audits cover251 whole/half/targeted-quarter phases per
clip,753 total. Anchor and shaft-rigidity numeric checks pass. Strict contact
checks fail: cape, band and some fractional-phase pole/gear overlaps remain,
alongside deliberately contacting saddle socket/ties. All are listed without
exemptions. Passing attachment numbers is not anatomy, physics, complete bank,
historical or game acceptance. Other five stationary shots, independent moving
horse clocks, all coats/shields/layers/facings, export and live QA remain open.
U-BOR-01 stays open; prior approvals keep their original narrow scopes.

## Reproduce or continue

Use hidden headless Blender4.4 through ../rested_carry_r149/run_local.ps1, with
fresh tags and two threads. Wait for actual process exit before dependent work.
All generated scene/media destinations intentionally refuse overwriting.

1. inspect_saddle.py / probe_cantle.py record actual saddle surfaces. baseline.py
   reproduces the rejected R153 attachment failure. diagnose_blockage.py
   identifies the original cape at F's failed phases.
2. Set R154_AIM=standing_aim_3 or standing_aim_4, then run build_contact.py for G
   with an adequate runner budget. build.py is the protected-source fitter;
   cape_contact.py performs native cloth contact capture and coherent refitting.
3. Forward continuation is the preserved G0 native cache → build_replay.py (H)
   → refit_forward.py (I). The source receipts and replay checks must match.
   For a new physics-certified forward candidate, capture and bind its actual
   pole collider arrays and solve loop settling rather than claiming this gap
   closed. Keep the existing candidate and failures as evidence.
4. Set R154_AIM and R154_TRIAL to the selected clip/trial. Run audit.py, which
   reopens both source and candidate. Exit0 means completed, not contact pass.
5. Set R154_FULL=1; run render.py, then compose.py with bundled Python. Run
   render_detail.py, then compose_detail.py. For I use R154_OUTPUT_SUFFIX=_I to
   preserve H's rejected media. Inspect all decoded sheets, not a GIF thumbnail.
6. finish.py binds saved-source audits, native caches, final media and verified
   copies in C:/CodexArtBackups/border-rider/saddle_secure_r154. Check its manifest
   before changing any selected source. No installation is part of this round.

FAILED_REVIEW.json preserves the observed failures and next diagnostics. Do
not solve them by warping fists/actors, painting sprites or weakening checks.
