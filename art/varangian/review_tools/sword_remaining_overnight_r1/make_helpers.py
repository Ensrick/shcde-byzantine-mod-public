"""Generate scoped adapters of the already implemented full-clip renderer/encoder."""
from pathlib import Path
H=Path(__file__).absolute().parent;ROOT=H.parents[3]
source=H.parent/'sword_disease_r5'
for name in ('render.py','fit_camera.py','package.py','encode_video.py','check_video.py'):
    s=(source/name).read_text(encoding='utf-8')
    s=s.replace("ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r5'", "import sys\nsys.path.insert(0,str(Path(__file__).absolute().parent))\nfrom common import ROOT,OUT,ACTION")
    s=s.replace("R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r5'", "import sys\nsys.path.insert(0,str(Path(__file__).absolute().parent))\nfrom common import ROOT as R,OUT as O,ACTION")
    s=s.replace("ROOT=Path(__file__).absolute().parents[4]\nOUT=ROOT/'art/varangian/review/sword_disease_r5'", "import sys\nsys.path.insert(0,str(Path(__file__).absolute().parent))\nfrom common import ROOT,OUT,ACTION")
    s=s.replace('varangian_sword_disease_{folder.name}_r5','varangian_sword_{ACTION}_{folder.name}_overnight_r1').replace('varangian_sword_disease_{view}_r5','varangian_sword_{ACTION}_{view}_overnight_r1')
    if name=='fit_camera.py':
        s=s.replace('range(163)',"range(r['frames'][1]+1)").replace("'frame_count':163","'frame_count':r['frames'][1]+1")
        s=s.replace('All163 frames','All native frames')
        s=s.replace("visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]", "visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and not o.get('preview_only',False)]")
        s=s.replace("e=o.evaluated_get(dg);corners=np.array(e.bound_box);m=np.array(e.matrix_world)", "e=o.evaluated_get(dg)\n        if len(e.data.vertices)==0:continue\n        corners=np.array(e.bound_box);m=np.array(e.matrix_world)")
    if name=='render.py':
        s=s.replace('comp.setup_camera(400,6);', "comp.setup_camera(400,6);\n    if ACTION=='climb':\n        bpy.data.objects['Ground'].hide_render=True\n    ")
    (H/name).write_text(s,encoding='utf-8')
# Keep the established fresh native cloth parameters and freeze implementation,
# replacing only source extraction, pin selection and continuous cycle capture.
s=(source/'cloth.py').read_text(encoding='utf-8')
start=s.index('for original in source_cloaks:');end=s.index('sc.frame_start=0;sc.frame_end=END;sc.render.fps=30;sc.gravity=')
loop=s[start:end]
loop=loop.replace("world=[guard_transport@original.matrix_world@v.co for v in mesh.vertices]", "entry=next(x for x in setup['source_cloth'] if x['name']==n)\n    world=[guard_transport@Vector(p) for p in entry['points']]\n    assert len(world)==len(mesh.vertices)")
pin_start=loop.index('    neck=rig.matrix_world@rig.pose.bones[\'neck_01\'].head')
pin_end=loop.index('    assert 8<len(selected)',pin_start)
loop=loop[:pin_start]+"    selected=entry['pins']\n"+loop[pin_end:]
loop=loop.replace("'Sword Disease R5 cloak | '","'Sword Ladder Overnight R1 cloak | '")
loop=loop.replace('s.quality=10','s.quality=20')
preamble='''import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector
assert ACTION=='climb'
manifest_record=json.loads((OUT/'manifest.json').read_text());BODY=OUT/manifest_record['candidate'];assert sha(BODY)==manifest_record['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(BODY),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(0);bpy.context.view_layer.update()
setup=json.loads((OUT/'climb_setup.json').read_text());guard_transport=Matrix(setup['guard_transport'])
END=432;ACTIVE=144
props={bpy.data.objects['Varangian_Core_sword_shield_Weapon']:'hand_r',bpy.data.objects['Varangian_Core_sword_shield_Shield']:'spine_03'}
cloak=[];source_cloaks=[bpy.data.objects[x['name']] for x in setup['source_cloth']]
'''
tail=s[end:]
tail=tail.replace("cloth_samples[o.name].append([e.matrix_world@v.co for v in m.vertices])", "\n        if f>=288:cloth_samples[o.name].append([e.matrix_world@v.co-Vector(setup['travel_world'])*2 for v in m.vertices])")
tail=tail.replace("*2 for v in m.vertices]);e.to_mesh_clear()", "*2 for v in m.vertices])\n        e.to_mesh_clear()")
tail=tail.replace('e=o.evaluated_get(dg);m=e.to_mesh();', '''e=o.evaluated_get(dg);m=e.to_mesh()
        center=rig.matrix_world@rig.pose.bones['spine_03'].head
        distance=max((e.matrix_world@v.co-center).length for v in m.vertices)
        if not __import__('math').isfinite(distance) or distance>2.5:
            record('cloth_failure.json',dict(frame=f,garment=o.name,maximum_radius_m=distance,reason='Cloth diverged before freezing; failed attempt preserved, not quality-approved'))
            raise RuntimeError('Native cloth diverged outside body envelope')
        ''')
tail=tail.replace("sc.frame_start=0;sc.frame_end=END;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0", "sc.frame_start=0;sc.frame_end=144;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0")
tail=tail[:tail.index("candidate=OUT/'Varangian_Sword_Disease_R5.blend'")]+'''
bodycopy=OUT/'Varangian_Sword_Climb_Body_Overnight_R1.blend'
if not bodycopy.exists():bodycopy.write_bytes(BODY.read_bytes())
record('cloth_receipt.json',dict(simulated_frames=[0,432],displayed_final_cycle=[288,432],frozen_frames=[0,144],root_travel_removed=list(Vector(setup['travel_world'])*2),pin_counts={x['name']:len(x['pins']) for x in setup['source_cloth']},method='Fresh continuous native Blender Cloth, original guard topology/materials, sewn neck pins and body/shield/sword contacts; final cycle frozen. Loop seam and actual cloak/body contacts require visual review.'))
finish(GUARD,GUARD_SHA,144,manifest_record['method'],dict(cloth='fresh continuous native solve; final cycle frozen',body_candidate=bodycopy.name,body_candidate_sha256=sha(bodycopy),ground_shadow=False,preview_only_ladder='Overnight ladder preview only',shield_back_mount_fit=manifest_record.get('shield_back_mount_fit'),upright_carry_upperarm_xy_deg=manifest_record.get('lower_carry_upperarm_xy_deg')))
'''
(H/'climb_cloth.py').write_text(preamble+loop+tail,encoding='utf-8')
print('Scoped helper adapters written')
