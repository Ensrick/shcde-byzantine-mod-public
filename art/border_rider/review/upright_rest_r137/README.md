# Border Rider R137 — upright relaxed spear and lift

PROPOSED 3D review only. No sprite export, installation, game launch or desktop
control. The source, other actions, approved R135 saddle fit and R136 equipment
bank remain unchanged. The author has not approved this revision yet.

## Review

- `lift_equipped_r137.gif` / `.mp4`: complete 1.5-second lift, followed by one
  second of native cloth settling in the ending pose.
- `relaxed_equipped_r137.gif` / `.mp4`: complete 10.667-second upright rest loop.
- Matching `_phases_r137.jpg` files show the motion at fixed quarter, side and
  game cameras. These are native Blender frames with production materials.

The spear rises from the existing level carry, using the shoulder, elbow,
forearm and wrist together. Its tip takes a small inward arc so the butt passes
outside the riding quiver, then settles nearly vertically, just forward of it.
The original hand-channel attachment and all forty finger poses are unchanged.
No fingers, mesh, skin weights, materials or arm translations were edited.

The native full-body seated rider/horse idle continues during the lift. The new
rest loop begins at its forty-fifth source phase, so the lift's ending body and
horse pose join that loop's beginning. The existing attentive pose is separate
and unchanged. Original motion actions remain in the saved native scenes.

## Method and evidence

`inputs.json` freezes the original R136 relaxed scene and the allowed changes.
The mounted idle derives from the existing complete Quaternius shared-rig seated
motion. The lift is a local target-driven whole-arm adaptation; a human-authored
mounted spear-lift clip is not claimed. The original Quaternius assets are CC0.

`arm.py` uses the installed R44 native shoulder/hinge/forearm/wrist controls.
Their source limits, translation and scale locks remain active. Its optimization
workspace includes the source wrist angle and stays inside the native bounds.
The script solves the actual palm and shaft targets at every native lift frame,
then checks the saved between-key motion. Angles interpolated between a few
reachable endpoint poses did not preserve the intended quiver clearance; those
failed trials and their exact scripts/logs are retained in `INCIDENTS.md`.

`build.py` checks 91 lift and 641 rest whole/half phases for the original fingers,
rigid palm mount, unchanged arm lengths and spear intersections against the
actual armor, horse, shield and quiver surfaces. `verify.py` independently
reopens both native scenes and checks protected model/action data, full-body
source basis, horse motion and the lift-to-rest body/horse join. Its source
identity matrix/channel roundtrip is measured separately: native float32
decomposition does not establish bit-identical raw source FK. The original
failed raw-FK check and its measured residual are retained, not called a pass.

The lift cape is a fresh native gravity bake with zero wind/noise, three seconds
of settling and one second of ending hold. Its actual simulated ending is the
new idle's starting pattern, because the old level-lance cape failed the
unchanged 90 mm fit guard on the raised arm. The idle uses six fresh complete
cycles and the existing explicit adjacent-cycle 3D loop fitting. These are
separate cloth simulations: the native body/horse join is checked, but a seamless
cross-action cape join is not claimed. Loop fitting and any measured cape/armor
surface residuals are disclosed in the receipts.

`audit_cloth.py` checks the saved frozen model records, actual cape/equipment
surfaces and both saddle-strap endpoints at every whole/half preview phase.
Native cloth checks cover armor, arms, horse, spear, quiver and shield. Numerical
checks are scoped samples, not proof of universal human anatomy or continuous
collision freedom. Author review, all coat/shield variants, eight sprite facings,
native action assignment, sprite export and in-game acceptance remain open.

## Reproduce or continue

1. Verify `inputs.json` and source hashes. Use a new review revision; scripts
   refuse to overwrite native candidates. Preserve the original failure records.
2. Run `build.py` using the R136 native relaxed scene through the repository's
   hidden headless Blender wrapper. The explicit palm/shaft keys and native arm
   controls are in the script. Run `verify.py` after both native receipts exist.
3. Run `run_cape.ps1 -Kind lift`, then the relaxed capture. For the relaxed seed,
   `cape_stage.py refit_seed,relaxed` uses the verified lift-ending native cloth.
   Never enlarge the fit/contact guards to accept the old seed.
4. Run `cape_stage.py loop_last,relaxed` only after the six-cycle bake succeeds.
   A failed contact check must stop. Existing cycle probing can investigate
   another adjacent cycle in a separate retained trial.
5. Run `finalize.py`, then `audit_cloth.py`. Render with
   `render.py -- equipped,lift` and `render.py -- equipped,relaxed`; compose the
   corresponding native frames using `compose.py equipped KIND`.
6. Inspect complete motion and the phase sheets before promotion. The manifest
   binds shown media and saved candidates. Approval, export and installation are
   separate states. Do not replace the attentive/other actions with this rest.

Agent: Sol (ChatGPT Codex), 2026-10-08.
