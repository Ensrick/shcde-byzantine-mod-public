# E-03 failed live review and clean spear preview — October11

**PROPOSED artwork; not installed or accepted.** The October10 installed bundle
2026.10.10.1 is **FAILED live review**, not pending acceptance. Keep its receipts
immutable as installation history; the latest defect/work-item status is open.

Author: “The icon for the Byzantines is messed up. It seems the changes to make
it highlight like the original menu entries didn't work. It also looks less
clean and simple. It has a bunch of pixelated details along the shaft of the
spear and the spear on the icon is bleeding over the edge a tiny bit. I need
previews of it alongside the other icons”.

## Confirmed failure in the old correction

The old renderer kept the alpha plane identical across normal, hover, selected
and disabled states. Its regression explicitly protected this equality. The
native tabs use an outward soft halo: Crusader hover/selected alpha differ at
1900/1761 pixels; Bedouin at1966/1857. The installed icon differs at0/0.
Recoloring an inward edge cannot reproduce this transparency effect.

The old spear came from a resized photo, with a threshold/compositing mask
which preserved rough wood-colored pixels beside the shaft. Numeric mask tests
did not establish a clean small-icon appearance. The author rejected the result.

## Proposal and complete review

`preview.py` draws a continuous gold shaft and compact leaf-shaped head, with
restrained board shading and a geometrically measured margin inside the shield.
The complete high-resolution weapon footprint stays at least3 source pixels
inside the shield. No native pixels enter any proposed PNG. Only this new
directory contains the proposed assets; the shipping assets and builder remain
unchanged pending author review.

Hover/selected use an outward translucent neutral halo and lit edge. Only the
halo alpha plane is blurred; its straight RGB stays constant. Disabled uses
70% whole-icon opacity with gold preserved, as native weapons do. The generated
state alpha differs at1043/1074 pixels for hover/selected. These are meaningful
offline regressions, not proof of live highlighting or native visual acceptance.

The read-only independent state audit inspected the actual October11 Units DLL,
not only source: correct Sprite1..4 names, Bedouin style,30x35 dimensions,
native trigger order, explicit IsChecked assignments and stock-tab clear.
No state-routing correction was justified. The Units DLL stays untouched.

## Native comparison alpha and sampler boundary

The native Unity atlas supplies already premultiplied RGB. Its actual provider
forwards the texture directly to Noesis; `TextureSource` wraps it. The mod PNG
loader instead multiplies straight RGB by alpha in `LoadImageFile`.
Native top-edge samples follow RGB proportional to alpha; unpremultiplication
recovers approximately230/219/182 across the selected halo.

Therefore `preview.py` unpremultiplies native reference pixels **before** Pillow
RGBA filtering/compositing. Leaving them premultiplied would darken their halo
twice. It applies the same2:1 BILINEAR filter to native, installed and proposed
icons at30x35, with a nearest enlarged view beside each. This is an offline
sampler approximation, not execution of Noesis or a game screenshot.

The uninstalled five-column/four-state comparison and actual-size strip live
in ignored `_work/editor-rejection-20261011/preview/`; these review sheets include
native reference pixels and are not distribution assets. `REVIEW.json` pins
the inputs, complete outputs, checks and independent audit.

## Remaining acceptance

Author review of the side-by-side proposal comes before another icon install.
After approval, bind the actual production builder to the approved revision,
export/verify committed inputs and use the guarded four-file asset installer.
All normal/hover/selected/disabled states, spear clarity/margin and stock-tab
coexistence then need the author's verdict on that installed version. E-03,
GitHub#6 and S-EDITOR-01 remain open.
