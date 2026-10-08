"""Production export of the approved R76 chain and unchanged R38/R39 idles.

All eight facings, production 64 samples. Protected review recipes stay intact.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
persistent='--no-persistent' not in sys.argv
if '--no-persistent' in sys.argv:sys.argv.remove('--no-persistent')
if '--persistent' in sys.argv:sys.argv.remove('--persistent')
source=HERE.parent/'review/chained_shots_r76/render.py'
scope={'__file__':str(source),'__name__':'r77_recipe'}
exec(compile(source.read_text(),str(source),'exec'),scope)
code=scope['code']
code=code.replace(";cfg['render']['samples']=16", ";cfg['render']['samples']=64")
old='        approved.pose(p,alt);s.tt.rotation_euler.z=math.radians((3-facing)*45)\n        bpy.context.view_layer.update()\n        if reuse:'
new='        if not reuse:\n            approved.pose(p,alt);s.tt.rotation_euler.z=math.radians((3-facing)*45)\n            bpy.context.view_layer.update()\n        if reuse:'
code=code.replace("exec(compile(code,str(base),'exec'),m.__dict__)",f"assert code.count({old!r})==1\ncode=code.replace({old!r},{new!r})\nexec(compile(code,str(base),'exec'),m.__dict__)")
if persistent:
    old="scene=bpy.context.scene;scene.cycles.device='GPU'"
    new=old+";scene.render.use_persistent_data=True"
    code=code.replace("exec(compile(code,str(base),'exec'),m.__dict__)",f"assert code.count({old!r})==1\ncode=code.replace({old!r},{new!r})\nexec(compile(code,str(base),'exec'),m.__dict__)")
code=code.replace("if not self.shot:return super().pose(p,alt)",'''if not self.shot:
            if (p,alt) not in self.cache:
                saved=self.cache;self.cache={};self.shown_key=None
                super().pose(p/4,alt);row=self.cache[(p/4,alt)]
                self.cache=saved;self.cache[(p,alt)]=row;self.shown_key=None
            return super().pose(p,alt)''')
code=code.replace("count=15 if block=='rest' else 16;first={'alert':49152,'relaxed':49280,'rest':49408}[block]", "count=64;first={'alert':49152,'relaxed':49664,'rest':49664}[block]")
code=code.replace("views=(3,1,2,7) if block.startswith(('draw_','aim_','release_')) else range(8)","views=range(8)")
assert "cfg['render']['samples']=64" in code
if __name__=='__main__':
    exec(compile(code,str(HERE/'render.py'),'exec'),{'__file__':str(source),'__name__':'__main__'})
