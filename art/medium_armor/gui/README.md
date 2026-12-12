# Approved Medium armor GUI assets

Author-approved R3: "Excellent, use that" (2026-10-02).
Use `medium_armor_normal.png` and `medium_armor_hover.png` as the 100x100
GUI sources. The `_50.png` files preserve the reviewed display-size exports.
`MediumArmor.Resources.xaml` supplies the existing shared resource keys;
the integrating asset provider must resolve its relative PNG references.

These are exact copies of the reviewed R3 icons, not new renders. They depict
the torso with matching shoulders, fully framed. `manifest.json` records the
source scene, review assets, output hashes and author verdict. No native game
pixels are included. GUI layout and live resource integration are separate.

Source: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Modified for a torso-only GUI presentation with mirrored shoulders.
