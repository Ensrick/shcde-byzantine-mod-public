# Time one complete Border Rider action

The benchmark opens the approved `moving_aim_1` action in headless Blender
and measures each of the six coat and seven shield layers. Bay and Chi-Rho
are included as timed controls. The horse uses its 32 reachable phases and the
rider uses all 64 phases. Each is rendered from all eight facings at the
original 384 px canvas, camera, lighting and Cycles settings. The seven
shields keep the original separate model-authored team-weight pass for this
baseline. That is 8,960 native still renders, before any pass-fusion trial.

The runner checks the actual scene and approved materials, uses the retained
Windows Job, and separates admission wait, scene setup, native render calls,
verification and packing. The packer checks the saved pixels, alpha, masks,
and frame tables for each layer. The horse atlases use the compact layout
verified in [R173](../r173/README.md). The original seat anchors are unaffected.
The shared projected-shadow archive is reused when it matches the exact
action and recipe. Verified layers are independently restartable.

```powershell
python -B art/border_rider/production/r174/time_action.py moving_aim_1 --sequence timed-moving-aim-1 --retry retry2 --wait-seconds 600
```

Use a fresh retry tag after a refused native launch. Logs and native receipts
remain under `../r172/_work` and the action report and atlases under `_work`.
The sequence report counts an action complete only after all 13 verified
layers. This runner produces evidence and art, with no game install.

The offline fixture used existing native Bay and Chi-Rho frames. The compact
packer verified 256 exact horse crops in 4.04 seconds and 512 exact rider crops
in 9.15 seconds, including the matching team masks and ground shadow. These
figures measure packing existing pixels. The actual benchmark requires a
separate run with Blender output and its owned-process closure receipt.

The December 9 live attempt and its longer retry passed storage preflight.
They reached the memory admission deadline before Blender started. The final
samples were 6.68 GiB and 7.28 GiB free physical memory, with a separate
Blender process active on each sample. The OptiX worker requires 12 GiB
available for 30 seconds and exclusive Blender access. The action report has
0 of 13 native layers complete, so native renderer timing, pass selection,
full export, installation and silent game verification remain pending.
