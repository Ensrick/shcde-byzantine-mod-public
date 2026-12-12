# Medium armor GUI R4

Request: turn the icon farther to the side, use 135-degree FOV, include a
selection outline, and make native buttons react correctly.

Camera-only revision of the approved symmetric R3 torso and complete shoulders.
Turn is 30 degrees (was 18); camera is perspective with literal 135-degree FOV.
Projected model bounds are centered by lens shift, with at least 10.5% clear
render margin. The 400px canvas is downsampled whole to 100px/50px; no crop.
Geometry, UVs and materials are retained. Stronger near/far perspective is a
consequence of the requested FOV. This is not an orthographic 135-degree azimuth.

`button_states.png` shows normal, hover and pressed/checked, including 57px
native display size. The selected state uses native N002 framing and a gold
silhouette outline. Hover uses a lighter icon with the normal N001 frame.

Source: `local_blends/medium_gui_r3.blend`; camera scene:
`local_blends/medium_gui_r4.blend`. Render and icon receipts record source hash,
protected geometry, FOV, bounds and clear alpha margins. R3's approved manifest
is unchanged. R4 preview was shown during implementation; author verdict pending.
R4 is included in the requested 0.2.0 UI update. Carry/rack scenes are unchanged.
