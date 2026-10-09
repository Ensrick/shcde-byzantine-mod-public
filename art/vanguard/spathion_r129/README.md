# Vanguard R129: fitted Icon Bearer sword and sheath

Status: **PROPOSED static 3D review. Not exported or installed.**

The author requested the new sword and matching sheath used by the Icon Bearer,
with the gold fittings changed to match Vanguard armor. The donor is the
author-approved Icon Bearer R3 spathion fit, including its shortened hilt, not the
unfitted standalone R11 weapon. Its exact native hash and authority are checked
by `adapter.py` before import. The Icon Bearer donor remains unchanged.

The adapter imports only the weapon parts. It aligns the actual shortened wood
grip midpoint with the recorded power-grip palm socket and the actual sheath
tube mouth with the existing belt-mounted sheath mouth. Original Vanguard
objects remain hidden transform parents. It changes unit-local brass/gold
material copies to neutral steel (base RGB .26/.27/.28, metallic .90, roughness
.29); leather and blade materials are preserved. No body, hand, finger, rig,
action or original attachment transform is changed.

`sources.json` freezes the two rest inputs. Run headless Blender 4.4:

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/spathion_r129/render.py -- --out $reviewDir
python art/vanguard/spathion_r129/compose.py $reviewDir art/vanguard/spathion_r129/review
```

Set `$blender` to the installed executable and `$reviewDir` to a separate output
folder. A relocated source manifest can be supplied with `--sources`. The
renderer uses the existing Hoplite Cycles lighting and Vanguard R127 shield
adapter. It produces front, three-quarter, side, back, palm and sheath views for
the sword and javelin rests; it does not change the sprite renderer or game.

`receipt.json` records exact donor/source hashes and measured grip/mouth contact.
Original rig hashes, body mesh data, existing UV maps and mount transforms pass.
Only the shield adapter's declared additional UV data is permitted. All twelve
images were inspected locally. The saved native proposals remain at the receipt
paths to avoid another half-gigabyte duplicate; sources and recipe are retained.

Remaining gates: author appearance verdict; sheath hanger/belt contact through
motion; drawn/sheathed visibility across all approved actions; dropped weapon
death states; eight-direction/team-mask export; committed install with rollback;
author in-game verdict. Static socket checks do not establish full-action fit.

The first two render failures and the corrected third render log are retained
under the local R129 review folder. They concern Blender's mutated library-load
list and the existing shield adapter's added UV layers; neither changed source
body geometry or relaxed source poses.
