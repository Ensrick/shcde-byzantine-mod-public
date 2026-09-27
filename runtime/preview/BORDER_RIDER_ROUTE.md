# Border Rider preview route

The Border Rider uses the native Horse Archer's movement, bow shot, and melee
logic. It is a separate, saved global-unit identity: ordinary Horse Archers
retain their own art and behavior. This route is source-only until both private
atlases pass checks and the author performs in-game QA.

The carrier draws two files. GM 199 (`body_horse_archer`) is the horse layer;
GM 194 (`body_horse_archer_top`) is the rider layer. Their native tables are
sparse and must be packaged together. `BorderRiderSlots` requires 1,296 normal
plus 256 alternate horse images, and 1,168 normal plus 128 alternate rider
images, with maximum slot 1455. `PreviewArtLoader` preflights both complete
tables before `PreviewPlugin` loads either. The renderer binds both
`Chimp.sprRenderer` and `Chimp.sprRenderer2` to the same live unit ID, checks
its saved global ID before drawing either private layer, and restores native
sprites when a visual is removed or pooled.

The Garrison add-on publishes `NativePurchaseReserved` only after its native
purchase and payment verification. `GarrisonReceiptBridge` accepts the exact
`byzantine:border_rider` key with a Horse Archer carrier; `BorderRiderPlacement`
rechecks the live unit, owner, and Stone Barracks global IDs before saving the
identity. It adds no carrier-wide stat or sprite edit. The current source does
not provide a Border Rider Map Editor placement button; exposing the native
Horse Archer tool under that name would place an ordinary Horse Archer.

The art in `art/border_rider/` is a rough draft. Its private packer must emit
both `pageN.png`, `pageN_m.png`, `frames.tsv`, and `manifest.json` directories.
The horse mask is neutral brown. A 0.76-strength mask now selects the rider's
pale skirt and cloth sleeves, leaving skin and equipment neutral. Existing
native Horse Archers use coat color by unit slot and team color on the rider;
coat variants and the extreme independent aiming turn still need live QA.

After both atlases pass the exact slot checks, stage them under
`runtime/preview/out/units/BorderRider/` and run the preview build and offline
checks. `install.ps1 -Units Hoplite,BorderRider` is available only when the game
is closed; it does not launch the game. An existing BepInEx config keeps its
current `Units.BorderRider` value. In-game QA must verify one paid Border Rider
beside an ordinary Horse Archer, both layers through ride/shot/melee/death,
Garrison payment, save/reload, and recycled renderer cleanup. No such live
claim is made by the offline checks.
