"""Retain the approved cloak/weapon no-catch check on the new moving garment."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'quiet_idle_cloth_r14/catch.py'
code=source.read_text()
changes={"bpy.data.objects['R12 | frozen native cloak']":"bpy.data.objects['R19 | frozen native cloak']",
    "body = bpy.data.objects['Foot R1 | body']":"body = bpy.data.objects['Foot R1 | body']\n    body.hide_viewport = False\n    body.hide_set(False)",
    "frames = (61,106,256,271,286,301)":"assert sha(a.source) == bake['candidate_sha256']\n    frames = (61,106,256,271,286,301)"}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
