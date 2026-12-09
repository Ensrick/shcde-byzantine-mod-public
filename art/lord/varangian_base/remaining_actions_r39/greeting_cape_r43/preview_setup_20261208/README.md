# Full greeting preview setup

The next review is the complete 7.2-second unarmed greeting, with the R43
shoulder fit approved on October 16 and the exact R42 body motion. The approval
still covers only the opening pose; no completed R43 cloth action is implied.
See `SETUP.json` for the latest actual checks, resource admission and test scope.

Protected inputs:

- Body scene: `6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf`.
- Fitted cloth input: `37ed6fb8c2fb1058f692dd1c60035234688b04c068186463ffb2344892355f51`.
- Parent freeze: `355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372`.
- Approved image and verdict: `../approved_shoulder_fit/`.

No model, materials, rig, body keys, camera framing, cloth physics or original
native numerical gates are changed by this setup. Existing R43 adapters and
failure receipts stay frozen. A fresh physical simulation is required; a raw
position checkpoint cannot resume the complete cloth solver state.

## Storage and outputs

New disposable frames and the eventual three-angle MP4 belong under
`C:/CodexArtReviews/byzantine-lord-greeting-r43-20261208`. The planned render
budget is 0.75 GiB, below the 1 GiB review cap. Retain the 100 GiB C: reserve
plus the estimate, the total 10 GiB review cap and 24-hour expiry.

Run the shared storage script in Retention mode before and after every new
review, protecting that directory; run Check with RequiredGiB 0.75 immediately
before rendering. Check actual native-output storage separately. Do not put
scenes, editable assets, recipes, approvals or project work in the disposable
review directory. After verified MP4 generation, remove the reproducible frames
through the supported retention path; keep the clip and required evidence.

Small launch packets, guardian/lifecycle receipts and source checks live in
the ignored project work directory `.codex-tmp/lord-greeting-preview-20261208`.
Native editable results remain in the existing designated Lord asset tree.
Do not duplicate whole repositories, source corpora, dependencies or backup ZIPs.

## Launch packet and checks

`prepare_manifest.py` reads the unchanged sources and prepared inputs, verifies
their exact hashes, and produces a small private packet. Its full-host census
must come from permitted host visibility, not a sandbox-filtered process list.
The packet binds the current Python/PowerShell executables and all envelope
sources. Regenerate it after source or runtime changes; never edit a frozen
packet to claim old bytes passed.

Example from the repository root, after collecting the current full-host
`HOST_CENSUS.json` into the owned private work directory:

```powershell
python -B art/lord/varangian_base/remaining_actions_r39/greeting_cape_r43/preview_setup_20261208/prepare_manifest.py --host-census .codex-tmp/lord-greeting-preview-20261208/HOST_CENSUS.json --out .codex-tmp/lord-greeting-preview-20261208/LAUNCH.json
```

`envelope.py --manifest PACKET --manifest-sha256 HASH --check` performs fresh
source/admission checks without launching Blender. `--run --out FRESH_DIRECTORY`
uses a bounded admission wait. The separate CPU-cloth-only profile requires
9 GiB free physical RAM and 16 GiB both process/system commit headroom, no other Blender,
60 seconds of stable admission and a fresh final check. Unknown visibility,
stale telemetry or changed inputs refuse the launch.

The historical physical-only 16 GiB startup heuristic remains unchanged in
the old launcher. `cpu_cloth_dispatch.py` is a separately pinned resource-only
adapter; it records its actual 9 GiB CPU profile and original source provenance.
It does not change the frozen native solver, physics, action or numerical gates.

The host reuses the maintained finite Job primitive and memory probe. The
worker and descendants receive a 3 GiB Job cap, with stronger 4 GiB physical
and 6 GiB commit runtime floors, original native deadlines and two CPU threads.
An independent guardian can end only the retained owned host; closing its Job
ends its descendants. The final 9/16/16 GiB check occurs after host compilation
and all input hashing, so controller overhead is already charged. The Job
commit cap is not a physical-memory cap. Best-effort Job working-set observations
are incomplete and are not a physical-budget certificate; fresh whole-host
physical/commit supervision remains authoritative. This is a bounded CPU-cloth
profile, not qualification for saved audit, rendering or unrelated work.

It never terminates another application. Child settings
stay in copied environments; no persistent PATH or SDK configuration changes.

The separate `--fixture natural`, `--fixture cancel` and `--fixture stale`
profiles exercise tiny launch/closure behavior. They do not run Blender,
generate pressure, authorize the real profile or prove cloth quality. Their
actual coverage and any unexecuted cases must remain explicit in SETUP.json.

## Completion order

1. Pass current source, storage, visibility and resource admission. The old
   no-native queue/proof have been preserved under explicit archive names;
   preserve any later attempt before starting another one.
2. Finish the fresh full cloth action: 240 startup frames plus the original
   433 body phases. Require the actual complete save, original body/static
   hashes, unchanged source and successful caller/native exits.
3. Run the saved-scene audit with current stage-appropriate supervision. Its
   original integer body/self-contact and linear-half replay gates remain.
4. Bind the actual new scene to the existing R42 motion renderer with the
   same front/rear/side cameras and all 217 preview times. Rendering requires
   its own current resource admission; this CPU-solve packet is not GPU
   qualification or permission to bypass the separate Cataphract hold.
5. Package and inspect the complete three-angle MP4, including recovery.
   Verify decoded transport, remove reproducible frame intermediates, run
   post-review retention and present the actual new clip to the author.

No sprites, game launch, installation or complete-action acceptance are part
of this setup. All desktop/UI automation remains prohibited.

## December full solve and diagnostic preview

The fresh 673-sample solve completed and saved scene `8e1960dc…`, with the
original body and frozen inputs unchanged. The reopened audit measured all
433 integer body/self phases and 865 replay samples, then **rejected** 294 body
and 1,229 self crossing pairs. See [the contact incident](CONTACT_FAILURE_20261208.md).
The opening-pose approval does not clear those contacts.

The separately named diagnostic role exists to inspect that exact failure.
It requires the actual rejected audit bytes, the exact saved scene and explicit
no-approval/no-export/no-install flags. Production PASS-only sources remain
separate. Never replace the audit verdict or pass a diagnostic movie to export.

`prepare_diagnostic.py --revision 2`, with the V2 contract, worker and permitted
host census arguments, freezes the actual complete camera/time bank. It writes
only a fresh private PLAN and launch packet. `envelope.py --check` is a snapshot
check; `--run` still requires sustained admission and a fresh post-compile/hash
check. Do not infer admission from an earlier snapshot.

The first CPU preview was deliberately stopped by its retained-handle guardian:
480×576 at eight samples took about 5.3 seconds per image and could not finish
651 images inside the existing work deadline. Its partial frames are not a
completed review. V2 uses 320×384, two CPU samples, CPU denoising and persistent
render data. Camera, framing, body, materials and the complete 217 times per
view remain unchanged. This changes preview quality, not production sprite art.
Private JSONL rows separate actual preparation/render/post time for each frame;
they permit a measured cadence decision instead of another blind long wait.

Do not change any pinned source while its Job is running. Only after natural
render/guardian closure may the reviewed media-role patches be applied.
`prepare_media.py` verifies that actual closure, the complete render receipt,
all unchanged historical inputs and the two exact launcher role rebindings.
The resulting media packet runs the pinned 320-pixel packager under the same
finite Job/guardian supervision. The packager checks all 217 decoded frames,
duration, color transport and the three views, and burns a persistent WIP label
into the clip and sheets. Private receipts stay outside the review directory.

After actual pixel review, keep the compact clip/sheets, clean only reproducible
owned PNG frames, and run retention again. `SETUP.json` records actual execution
and author-review scope; raw private logs retain historical failures separately.
