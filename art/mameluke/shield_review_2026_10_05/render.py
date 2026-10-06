"""Render-only shield comparison from all ten approved R41 finishes."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector, Matrix
H=Path(__file__).resolve().parent; R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk, render_sprites as rs
m=json.loads((H.parent/'design_r41/manifest.json').read_text())
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
out=Path('D:/CodexArt/shcde-mameluke-design/shield_review_2026_10_05');out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
pilot='pilot' in sys.argv
views=[]
for v in m['variants'][:1] if pilot else m['variants']:
    path=out/f'{v["finish"]}_{v["trim"]}_shield.png'
    assert sha(v['candidate'])==v['candidate_sha256']
    if not path.exists():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        name='Mameluke_Seljuk_Eagle_Shield_R28'
        with bpy.data.libraries.load(v['candidate'],link=False) as (src,dst):
            assert name in src.objects
            dst.objects=[name]
        ob=dst.objects[0];bpy.context.scene.collection.objects.link(ob)
        # Appending just the object leaves its bone-parent world matrix
        # unevaluated; use the approved 52 cm diameter and native mesh bounds.
        diameter=max(v.co.x for v in ob.data.vertices)-min(v.co.x for v in ob.data.vertices)
        scale=.52/diameter;ob.parent=None
        ob.matrix_world=Matrix.Diagonal((scale,scale,scale,1));ob.location=(0,0,1.35)
        ob.hide_render=False;ob.hide_viewport=False;ob.hide_set(False)
        for other in bpy.data.objects:
            if other!=ob:other.hide_render=True
        rs.setup_render(cfg,32);rs.setup_lights(cfg,'hoplite-b')
        sc=bpy.context.scene;sc.render.threads=2;sc.render.use_border=False;sc.render.use_motion_blur=False
        cam=gk.ensure_camera('Shield_Comparison_Camera')
        gk.aim_camera(cam,Vector((0,-.025,1.35)),Vector((0,1,0)),.59)
        gk.render_png(cam,path,(600,600))
    assert sha(v['candidate'])==v['candidate_sha256']
    views.append({'finish':v['finish'],'trim':v['trim'],'source':v['candidate'],'source_sha256':v['candidate_sha256'],'path':str(path),'sha256':sha(path)})
    print('## shield rendered',v['finish'],v['trim'],flush=True)
(H/('pilot_receipt.json' if pilot else 'render_receipt.json')).write_text(json.dumps({'views':views,'method':'Native shield only; front-on fixed scale, Cycles32 and existing hoplite-b lighting. Original geometry/materials/textures, render-only canonical orientation. Source SHA rechecked. Rare R45 gilded armour retains the darker ruddy shield, so adds no new shield finish.'},indent=2)+'\n')
