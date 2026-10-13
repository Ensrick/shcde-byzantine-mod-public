# Private preview cleanup correction

The frozen `cloth_preview.py` failed its `clone.users == 0` cleanup assertion after the rear job had written all 60 red frames. The original renderer, original helper, partial files, and failed-job logs remain evidence. They must not be rewritten to hide the failure.

The initial hypothesis is that copying the source material inherited a fake user, leaving one user after all real slot users were restored. Earlier material capture did not expose `use_fake_user`, so this is **not yet a verified diagnosis**. The required resume job will record source and copy flags/user counts; no separate Blender probe or rerender was started by this agent.

`cloth_preview_resume.py` keeps the original apply API, palette, shader copy, Base Color change and slot assignments. It adds counts to the render receipt. Its cleanup verifies the private clone's identity and marker, restores every recorded owner OBJECT override to the source, rejects any remaining real users, clears only the identified private clone's fake user, verifies zero users, then removes the clone. Source DATA materials, source flags and source shaders are untouched. It never uses `user_clear` or removal with forced unlinking to conceal unexpected ownership.

Use the new helper only through a separately frozen resume renderer/dependency receipt. Capture the return value of `restore(token)` in the resume evidence: it reports source fake-user state, clone fake-user state, users after owner restoration, real-user count, and zero users after fake-user cleanup. Accept resumed frames only after the same-frame deterministic comparison and native source hash checks pass. This repair concerns disposable preview ownership, not cloth physics, animation acceptance, or sprite export.
