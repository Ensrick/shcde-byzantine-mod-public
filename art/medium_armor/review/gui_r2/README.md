# Medium armor GUI R2 — torso and shoulders

Superseded for current review by R3: the author requested removing the loose
image-right shoulder piece and matching both sides. This remains the R2 checkpoint.

Author: "Excellent, for the medium armor render, we only need the toros and shoulders and it can't be cropped".
R1 direction is accepted with this bounded correction. R2 appearance awaits
author review. The existing GUI layout and all approved world-art candidates
are preserved. Nothing installed.

`render_gui_r2.py` opens `local_blends/medium_gui_r1.blend` and displays the
existing approved chest-only piece plus both complete shoulders (994 vertices).
The rack skirt and lining are hidden. This reuses the human-authored Nordwar
lamellar source documented in R1; no new geometry or UV editing is performed.
The source file and selected geometry/UV hashes are preserved in
`gui_r2_render_receipt.json`. R1 lighting and materials are reused.

Camera framing fits every evaluated vertex with at least 10% margin in both
front and 18-degree views. `finish_gui_r2.py` downsamples the full 400px canvas
to 100px and 50px, without image cropping. It retains the existing bounded
interior sharpening, small shadow and hover treatment. Normal/hover alpha is
identical and all delivered icon states have fully transparent outer borders.
Actual pixel margins are recorded in `gui_r2_icon_receipt.json`.

`preview_gui_r2.py` reuses the accepted R1 GUI layout with the new icons.
It writes separate outputs and a separate receipt, preserving the R1 checkpoint.
`MediumArmor.Resources.xaml` retains the same icon keys and relative filenames.

Both raw views, the 100px/50px icon states and native GUI panels were visually
inspected. Browser verification: all 23 images loaded, nine inventory buttons,
57px production button and no console warnings/errors. Unchanged production
interaction behavior was previously checked in R1; it was not re-tested here.
This is a local art/layout preview, not in-game renderer validation.

Review: `../../_native/gui_r2/index.html` and `browser_preview.jpg`.
Art-only proof: `icon_views.png`; full-detail render: `quarter_raw.png`.

Source: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
