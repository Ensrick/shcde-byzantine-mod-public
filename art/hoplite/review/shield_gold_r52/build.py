"""Only replace R50's cream paint constant with Sentinel's recorded gold."""
import ast
import hashlib
import json
import shutil
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).absolute().parent
ROOT=HERE.parents[3]
HOP=ROOT/'art/hoplite'
OUT=Path('C:/CodexArtReviews/hoplite_shield_gold_r52')
INPUT=json.loads((HOP/'game_ready_r50/inputs.json').read_bytes())
REFERENCE=ROOT/'art/sentinel/review/shields_finish_r63/artwork_checks.json'
ref=json.loads(REFERENCE.read_bytes())
rgb=tuple(int(ref['gold'][i:i+2],16)/255 for i in (1,3,5))
linear=tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)+(1.,)
sys.path.insert(0,str(HOP/'gear'))
import beard_variant
scope={'bpy':bpy,'beard_variant':beard_variant,'hashlib':hashlib,'json':json}
shader=(HOP/'shield_icon_candidate/patterns_round4/audit.py').read_text(encoding='utf-8')
node=next(n for n in ast.parse(shader).body if isinstance(n,ast.FunctionDef) and n.name=='shader_digest')
exec(compile(ast.get_source_segment(shader,node),'<shader>','exec'),scope)
scope['scope']=scope
audit=(HOP/'shield_icon_candidate/smooth_face_r5/build_audit.py').read_text(encoding='utf-8')
node=next(n for n in ast.parse(audit).body if isinstance(n,ast.FunctionDef) and n.name=='snapshot')
exec(compile(ast.get_source_segment(audit,node),'<snapshot>','exec'),scope)

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def graph(mat):
    nodes=[]
    for n in mat.node_tree.nodes:
        sockets=[]
        for side in ('inputs','outputs'):
            for s in getattr(n,side):
                if n.name=='Hoplite_Pale_Cream_Gold' and side=='outputs':continue
                if not hasattr(s,'default_value'):continue
                v=s.default_value
                try:v=tuple(v)
                except TypeError:pass
                sockets.append((side,s.identifier,v))
        nodes.append((n.name,n.bl_idname,sockets))
    links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links)
    return repr((nodes,links))

result={'schema':'hoplite_gold_r52/1','status':'source candidate, author review pending; not installed',
    'reference':{'path':str(REFERENCE.relative_to(ROOT)),'sha256':sha(REFERENCE),'gold_srgb':ref['gold'],'gold_linear_rgba':linear},
    'preserved_white_patterns':['flower_border','crescent_star'],'patterns':{}}
for pattern in ('chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star'):
    source=ROOT/INPUT['patterns'][pattern]['scene']
    assert sha(source)==INPUT['patterns'][pattern]['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source))
    obj=bpy.data.objects['Byzantine_Left_Forearm_Shield']
    assert sum(p.material_index==0 for p in obj.data.polygons)==576
    mat=obj.material_slots[0].material
    mat_name=mat.name
    old=scope['snapshot'](obj)
    oldgraph=graph(mat)
    paint=mat.node_tree.nodes['Hoplite_Pale_Cream_Gold']
    oldvalue=list(paint.outputs[0].default_value)
    paint.outputs[0].default_value=linear
    assert graph(mat)==oldgraph
    dest=OUT/'candidates'/pattern
    dest.mkdir(parents=True,exist_ok=True)
    candidate=dest/f'hoplite_{pattern}.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    obj=bpy.data.objects['Byzantine_Left_Forearm_Shield'];new=scope['snapshot'](obj)
    for key in old:
        if key=='materials':
            assert all(new[key][n]==v for n,v in old[key].items() if n!=mat_name)
        else:assert old[key]==new[key],key
    mat=obj.material_slots[0].material
    assert graph(mat)==oldgraph
    assert max(abs(a-b) for a,b in zip(mat.node_tree.nodes['Hoplite_Pale_Cream_Gold'].outputs[0].default_value,linear))<1e-7
    manifest=json.loads((source.parent/'manifest.json').read_bytes())
    manifest.update(pattern=pattern,source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),
        status=result['status'],gold_palette={'srgb_hex':ref['gold'],'linear_rgba':linear,'reference':str(REFERENCE.relative_to(ROOT))})
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    shutil.copy2(source.parent/'sprite_config.candidate.json',dest/'sprite_config.candidate.json')
    result['patterns'][pattern]={'source_sha256':sha(source),'candidate':str(candidate),'candidate_sha256':sha(candidate),
        'paint_faces':576,'old_linear_rgba':oldvalue,'new_linear_rgba':linear,
        'fresh_reopen':True,'all_geometry_uv_weights_mounts_images_pose_and_other_materials_exact':True,
        'material_links_and_other_socket_values_exact':True,'only_changed_node':'Hoplite_Pale_Cream_Gold output default_value'}
    print('GOLD CANDIDATE',pattern,flush=True)
(HERE/'candidate_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
