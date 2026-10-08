# Varangian sword disease R4

R3 was rejected by the author: the shield levered the body into an implausible secondary rocking/roll. Preserved original bytes and receipts are inventoried in rejected_r3_inventory.json.

R4 is PROPOSED; author verdict pending. All 163 native frames in each of the three fixed views were inspected in 21 readable banks, including impact, settling and final hold. The current native scene is `9a8af64c3083e11ccb790bcad027be01be4750153e2a06f6e433456d6f562bb4`. Body and sword are solved first with an estimated 80 kg human body, 14.5 kg worn equipment, 5 kg shield load distributed over the left arm, and 1.3 kg sword. The shield is a passive follower: no shield rigid body or strap joint can push the body around. Mass estimates alone did not solve the rejected motion.

A native-length arm guide blends in over frames 5–18, points the elbow down, and lowers the hand during frames 48–72. The board follows a shared forearm attachment, with up to 75 degrees of local strap play and less than 9 cm of gradual slide toward the wrist. Its final lower edge sits about 1.9 cm above the ground; the board is about 35.5 degrees from the floor. Fresh native cloth follows the corrected fall. These are controlled art approximations, not an engineering simulation.

The immutable appearance and guard source is [horizontal R7](../../review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend), SHA-256 `f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520`. Original rig rest bones, native lengths, finger poses, meshes, materials, decoded textures and equipment mounts are checked. Failed trials, including a numerically passing version with a hovering shield, are preserved. See [incident review](INCIDENT.md).

Review outputs live in `art/varangian/review/sword_disease_r4` (a junction to the D: artifact directory). The complete previews have 163 frames at 30 fps, including the final hold:

- [Quarter view](../../review/sword_disease_r4/varangian_sword_disease_quarter_r4.mp4)
- [Side view](../../review/sword_disease_r4/varangian_sword_disease_side_r4.mp4)
- [Game view](../../review/sword_disease_r4/varangian_sword_disease_game_r4.mp4)

Saved-source checks cover 325 half-frame rig and attachment samples, 163 equipped surface/floor samples, 163 arm/body floor samples, and 15 final cloth-scene equipment probes. Triangle overlap samples exclude cloth and intentional grip/strap skin; they do not certify continuous collision or containment. Final visual observations, framing, video timing and exact hashes are frozen separately. This is self-review; author acceptance and game integration remain pending. No game, desktop, sprite, runtime or installation changes are included.
