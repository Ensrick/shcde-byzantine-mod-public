"""R96: visible final-frame blood on the approved R95 arrow death; nothing else changes.

R95's pool (0.56 x 0.40 m, near-black) sits under the chest and the corpse covers it.
R96 hides it and adds a pool in the Border Rider's accepted blood material (R54/R56:
base colour (.32,.015,.015), roughness 1), wider across the shoulders than the torso so
it shows on both sides, with one smaller connected lobe. Same growth timing as R95:
starts after frame 51, 60% at 70, full at 82 (native phase 24) and held to 112.
"""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src=json.loads((HERE.parent/'death_arrow_r95/manifest.json').read_text())
assert sha(bpy.data.filepath)==src['sha256']
scene=bpy.context.scene;rig=bpy.data.objects[src['rig']]
def setf(f):scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
old=bpy.data.objects['Vanguard_R95_Blood_Pool'];old.hide_render=True;old.hide_set(True)
setf(82)
head=lambda n:rig.matrix_world@rig.pose.bones[n].head
centre=head('spine_03');centre.z=0
lateral=head('clavicle_r')-head('clavicle_l');lateral.z=0;lateral.normalize()
along=head('spine_03')-head('pelvis');along.z=0;along.normalize()
# Main pool across the shoulders, plus a lobe toward the right side below the ribs.
LOBES=[dict(name='main',rx=.56,ry=.36,offset=(0,0),z=.0015,n=40,phase=.7),
       dict(name='lobe',rx=.24,ry=.17,offset=(.42,-.16),z=.0018,n=28,phase=2.1)]
verts=[];faces=[]
for lobe in LOBES:
    first=len(verts);ox,oy=lobe['offset']
    verts.append(list(lateral*ox+along*oy+Vector((0,0,lobe['z']))))
    for i in range(lobe['n']):
        a=math.tau*i/lobe['n'];r=1+.09*math.sin(3*a+lobe['phase'])+.05*math.sin(7*a+2*lobe['phase'])
        p=lateral*(ox+lobe['rx']*r*math.cos(a))+along*(oy+lobe['ry']*r*math.sin(a))
        verts.append([p.x,p.y,lobe['z']])
    faces+=[(first,first+1+i,first+1+(i+1)%lobe['n']) for i in range(lobe['n'])]
mesh=bpy.data.meshes.new('R96 blood pool');mesh.from_pydata(verts,[],faces)
mat=bpy.data.materials.new('R96 Blood');mat.use_nodes=True;mat.diffuse_color=(.32,.015,.015,1)
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.32,.015,.015,1);bs.inputs['Roughness'].default_value=1
mesh.materials.append(mat)
pool=bpy.data.objects.new('Vanguard_Death_Blood_R96',mesh);scene.collection.objects.link(pool);pool.location=(centre.x,centre.y,0)
for t,s in [(0,.00001),(51,.00001),(70,.6),(82,1),(112,1)]:pool.scale=(s,s,1);pool.keyframe_insert('scale',frame=t)
setf(0)
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-arrow-death-r96');out.mkdir(parents=True,exist_ok=True)
dest=out/'vanguard_arrow_death_r96.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m=dict(scene=str(dest),sha256=sha(dest),rig=src['rig'],action=src['action'],source_scene=src['scene'],source_sha256=src['sha256'],
    raw_render_root=str(out),native_phase_source_frames=src['native_phase_source_frames'],
    change='Hide R95 dark pool; add Vanguard_Death_Blood_R96 (main 1.12 x 0.72 m across the shoulders plus a 0.48 x 0.34 m lobe, irregular edge) in the Border Rider R54/R56 accepted blood material. Body, equipment, arrow, cameras and timing unchanged.',
    blood=dict(object=pool.name,material=dict(base_color=[.32,.015,.015,1],roughness=1,source='art/border_rider/candidates/shared_mount/death_r54.py (R56 accepted)'),
        lobes=LOBES,centre=list(centre),lateral=list(lateral),along=list(along),growth=[[0,0],[51,0],[70,.6],[82,1],[112,1]]),
    unchanged_phases='Native phases 1-20 (frames <= 45) render identically to R95; the pool is hidden until frame 51',
    status='PROPOSED; author review pending; not exported or installed',author_review='pending')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
print('## R96 blood scene saved',m['sha256'],flush=True)
