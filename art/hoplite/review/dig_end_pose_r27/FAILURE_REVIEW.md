# R26 rejection and R27 static destination

Author report, 2026-10-07:

> Why is he trying to orient the shovel vertically, no this isn't right either. Go back the the stance that was working. and try again. Instead of animating try to get the correct end of motion stance and we'll work out what happens inbetween

Observed: R26 D failed the author's 3D review. It was never installed or
approved. Its scene and review packet remain preserved at source commit
`67971b106096fe39fa83f5f0bded9cb5721bf85e`; candidate SHA256
`cf96ebe7535d0b36eae0f035366579ce01f29df54f8fd1bc663c6b6b1457c555`.
Installed dig/fill remains B4. No game log or game launch is relevant to this
source-pose rejection; no live acceptance is claimed.

The source-to-tool-to-native-rig-to-render path is audited using the exact p14
scene, native contact matrices and reopened saved candidate, rather than an
old helper's success status. The approved p14 source remains unchanged at
SHA256 `98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.

| Requirement | Evidence / acceptance boundary |
| --- | --- |
| Return to working starting stance | Render exact protected p14; compare native source bones with its key at the rendered frame. |
| Keep endpoint shovel low and slanted | Read actual native shaft angle; compare R26 insertion with p14, then the isolated R27 destination with the same threshold. Human review remains required. |
| Large right-arm shove, coherent body support | Compare elbow down/front and upper-arm direction with p14; inspect equipped and unobstructed arm views. A static pose cannot prove a smooth shove. |
| Preserve grasp/anatomy/outfit | Original full RH grasp and LH orientation/radial offset/fingers; only specified conditional LH axial slide. Original hard wrist/elbow bounds, rest geometry, lengths and scales; source feet and back-shield mount. |
| Work only on destination | One saved frame; no keyed action, interpolation, recovery, shared bank, export or installation. Latest author request supersedes generic complete-animation workflow for this chunk. |
| Preserve other work and prior approvals | Isolated action/review folders and row-owned authority/work-item updates. p14 approval and all rejected evidence retained. |

High-confidence finding: the old target builder authored a 55-degree insertion
shaft while p14 measures approximately 47 degrees. Fixing the previous
body-dominated motion by freezing every core bone contributed to selecting a larger support-hand
slide and steeper tool target; it did not justify changing the accepted slant. This coupling ignored the working shovel angle.
Its wrist/length/contact/mesh checks did not test the requested slant or natural
technique; their passes therefore did not establish visual quality. This is a
scope/pose-design failure, not evidence that the original palm contacts or hard
anatomical limits should be changed.

R27 correction: return to p14 and fit only a lower-angle static destination,
allowing modest coherent body support with arm articulation. No old trajectory
or recovery is called. A bounded static probe rejects unreachable or unsafe
targets rather than stretching bones or changing the grasp. Actual saved-pose
receipts and matching production views will define the proposed result.

Unresolved: author acceptance of the destination, all movement between poses,
full loaded dig/pry/lift/toss/recovery and reverse fill, transferable approved
human motion, sprite export and in-game acceptance. U-HOP-02 remains open.

Reviewers: root Sol conducts source/native and actual pixel inspection;
delegated grip/kinematics and pixel review are identified in their own scoped
receipts. Numeric bounds and sampled mesh coverage are local diagnostics,
not universal anatomy or full motion approval.
