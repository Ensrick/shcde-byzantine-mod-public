# Medium armor GUI — R1

Superseded by GUI R2 for the icon: the author liked the direction but requested
only the torso and complete shoulders, without cropping. Layout is preserved.
See `../gui_r2/README.md` for the current review; this remains the R1 checkpoint.

Author: "Great, that's all the art assets, for in-game. Let's do the GUI next."
This accepts rack R4 and moves the appearance review to GUI. Preserve the
approved Nordwar armor and all accepted world-art candidates. Full carry
sequence assembly and game integration remain tracked separately.

## New GUI art

`render_gui_r1.py` loads approved `local_blends/medium_rack_r2.blend` read-only,
SHA-256 `2b4158b45f33457e6db7f0a2eebb12bf8cb186d6cbd23fab630a54606d80f7fb`.
It keeps all four visible garment meshes (1,432 vertices), shoulders, full
original skirt, UVs and approved materials. It changes icon presentation only:
front/18-degree orientation, an orthographic GUI camera and soft studio lights.
The separate candidate is `local_blends/medium_gui_r1.blend`.

Human-authored source: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No geometry from
the rejected procedural lamellar icon is used.

`finish_gui_r1.py` preserves proportions, fits the garment to an 82px height
on a transparent 100x100 canvas and adds a small shadow. The existing bounded
interior sharpening pass uses amount 0.65, gamma/saturation 1. Hover brightens
the garment by 1.16x + 2, while preserving exact normal/hover alpha and shadow.
`medium_armor_normal.png` / `medium_armor_hover.png` are the proposed shared
icons; `_50.png` files are display-size proofs. `icon_views.png` also shows
the frontal alternative. `MediumArmor.Resources.xaml` is an uninstalled
resource dictionary with relative PNG references; asset provider integration
must resolve those paths. XML syntax and referenced files were checked.

## Native GUI fit

The installed `HUD_Buildings.xaml` and `UI-MasterAtlas.xaml` are the source
for dimensions and reference keys. `extract_gui_reference.py` reads the
installed UI atlas and extracts 72 reference crops; manifest hashes are in
`../../_native/gui_reference/manifest.json`. Original game pixels and all
derived native UI composites remain in ignored `_native/`.

- Native inventory crops are 100x100 displayed at 50x50. R1 adds Medium
  between Leather and Heavy, retaining all eight native goods. Nine icons
  fit at x=20+52i on the original 800x170 panel. The market icon sits at
  (494,29), separate from the inventory row; icon/count overlap is checked.
- Native production selectors use 114px crops displayed at 57px. The local
  prototype copies only the native button border, replaces the weapon-bearing
  center with native parchment, and places the armor icon inside. A gold
  outline marks the selected state. Native-derived button PNGs stay ignored.
- Armorer current production and next choice are separate in the interactive
  preview. Selecting Heavy during a sample Medium batch leaves current
  production as Medium until sample completion. No quantity/yield is awarded.
- Player-facing name is **Medium armor**. No price, yield or duration values
  were newly approved. The sample inventory is illustrative and not game data.

`preview_gui_r1.py` builds native-size PNG panels and a self-contained HTML
preview. Text uses Arial/Segoe UI approximations; this is not a screenshot
from the game's Noesis renderer. It is a concrete GUI layout/art candidate,
not a live game resource or implemented production transaction.

## Browser verification

Checked through the Codex in-app browser on 2026-10-02:

1. Heavy selection keeps the current Medium batch and displays Next: Heavy.
2. Complete sample batch changes current production to Heavy and clears Next.
3. ArrowRight from the Heavy radio selects Medium and queues Medium.
4. Zero and 9,999 Medium stock values update and fit; icon focus/click updates
   its readout/highlight. The preview is restored to Medium and 12 stock.
5. All 23 images loaded; nine stock buttons present; no browser console
   warnings or errors. Main panels and icon-size comparison inspected.

Proof: `../../_native/gui_r1/browser_preview.jpg`. Entry point:
`../../_native/gui_r1/index.html`; still: `gui_first_look.png` in that folder.
Icon and layout receipts are `../../gui_r1_icon_receipt.json` and
`../../gui_r1_layout_receipt.json`. GUI author approval is pending.

No game launch, installed asset change, native stock-array extension, live
ViewModel binding, market transaction or resource accounting was performed.
Those integrations must use the Medium ledger rather than a fabricated
native goods index. Runtime dependencies remain in
`runtime/economy/MEDIUM_ARMOR_RESEARCH_2026-10-02.md`.
