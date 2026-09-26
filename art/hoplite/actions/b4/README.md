# B4 alert idle candidate

The author's 2026-09-26 review asked for an alert idle in every facing, with the head looking right and left at a calmer pace while the body stays steady. This is an **isolated candidate**; B3 and the installed preview are unchanged.

`../b4_alert.py` writes `alert.json` from the approved uniform-scale body and the existing B3 grip. The head and neck turn 28° right, return to centre, pause, turn 28° left, and return. No glance yaw is applied to the chest. Its two repeating cycles are rendered at six 40 Hz updates per pose: 4.5 seconds per cycle. The eight game-camera facings are rendered by the builder; `../b4_alert_facings_sheet.py` composes the two review sheets from them.

Review: `../review/b4_alert_game_timing_40fps.mp4`, `../review/b4_alert_sheet.png`, and `../review/b4_alert_facings_0_3.png` / `b4_alert_facings_4_7.png`. The action has 30 poses, not 240 distinct body poses; the eight sprite facings are camera turns of the same action.

Headless build from the repo root (Blender 4.4, two threads, below-normal priority):

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$base = 'art\shared_humanoid\candidates\uniform_scale\Byzantine_Spearman_UniformScale_CANDIDATE.blend'
$script = 'art\hoplite\actions\b4_alert.py'
$proc = Start-Process -FilePath $blenderExe -ArgumentList @('--background','-t','2','--factory-startup','--python-exit-code','1',$base,'--python',$script) -WindowStyle Hidden -PassThru
$proc.PriorityClass = 'BelowNormal'
$proc.WaitForExit()
if ($proc.ExitCode -ne 0) { throw "Blender failed: $($proc.ExitCode)" }
py -3 art\hoplite\actions\b1_sheet.py alert b4
py -3 art\hoplite\actions\b4_alert_facings_sheet.py
```

The static grip check passes: maximum wrist bend 3.41°, knuckle-to-shaft angle 0°. Both feet stay planted; the feet and elbow paths do not change with the glance. The existing shield/body contact is unchanged at 13 triangle pairs. The action is **not yet installed**, and the Pikeman's stock idle table cannot play it correctly: that table requests front-only slots and runs at its own faster timing. A tagged, eight-facing private visual track is required before in-game QA. The preview still uses the former size and material; those are separate review items.
