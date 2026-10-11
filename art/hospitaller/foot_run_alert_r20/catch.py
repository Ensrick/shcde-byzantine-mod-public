"""Actual cloak/gear contacts at every published action phase."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'quiet_idle_cloth_r14/catch.py'
code=source.read_text()
changes={
    "bpy.data.objects['R12 | frozen native cloak']":"bpy.data.objects['R20 | frozen native cloak']",
    "body = bpy.data.objects['Foot R1 | body']":"body = bpy.data.objects['Foot R1 | body']\n    body.hide_viewport = False\n    body.hide_set(False)",
    "p.add_argument('--expect-catch',action='store_true')":"p.add_argument('--expect-catch',action='store_true')\n    p.add_argument('--preview-fps',type=int,default=20)",
    "frames = (61,106,256,271,286,301) if a.expect_catch else range(bake['start'],bake['end']+1,2)":
        "assert sha(a.source)==bake['candidate_sha256']\n    frames=[bake['start']+i*bake['fps']/a.preview_fps for i in range(round((bake['end']-bake['start'])/bake['fps']*a.preview_fps)+1)]",
    "scene.frame_set(frame)":"scene.frame_set(int(frame),subframe=frame%1)",
}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
namespace=dict(__file__=str(source),__name__='r20_catch')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
