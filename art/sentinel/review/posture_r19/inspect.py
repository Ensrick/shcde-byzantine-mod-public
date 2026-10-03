"""Identify current arm surfaces and independently inspect an available human FBX."""
import importlib.util,json,sys,zipfile
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
ART=HERE.parents[2]
OUT=HERE/'out';OUT.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('sentinel_r18',HERE.parent/'strap_r18/refine.py')
r18=importlib.util.module_from_spec(spec);spec.loader.exec_module(r18)
shot=r18.shot

def source():
    archive=Path('C:/Users/danjo/Downloads/Archer_FBX.zip')
    with zipfile.ZipFile(archive) as z:
        (HERE/'Archer.fbx').write_bytes(z.read('Archer.FBX'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(HERE/'Archer.fbx'))
    report={'archive_sha256':shot.sha(archive),'fbx_sha256':shot.sha(HERE/'Archer.fbx'),
        'objects':[{'name':o.name,'type':o.type,'dimensions':list(o.dimensions)} for o in bpy.data.objects],
        'rigs':{o.name:{'bones':[b.name for b in o.data.bones],'scale':list(o.scale)} for o in bpy.data.objects if o.type=='ARMATURE'},
        'actions':[{'name':a.name,'range':list(a.frame_range),'curves':len(a.fcurves) if a.is_action_legacy else None} for a in bpy.data.actions]}
    (HERE/'archer_source_inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    print('## Human FBX inventory',report['actions'],flush=True)

def inspect():
    r18.r17.HERE=HERE
    sen=r18.setup(True)
    frames=r18.poses(sen)
    report={'mesh_regions':{},'poses':[]}
    for name in ('Male_Peasant_Arms','Male_Peasant_Body','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Byzantine_Quilted_Cuirass'):
        o=bpy.data.objects[name];groups={g.index:g.name for g in o.vertex_groups}
        selected={}
        for side in ('l','r'):
            chain=set(frames[0]['pose'].subtree('upperarm_'+side))
            ids=[v.index for v in o.data.vertices if sum(g.weight for g in v.groups if groups[g.group] in chain)>.5]
            selected[side]={'vertices':len(ids),'faces':sum(any(v in set(ids) for v in p.vertices) for p in o.data.polygons)}
        report['mesh_regions'][name]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'arms':selected,
            'modifiers':[{'type':m.type,'name':m.name,'show':m.show_viewport,'volume':getattr(m,'use_deform_preserve_volume',None)} for m in o.modifiers]}
    shot.OUT=OUT
    for block,phase in (('draw',1),('draw',4),('draw',6),('draw',8),('release',8)):
        f=next(f for f in frames if (f['block'],f['phase'])==(block,phase))
        front=sen.H.to_3x3()@sen.chest_front(f['pose']);zero=-90-__import__('math').degrees(__import__('math').atan2(front.y,front.x))
        for label,delta in (('front',0),('side',90),('threequarter',45)):
            shot.render(sen,f,'before_'+label,zero+delta)
        # Remove obstructing equipment only for the explicitly labeled diagnostic.
        hidden=sen.review_shield+[sen.quiver,bpy.data.objects['Hip_Quiver_Strap']]
        for o in hidden:o.hide_render=True
        shot.render(sen,f,'before_unobstructed',zero)
        for o in hidden:o.hide_render=False
        row={'block':block,'phase':phase,'joints':{n:list(f['pose'].head(n)) for n in ('pelvis','spine_03','Head','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')},
             'wrist':{s:shot.bs.br.wrist_bend(f['pose'],s,sen.grip[s]['straight']) for s in ('l','r')}}
        report['poses'].append(row)
    (HERE/'anatomy_inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    print('## Actual arm selections',report['mesh_regions'],flush=True)

if __name__=='__main__':
    {'source':source,'inspect':inspect}[sys.argv[sys.argv.index('--')+1]]()
