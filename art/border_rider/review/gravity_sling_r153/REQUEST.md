# R153: gravity sling and lower carried spear

Author correction: “The spear is elevated too high, can we get some realistic physics here too? It's also kinda floating out there or like the straps are a rigid mount on his back. We'll need to see the shot he takes farthest to the right too. The rear shooting angle and forward look good.”

R152C forward/rear shooting poses have limited appearance approval; the carried spear and stiff keyed sling are rejected. Preserve R147 actors, original fists, shooting motion, horse, shield, bow, cape, materials and timing. Work on new prop/support objects and disposable hidden collision proxies only. No active-bank changes, sprite export, runtime change or game install. Maintain lower end on horse's anatomical right, upper support behind the right shoulder; lower the carried spear and allow gravity, damping and contact to give the sling slack.

Source authority: R152 `fitting_manifest_clean.json` and R147 `inputs.json`. Existing media and hashes are immutable. Select farthest-right clip from measured captured torso yaw, not camera-facing index guesses. Test native simulation in a separate bounded prototype; review native multiview renders before any integration. New sources remain proposed until the author's verdict.
