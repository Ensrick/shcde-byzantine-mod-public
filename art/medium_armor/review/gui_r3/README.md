# GUI R3 — matching shoulders

**Approved, 2026-10-02:** "Excellent, use that". The 18-degree normal/hover
icons are the selected GUI appearance. Exact approved PNGs are frozen in
`../../gui/`, with hashes in `../../gui/manifest.json`. Approval covers this
appearance; game integration remains separate.

1. Author: "There's a loose bit hanging from the left arm, right side of image."
2. Author: "Can we keep it nice and symemetric".
3. Keep the existing torso-only and no-cropping constraints; GUI correction only.

Source checkpoint: `local_blends/medium_gui_r2.blend`, SHA-256
`600c7fd1e86dc48959f12f2ccc5bf3a2c2ec126b77bb36852f8d11d25805c365`.
The image-right part is `Medium_Armour_Shoulder_Left`: 186 vertices/329 faces,
extending down to source-local z=1.13699, versus 1.19524 on the other shoulder.
The nonzero selection was rendered and inspected before editing:
`selection_left_shoulder.png` and `selection.json`.

`render_gui_r3.py` replaces only that shoulder in a separate GUI candidate
with an X-mirrored copy of the tidier right shoulder. Both now have 181 vertices
and 323 faces; maximum reflected vertex difference is 0. Winding is reversed
after mirroring. UV corners compared by vertex id and material assignments
match the donor shoulder. The chest, opposite shoulder and hidden world-art
mesh/UV hashes are preserved, as is the source file. Total visible vertices: 989.
Materials and lighting are unchanged; front/quarter views use R2's cameras.

Inspected the matched before/after, front, side, back and three-quarter renders,
100px/50px normal/hover icons and updated static GUI panels. All model vertices
stay within the padded camera; output alpha borders are clear, and normal/hover
alpha is identical. These establish the stated local geometry/image properties,
not author approval by themselves. The subsequent author verdict above approves
the R3 appearance. No install, animation,
carry/rack change or browser interaction re-test in this round.

Review: `before_after.png`, `turnaround.png`, `icon_views.png` and
`../../_native/gui_r3/gui_first_look.png`. HTML: `../../_native/gui_r3/index.html`.
Candidate scene: `local_blends/medium_gui_r3.blend`. Receipts:
`gui_r3_render_receipt.json`, `gui_r3_icon_receipt.json`, `gui_r3_layout_receipt.json`.

Human-authored source: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
