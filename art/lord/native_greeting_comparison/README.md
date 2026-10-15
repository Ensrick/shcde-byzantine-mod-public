# Original Lord greeting comparison

Author request, 2026-10-15: the R41 Byzantine motion is better suited to idle.
Preserve it and compare the Crusader, Arabian and Bedouin Lords before selecting
a new greeting. This comparison changes no model, animation, runtime or game file.

The local preview is `D:/CodexArtWork/Lord_Native_Greeting_Comparison/reference/Native_Lord_Greetings.mp4`.
Columns are Crusader (`body_lord`), Arabian (`body_saladin`), Bedouin
(`body_bedouin_lord`). Rows are front (facing3) and side (facing1). All units retain
their original relative scale and ground pivot. Enlargement is exactly2x nearest
neighbour. These are original base-texture pixels, without the runtime team-color
shader, interpolated motion or synthesized poses. The movie contains Firefly pixels;
keep it local, outside Git and distribution packages.

All three share Lord handler/type55 and greeting state6. The program freshly
verifies the installed DLL and asset hashes, reads all five signed-byte greeting
tables through their terminators and extracts the typed Sprite objects. Slots
256–639 contain48 poses in8 directions: `slot = 256 + (phase-1)*8 + facing`.
There are no `x` greeting intermediates. Historical technical sources:
[Lord carrier](../../hoplite/CARRIER_LORD.md),
[measured survey](../NATIVE_REQUIREMENTS_SURVEY_2026-10-02.json).

The five native orders last6.2,10,10,12.6,10seconds:488 table entries,
48.8seconds total. Each entry lasts four40Hz updates, or0.1seconds. This movie
places the five alternatives consecutively for comparison; it does not claim the
game always plays them consecutively. Variant3 ends on pose2, then the following
comparison segment begins on pose1, matching the native reset pose. No extra
pause was inserted. This reconstructs nominal native playback; it is not a live
game capture or proof of every game-speed setting.

Run with the existing workspace Python, Pillow and UnityPy under the sibling
`ranger-sprite-prototype/.deps` folder. FFmpeg/FFprobe use the existing local
installations resolved from `LOCALAPPDATA`; no package installation is required.

```powershell
python art/lord/native_greeting_comparison/preview.py extract --game-data '<game directory>/Stronghold Crusader Definitive Edition_Data' --out 'D:/CodexArtWork/Lord_Native_Greeting_Comparison/reference'
python art/lord/native_greeting_comparison/preview.py package --game-data '<game directory>/Stronghold Crusader Definitive Edition_Data' --out 'D:/CodexArtWork/Lord_Native_Greeting_Comparison/reference' --facings 3 1
```

Use a fresh output directory. The extractor waits for4GiB available RAM without
pausing other jobs; output allowance is150MiB. Encoder uses two threads at below
normal priority. Inputs are read-only, and their hashes are checked again after
extraction. Output includes1152 pivot-aligned sprites, original phase orders,
native-object IDs, exact pixel-file hashes, source hashes and movie probe results.
The movie is1152×936,30fps,1464frames and48.8seconds; each original10Hz entry is
shown for three video frames. No generated sprite or game atlas is installed.

Review: all48 frontal poses for each Lord, the8-facing neutral sheet, two full
composite source stills, and actual encoded frames at1,8,30seconds were opened.
Sprites, labels, scale and gestures are consistent in these views. This was still
inspection, not real-time video playback. The original Lords use substantial
free-hand gestures and torso movement. A replacement greeting should be reviewed
against these motions rather than treating a quiet two-handed carry as equivalent.
