# Hoplite helmet metal: isolated review candidate

The author asked for the Hoplite's iron helmet to read a little shinier, closer to the Vanguard. This is an **uninstalled, material-only** preview. It keeps the approved B3 model, helmet geometry, iron texture/base colour, mail aventail, every action, camera, lights, scale, shadow, and team mask unchanged.

## Material source and setting

In the approved uniform-scale Hoplite blend, object `Byzantine_Fitted_Helmet` slot 0 (`helmet_iron`) has **metallic 0.70, roughness 0.48**. Slot 1 (`mail.001`) has metallic 0.45, roughness 0.70 and remains untouched. In `art/outfits/outfit_vanguard.blend`, the Vanguard's corresponding `Sol_Vanguard_Helmet` is **metallic 0.88, roughness 0.26**. The candidate sets the Hoplite's iron slot to **metallic 0.82, roughness 0.36**, a conservative step toward the Vanguard. It changes neither the colour nor the texture.

`render_candidate.py` opens the normal approved base through the existing sprite renderer and gives **only the in-memory helmet object** a copied iron material in object slot 0. It never saves the source blend. Source blend SHA-256 at review: `7da826f551e5e2859bbedec744caa57f51461210426a79d30a64e22b63fd8c54`.

## Review

- [`helmet_shine_native_four_facings.png`](helmet_shine_native_four_facings.png): current and candidate idle frames at **one image pixel per native sprite pixel** for facings 1, 3, 5, 7. The checker is only the review backdrop.
- [`helmet_shine_detail_nearest_5x.png`](helmet_shine_detail_nearest_5x.png): facing 3 helmet enlarged by nearest-neighbour solely to inspect the highlights.

The difference is **subtle at native size**, but the side-front metal highlight becomes cleaner and brighter. It does not appear harsh or whitewashed. In each facing, 100–116 pixels changed by more than two RGB levels, maximum channel change 32–43/255. Every such pixel lies in the helmet crop (`x 170–209, y 145–177` on the 384 px canvas). Finished alpha and team masks are byte-identical; projected shadow geometry, camera, lighting and geometry bounds are identical. All eight sample renders had no canvas-edge clips. The author's in-game judgment is still needed before this is applied to a full atlas.

To reproduce from the repository root, run `py -3 art/hoplite/sprites/candidates/helmet_shine/run_candidate.py`. It uses Blender 4.4 headless with two threads and below-normal process priority, renders the same four facings under the approved `hoplite-b` light rig at 64 samples, finishes them with the production finisher, and checks the comparisons. Generated configs, logs and raw frames remain local in ignored files. `make_config.py` holds the exact candidate values; `make_preview.py` enforces the isolation checks. This wrapper is for review only; promoting the material to all production frames would require an explicit renderer change after approval.
