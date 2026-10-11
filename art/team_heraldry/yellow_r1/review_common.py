"""Source-review utilities, not a production sprite exporter."""
import hashlib, importlib.util, json, math
from pathlib import Path
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=Path('C:/CodexArtReviews/yellow_team_heraldry_r1')

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

artwork=load('yellow_heraldry_materials',HERE/'materials.py')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def gpu(samples=16):
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=samples
    sc.cycles.use_denoising=True;sc.cycles.use_animated_seed=False
    sc.render.film_transparent=True;sc.render.dither_intensity=0
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.view_settings.exposure=0;sc.view_settings.gamma=1
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    assert any(d.use for d in prefs.devices),'No OptiX device'
    sc.cycles.device='GPU'
    return sc

def render(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    return {'path':str(path),'sha256':sha(path)}

def camera(center,angle,elevation,scale,size):
    sc=bpy.context.scene;cam=sc.camera
    if cam is None:
        cam=bpy.data.objects.new('Heraldry_Review_Camera',bpy.data.cameras.new('Heraldry_Review_Camera'))
        sc.collection.objects.link(cam);sc.camera=cam
    c=Vector(center);a=math.radians(angle);e=math.radians(elevation)
    cam.location=c+12*Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    sc.render.resolution_x,sc.render.resolution_y=size;sc.render.resolution_percentage=100
    bpy.context.view_layer.update()

def audit_apply(unit,pattern,materials,shape='kite'):
    baseline={m:artwork.material_digest(m) for m in bpy.data.materials if m.use_nodes}
    pose=hashlib.sha256(repr([(o.name,tuple(v for row in o.matrix_world for v in row),
        [(b.name,tuple(v for row in b.matrix_basis for v in row)) for b in o.pose.bones] if o.type=='ARMATURE' else None)
        for o in bpy.context.scene.objects]).encode()).hexdigest()
    edits=artwork.apply(unit,pattern,materials,shape=shape)
    allowed={p.mat for p in edits}
    assert all(artwork.material_digest(m)==h for m,h in baseline.items() if m not in allowed)
    after=hashlib.sha256(repr([(o.name,tuple(v for row in o.matrix_world for v in row),
        [(b.name,tuple(v for row in b.matrix_basis for v in row)) for b in o.pose.bones] if o.type=='ARMATURE' else None)
        for o in bpy.context.scene.objects]).encode()).hexdigest()
    assert pose==after
    return edits,{'edits':[p.receipt() for p in edits],'other_materials_exact':len(baseline)-len(allowed),
                  'object_and_bone_transforms_exact':True}

def write_receipt(unit,rows):
    p=OUT/unit/'receipt.json';p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({'status':'source review only; not exported or installed',
        'policy_sha256':sha(HERE/'policy.json'),'adapter_sha256':sha(HERE/'materials.py'),
        'rows':rows},indent=2)+'\n')
