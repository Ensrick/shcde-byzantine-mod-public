# R9 — native production-button audit

The author questioned the selected artwork. The prior preview used an extracted
N001/N002 outer frame, a pasted HUD parchment rectangle and an authored flat gold
outline. Calling that treatment native was too broad. It also brightened hover,
while native workshop production radio buttons use identical normal/hover images.

Read-only inspection of installed `BTN_RADIO_Image.xaml` and `HUD_Buildings.xaml`
confirmed Sprite3 is used for both pressed and checked states. Blacksmith swords
use N001/N001/N002/N001; maces use N003/N003/N004/N003.

The remaining N017/N018 sprites are actual empty raised/selected buttons.
`extract_gui_r9_reference.py` extracts them from the installed UI-MasterAtlas.
The source asset, atlas XAML and original reference crop hashes were verified.

R9 uses these unmodified backgrounds, identical production normal/hover images,
and a custom thin warm-white contour with soft gold glow matched to the native
sword/mace references. The outline is authored; it is not an extracted Medium
outline. Standalone inventory hover is a different native convention and remains
unchanged. R8 model/camera and normal armor pixels are preserved exactly.

Local comparison: `../../_native/gui_r9/native_comparison.png`. Both native sword
and mace pairs in that image are unmodified extracted artwork. Visual review
completed. Preview only; no installation or live game check.

Before delivery, the author requested restored shoulders and new camera variants.
The corrected button treatment carries forward into R10.
