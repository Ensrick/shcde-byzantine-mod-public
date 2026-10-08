# Sentinel R75 — left foot follows the hips

U-SEN-10 remains open. The author rejected R74 recovery: “The lazy left foot
twists before setting the foot in the right position, it has to move with the
hips”. R74 source commit 12e7980ad90fdbbf40083a9560ed101c20319c46 and all review
files/pixels remain preserved. R74 was never installed.

Cause reproduced on the original equipped production recipe: pelvic rotation
used the whole recovery interval, whereas left ankle rotation and placement
waited until its final 18%. The pelvis completed 88.8% of its turn while the
left foot was still fixed. Prior lift/support/endpoint guards missed this
coordination failure. This is a source-preview failure, separately from the
earlier failed installed shooting/idle integration.

R75 shifts weight while returning the rear foot, without turning the pelvis
against the fixed front foot. After rear landing, the left foot lifts,
repositions and rotates with the pelvic turn on the same smooth progress curve.
The rear step begins earlier and occupies 62% of recovery, leaving time for
the coupled front-foot/hip turn. Arrow release, shot length, protected upper
local controls/fingers, bow mechanics, outfit and calm R74 idle remain unchanged.
Current equipped level shot is shown from four angles. Complete draw and idle
context reuse preserved R73/R74 rendered pixels; only release is newly rendered.

Human reference remains the inspected Quaternius UAL1 Walk_Loop (CC0), five
diagnostic views, original source hash
69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997.
It informs support/lift only and is not an archery donor. See R74 reference
receipt and preserved original-reference outputs.

`verify.py` first reproduces R74's rotation timing mismatch, then checks R75
against the same measured progress criterion, left placement progress,
weighted boot geometry/support and equipped arm/body contacts. It retains
the original source-control tolerance and rear-lift/left-support guards.
World rotation/placement reports cover all 24 post-release rendered poses.
They do not establish dynamic balance or continuous collision. Self-audit
by Sol; author source verdict remains pending.

External output: D:/CodexArtReviews/sentinel_hip_foot_recovery_r75.
No runtime modification, installation or game interaction. R70 installed
Sentinel and staged R72 melee remain separate. Other shooting heights,
alert entry, the independent eight-second runtime idle clock, full export
and exact installed-version author acceptance remain open. Previous source
approvals retain their original scope.
