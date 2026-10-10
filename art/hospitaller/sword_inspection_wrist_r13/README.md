# Inspection Wrist R13

Latest author: "Not bad, but he needs to turn his wrist inward, so he can see
the flat of the blade". Narrow correction to R12 eight-second inspection idle.
Source R12 commit `aced34a282`; body_d scene SHA256
`c3506b97fdb1463efbbde8525f2443be162aff7263682bdb17fb6056b4883cd4`.
R11 static appearance approval remains scoped. R12/R13 complete idle approval
is pending, not inferred from "Not bad".

New action allows only right-hand native rotation and corresponding blade-aware
head/neck gaze. R12 arm/elbow/spine/feet/shield motion, source mesh/materials,
fingers and physical native hand-relative sword mount are protected. Turn eases
in during raise, holds during inspection, eases back during lowering; source
rest pose and eight-second timing return exactly. No independent sword roll.

Private root: `%LOCALAPPDATA%/Temp/hospitaller-sword-inspection-r13-20261009`.
All new native candidates and outputs use distinct directories. Scripts reuse
immutable R12 native bake/render/composition/audit implementations, rather than
modifying earlier receipts or duplicating their entire pipeline.

Reproduce with Blender5.2 headless, `--python-exit-code 1`, script args after `--`:

1. `revise.py --source R12/body_d/inspection_precloth.blend --out ROOT/body_d --selection ROOT/body_c/probe.json`.
2. R12 `bake_cloth.py --source ROOT/body_d/inspection_precloth.blend --out ROOT/cloth_a --guided --wind-strength 5`.
3. `audit.py --source ROOT/cloth_a/inspection_frozen.blend --out ROOT/audit_b.json`.
4. R12 `render_idle.py --source ROOT/cloth_a/inspection_frozen.blend --out ROOT/views_a --gpu --trim --persistent --samples 32 --size 360`.
5. Bundled Python `compose.py --raw ROOT/views_a --out ROOT/media_a --publish C:/Users/danjo/Downloads`.

The40-degree blade-face criterion means at least76.6 percent visible broad-face
width along the projected eye direction. It is an action-specific screening
measure, not anatomical science or author approval. Native35deg wrist bend,
75deg wrist twist and the complete original guard remain unchanged.

No sprites/runtime/config/live-install writes, game launch or desktop control.
Full bank, other shield motion, rights clearance, export and game remain open
under X-ORDERS-03. Known R12 lower cloth contact/loop debt is separate, not
declared fixed by a wrist or pixel check. See manifest/visual review for actual
candidate results; FAILURE_REVIEW retains stopped trials.

Original R12 complete action stays in its unchanged source file, not implicitly
in the R13 single-action candidate. The comparison appends that exact action
into the disposable audit session only. The stopped audit A completed all native
checks before the comparison inventory error; B reuses its SHA-bound actual
report with `--native-report ROOT/audit_a.json` and reruns the saved motion/face
comparison on the same unmodified candidate. A fresh full audit omits that flag.
