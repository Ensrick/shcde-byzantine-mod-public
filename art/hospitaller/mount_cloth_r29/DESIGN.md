# Mounting Cloth R29

Author: "Ok, good, what's next? Cloak physics" (2026-10-07).
R28 C shield resting fit is approved, not the complete pickup or action.

Immutable input: R28 C `crusader_supported_shield_mount_r28.blend`, SHA256
`0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d`,
from commit `4586d73e`. Mount frames 1-144 at 24 fps, selected Templar /
team-on-white / clean triangular kite / white horse / gold / team 1 look.

Allowed: separate native cloth controls, collar attachment weights, actual
equipped collision copies, cloak/mantle bake and frozen display copies. Inspect
the original control surfaces and current mapped display before choosing seeds.
Retain raw native samples separately from any fitted detail display. Preserve
all source meshes/keys/actions/materials/images, rider/horse poses, fingers,
shield storage/pickup/size, lance and standing-relative sword/scabbard angle.

Desired result: attached shoulder mantle and weighted cape that respond to the
complete climb and equipment pickup, with steady headwind and no random noise.
Frozen render playback must not invoke fresh physics. Review actual body,
helmet, sheath, saddle, horse, shield and layer contacts, collar attachment and
cloth movement over the whole action. Numeric coverage is not author approval.

This is an action-specific correction, not a new donor motion. Preserve the
R21 human mounting reference and its known lack of an installed suitable Mount
donor. Existing AI trials are diagnostic history, not quality benchmarks.
Paid rider / CC BY-NC-SA horse restrictions remain; private media only.
Other shield looks, dismount, mounted idles/attacks, native timing, sprite export,
deployment and in-game acceptance are outside this correction.

Implementation amendment: full-resolution mantle bake retained. The 5,265-point
cape bake was stopped during preroll after measured ~12-second solver frames;
its setup/cache remain diagnostic evidence. The selected cape uses the original
1,353-point grid with triangle-frame detail transport, normal detail bounded to
2 mm, and the current R28 display thickness. This is not a full-resolution cape
simulation. No body inflation, rig/equipment edit or shader change is allowed.

After failed D stills, E restores panel shaping floors .40 mantle / .30 cape;
other physics settings remain unchanged. The visibility stage additionally
removes a reproduced obsolete mantle copy from the intermediate setup, with
single-active-garment regression. D remains preserved, not approved.
