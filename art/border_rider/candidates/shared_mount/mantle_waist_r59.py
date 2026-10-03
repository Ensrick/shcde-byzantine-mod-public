"""Bounded R58 mantle length correction; preserve the source and all equipment."""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mantle_r58 as prior
OUT=prior.base.ART/'border_rider/review/mantle_waist_r59'
SOURCE=prior.base.ART/'border_rider/review/mantle_r58'
prior.OUT=OUT

def protected():
    rows={}
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name.startswith('BR_R58_Mantle'):continue
        if o.get('proxy_region'):continue
        points=np.array([[tuple(v.co) for v in k.data] for k in o.data.shape_keys.key_blocks],dtype=np.float32) if o.data.shape_keys else np.array([tuple(v.co) for v in o.data.vertices],dtype=np.float32)
        data=dict(geometry=prior.shot.prior.cloth.geometry_digest(o),
            samples=hashlib.sha256(points.tobytes()).hexdigest(),matrix=[list(v) for v in o.matrix_world],
            material_indices=[p.material_index for p in o.data.polygons],
            materials=[prior.shot.prior.r14.r6.material_signature(m) if m.node_tree else dict(diffuse=list(m.diffuse_color),roughness=m.roughness,metallic=m.metallic) for m in o.data.materials if m])
        rows[o.name]=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert len(rows)>28
    return rows

def build():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    r=json.loads((SOURCE/'receipt.json').read_text());assert prior.base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    snapshot=protected();scene=bpy.context.scene;scene.frame_set(1)
    cape=bpy.data.objects['BR_R58_Mantle | native cloth']
    initial=np.array([tuple(v.co) for v in cape.data.vertices])
    # Preserve the sewn collar, front clasp tips and shoulder shaping: rows 0..6.
    # Lengthen the existing lower panels, not an extra overlapping cape layer.
    # The rider's waist/belt is at approximately world z=1.50 m in this rest pose.
    # The free hem rises about 6cm in the fitting solve. Cut longer so its
    # settled back reaches the actual belt, rather than stopping above it.
    target=1.40;changed=[]
    center=Vector((.0097337589,-.275295854,1.966294527))
    for v in cape.data.vertices:
        j,i=divmod(v.index,49)
        if j<=6:continue
        w=(j-6)/8
        angle=math.radians(22+316*i/48)
        hem=initial[14*49+i,2]
        # Waist-length at the back, tapering around the elbows. The front tips
        # stay higher instead of becoming sleeves that pass through the arms.
        hem_target=target+.22*math.sin(angle)**2+.40*max(math.cos(angle),0)
        v.co.z-=max(0,hem-hem_target)*w
        v.co.y+=.22*w*max(math.cos(angle),0)
        v.co.x=center.x+(v.co.x-center.x)*(1-.20*w)
        changed.append(v.index)
    assert len(changed)==392
    assert np.array_equal(initial[:343],np.array([tuple(v.co) for v in cape.data.vertices])[:343])
    cape.data.update()
    r.update(length_source=r['candidate'],length_source_sha256=r['candidate_sha256'],
             correction='Make mantle longer to the waistline',length_changed_vertices=changed,
             preserved_upper_rows=7,pattern_hem_world_z_m=target)
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    (OUT/'protected_before.json').write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
    print('## R59 waist extension',len(changed),'vertices; upper 343 fixed; hem',target,flush=True)
    prior.back_fit(False,'WAIST')
    result=json.loads((OUT/'receipt.json').read_text())
    assert protected()==snapshot,'Protected body, equipment, shaders or transforms changed'
    result.update(author_review='pending',coverage='61-frame stationary native cloth refit of the waist-length mantle. Body/equipment and upper pattern anchors preserved; animated fitting remains untested.',checks_before_slung_spear_refit=False)
    result['final_hem_z_m']=[float(v[2]) for v in np.load(result['native_samples'])['world'][-1,686:735]]
    (OUT/'receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

def audit():
    r=json.loads((OUT/'receipt.json').read_text());assert prior.base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    assert protected()==json.loads((OUT/'protected_before.json').read_text())
    assert prior.base.sha(Path(r['length_source']))==r['length_source_sha256']
    stored=np.load(r['native_samples'])['world'];o=bpy.data.objects['BR_R58_Mantle | baked native cloth display']
    err=max(float(np.abs(np.array([tuple(v.co) for v in k.data])-stored[i]).max()) for i,k in enumerate(o.data.shape_keys.key_blocks))
    cloth=next(m for m in bpy.data.objects['BR_R58_Mantle | native cloth'].modifiers if m.type=='CLOTH')
    assert err<1e-6 and cloth.point_cache.is_baked
    assert cloth.settings.effector_weights.wind==0 and cloth.settings.effector_weights.turbulence==0
    (OUT/'saved_checks.json').write_text(json.dumps(dict(protected_meshes=len(protected()),source_unchanged=True,
        native_samples=len(stored),native_display_max_error_m=err,cache_baked=True,wind=0,turbulence=0,
        final_contacts=r['checks'][-1],author_review='pending',installed=False),indent=2),encoding='utf-8')
    print('## R59 fresh saved audit passed',len(protected()),'meshes, exact native samples',flush=True)

def render():
    r=json.loads((OUT/'receipt.json').read_text());assert prior.base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    prior.base.rs.setup_render(prior.base.CFG,12);prior.base.rs.setup_lights(prior.base.CFG,prior.base.CFG['lighting']['preset'])
    scene=bpy.context.scene;scene.frame_set(61);cam=prior.base.hc.gk.ensure_camera('BR_R59_Waist_Mantle_Review')
    views={'front':(0,1,-.12),'side':(-1,0,-.16),'back':(0,-1,-.14),'game':prior.base.hc.GAME_DIR}
    for view,d in views.items():
        prior.base.hc.gk.aim_camera(cam,Vector((0,-.12,1.80)),Vector(d),1.55)
        prior.base.hc.gk.render_png(cam,OUT/f'mantle_{view}.png',(600,600))
    (OUT/'render_receipt.json').write_text(json.dumps(dict(candidate_sha256=r['candidate_sha256'],images={f'mantle_{v}.png':prior.base.sha(OUT/f'mantle_{v}.png') for v in views},render='Native Cycles; no repainted pixels'),indent=2),encoding='utf-8')

if __name__=='__main__':
    {'build':build,'audit':audit,'render':render}[sys.argv[sys.argv.index('--')+1]]()
