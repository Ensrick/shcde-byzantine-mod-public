"""R69 synchronized saber clocks; no new pose, attachment or joint solving."""
from pathlib import Path
import json,sys,hashlib,importlib.util
import bpy,numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from timing import TABLES,clock
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
opts=dict(v.split('=',1) for v in args if '=' in v)
STROKE=opts.get('stroke','downward');assert STROKE in TABLES
case=json.loads((ROOT/'case.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def protect_sources():
    for p,h in case['dependency_hashes'].items():assert sha(p)==h,p
    for r in case['sources']:assert sha(r['scene'])==r['sha256'],r['scene']
protect_sources()
source=ROOT.parent/('design_r65' if STROKE=='downward' else 'design_r68')/'melee.py'
spec=importlib.util.spec_from_file_location('r69_preserved_'+STROKE,source)
donor=importlib.util.module_from_spec(spec);spec.loader.exec_module(donor)
x=donor.x;env=donor.env;original_pose=donor.pose
FRAMES=TABLES[STROKE]['frames'];O=Path('D:/CodexArt/shcde-mameluke-design/design_r69')/STROKE
H=ROOT/STROKE;O.mkdir(parents=True,exist_ok=True);H.mkdir(exist_ok=True)
x['O']=O;x['FRAMES']=FRAMES
sys.path.insert(0,str(ROOT.parent/'design_r67'));import bulk_surface

def pose(f):return original_pose(clock(STROKE,float(f)%FRAMES))
x['pose']=pose
capture=donor.capture
original_checks=x['checks'];original_surface=x['surface']

def checks(f):
    x['surface']=bulk_surface.surface
    try:return original_checks(f)
    finally:x['surface']=original_surface

def main():
    pose(0)
    parity=bulk_surface.compare(original_surface,x['targets']+[x['sabre']])
    assert original_checks(0)==checks(0)
    frames=sorted(set(np.arange(0,FRAMES+.5,.5).tolist()+[f for n,_ in TABLES[STROKE]['nodes'][1:-1] for f in np.arange(max(0,n-2),min(FRAMES,n+2)+.125,.25)]))
    rows=[];motion=[];tip=max(x['sabre'].data.vertices,key=lambda v:v.co.x).co.copy()
    for f in frames:
        pose(f);row=checks(float(f));rows.append(row)
        motion.append(dict(frame=float(f),source_phase=clock(STROKE,f),blade_tip=list(x['sabre'].matrix_world@tip)))
        assert not row['native_arm_guard_failures'] and not row['sabre_surface_intersections'],row
        if f%10==0:print('## R69 checked',STROKE,f,flush=True)
    exact=[]
    for f in np.linspace(0,FRAMES,9):
        pose(f);a=capture();original_pose(clock(STROKE,float(f)%FRAMES));b=capture()
        error=max(float(np.max(np.abs(np.array(a[k])-np.array(b[k])))) for k in ('rig','sabre','hand','patch'))
        error=max(error,max(float(np.max(np.abs(np.array(a['rider'][n])-np.array(v)))) for n,v in b['rider'].items()))
        exact.append(dict(frame=float(f),error=error));assert error<1e-6
    for n,h in x['protected'].items():assert x['c'].mesh_hash(bpy.data.objects[n])==h,n
    protect_sources()
    result=dict(action=STROKE+'_saber_timing',frames=FRAMES,fps=40,period_seconds=FRAMES/40,
        recipe_sha256=sha(__file__),timing_sha256=sha(ROOT/'timing.py'),source_recipe=str(source),source_recipe_sha256=sha(source),
        clock=TABLES[STROKE],checks=rows,motion=motion,failed_samples=[],source_equivalent_probes=exact,
        geometry_backend_parity=parity,native_check_row_exact=True,author_review='pending timing correction',installed=False)
    (H/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R69 complete',STROKE,len(rows),'native samples',flush=True)

def render_saved():
    scene=bpy.context.scene;x['scene']=scene
    cfg=json.loads((x['R']/'art/hoplite/sprites/sprite_config.json').read_text())
    x['rs'].setup_render(cfg,8);x['rs'].setup_lights(cfg,'hoplite-b')
    scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
    cam=x['gk'].ensure_camera('Mameluke_R69_'+STROKE)
    views={'right':((0,-.02,1.35),(1,0,-.16),3.9),'front_right':((0,-.02,1.35),(.72,.7,-.24),3.9)}
    bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];saved=bow.data
    x['rb'].use_model(bow,'bow','cavalry')
    for f in range(0,FRAMES,2):
        scene.frame_set(f+1);bpy.context.view_layer.update()
        for v,(target,d,ortho) in views.items():
            x['gk'].aim_camera(cam,Vector(target),d,ortho)
            folder=O/'review'/v;folder.mkdir(parents=True,exist_ok=True)
            x['gk'].render_png(cam,folder/f'p{f:03d}.png',(640,640))
        print('## R69 rendered actual saved scene',STROKE,f,flush=True)
    bow.data=saved
    (H/'render_receipt.json').write_text(json.dumps(dict(stroke=STROKE,views=list(views),frames_per_view=FRAMES//2,period_seconds=FRAMES/40,
        render_input='Actual saved/reopened native scene',private_bow_substitution=True,installed=False,author_review='pending'),indent=2),encoding='utf-8')
