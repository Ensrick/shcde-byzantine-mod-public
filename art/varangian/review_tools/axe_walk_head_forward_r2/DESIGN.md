# Axe walk head-forward R2

Author: "The orientation of the axe in his hand is wrong" and "Head of the
axe shouldn't be sticking out to the side". Rotate only the rigid weapon around
its existing shaft, so the head projects forward in the character plane.
Keep the actual palm socket, shaft line, normal hand/wrist/fingers, entire
complete gait, forearm shield fitting and connected cloak unchanged.

Failed source: R1 E, SHA256
0d84d87d27a5a3cc5b9f9f41bccc8205d349db7fd05c46b603e687932df58fa0.
Source and historical receipts remain untouched. Its numeric checks preserved
the wrong original axe roll and did not test head direction during walking.
That was the missed requirement. The author verdict overrides the earlier
same-agent inspection; R1 E is rejected for this equipment orientation.

The displayed walk axe is Varangian_SharedRest_OneHand_Axe, not the hidden
historical Core axe. Read-only native measurement finds6743 head vertices above
localZ0.4m, spanning Y[-0.20335,0.02920]. Thus this walk's mesh has its edge in
local -Y, opposite the hidden Core's +Y. Shaft is localZ. The initial hidden
object probe and script are preserved separately; no model edit came from it.
Desired forward is character(0,-1,0). A constant -90degree local shaft rotation
turns the side-projecting head into the character's forward plane while keeping
source grip and motion. It avoids adjusting the wrist or adding dynamic roll.

Check failed and corrected head orientation over121 half-frame samples, all
bone matrices, fixed shaft/grip anchors, asset/action invariance and actual axe
surface/body/floor contacts. Inspect complete game/quarter/side native frame
banks plus matched weapon/hand proof views before author review. No independent
or real-time review, universal collision/anatomy or new cloth solve is claimed.
