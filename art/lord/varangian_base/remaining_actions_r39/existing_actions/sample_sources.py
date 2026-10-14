"""Read-only complete approved-source sampling. No source or native save."""
from __future__ import annotations
import bpy, hashlib, json, sys, math, time, ctypes, gc
from pathlib import Path
import numpy as np

SOURCES = [
    ('rest', 'D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Alert_Idle.blend', '2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7',0,90),
    ('overhead','D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Overhead.blend','cf76f8df812a3c56f2146c65620094ba337f223a4bde2b7a72668da5fc47595e',0,90),
    ('sweep','D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Horizontal.blend','b17752f73dde18d6cc7cd38fa8c561bdb5cb0b4b03baf61ee5166d585aedd916',0,88),
    ('right_diagonal','D:/CodexArtBackups/lord-varangian/right_diagonal_r6b/body/Lord_Right_Diagonal_R6B_BODY.blend','874651e2999fb2e0939fb0af6f246515e5b300b2023d288110bad9136ab9cb74',0,90),
    ('death','D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend','f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9',0,162),
]
CAL = Path('D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json')
CAL_HASH='f3aaab0d603b8bb5a8c1b11ee87913b8850b9832d5aa3fc637d35f943065c870'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def memory():
    class MemoryStatus(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total_phys',ctypes.c_ulonglong),('avail_phys',ctypes.c_ulonglong),('total_page',ctypes.c_ulonglong),('avail_page',ctypes.c_ulonglong),('total_virtual',ctypes.c_ulonglong),('avail_virtual',ctypes.c_ulonglong),('avail_extended',ctypes.c_ulonglong)]
    x=MemoryStatus();x.length=ctypes.sizeof(x);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(x));return int(x.avail_phys)
def curves(a):
    if a is None:return []
    if getattr(a,'is_action_layered',False):return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
    return list(a.fcurves)
def action_record(ob):
    ad=ob.animation_data;a=ad.action if ad else None
    return dict(name=ob.name,type=ob.type,parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,
        matrix_world=[list(r) for r in ob.matrix_world],matrix_parent_inverse=[list(r) for r in ob.matrix_parent_inverse],
        rotation_mode=ob.rotation_mode,action=a.name if a else None,slot=getattr(getattr(ad,'action_slot',None),'identifier',None),
        action_range=list(a.frame_range) if a else None,curves=[dict(path=f.data_path,index=f.array_index,keys=[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]) for f in curves(a)],
        drivers=[dict(path=f.data_path,index=f.array_index,expression=f.driver.expression) for f in ad.drivers] if ad else [])

out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
selection=set(sys.argv[sys.argv.index('--')+2:])
selected=[s for s in SOURCES if not selection or s[0] in selection]
assert selected and (not selection or selection=={s[0] for s in selected}),('Unknown source selection',selection)
assert sha(CAL)==CAL_HASH,'Changed source palm calibration'
cal=json.loads(CAL.read_text(encoding='utf-8-sig'));palms={s:np.array(cal['palm_'+s]) for s in ('l','r')}
receipt=dict(status='RUNNING read-only exact-source capture',recipe=str(Path(__file__).resolve()),recipe_sha256=sha(__file__),calibration=str(CAL),calibration_sha256=CAL_HASH,sources=[])
dump(out/'RECEIPT.json',receipt)
for name,path,expected,start,end in selected:
    avail=memory();assert avail>=3*1024**3,('Source-open memory gate',name,avail)
    assert sha(path)==expected,('Changed source',name)
    print('## SOURCE_BEGIN',name,path,'free_bytes',avail,flush=True);t=time.monotonic()
    bpy.ops.wm.open_mainfile(filepath=path)
    sc=bpy.context.scene;assert sc.render.fps==30 and sc.render.fps_base==1,(name,'Unexpected native clock',sc.render.fps,sc.render.fps_base)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace'];names=sorted(rig.pose.bones.keys())
    metadata=dict(source=path,sha256=expected,range=[start,end],fps=sc.render.fps,fps_base=sc.render.fps_base,
        rig=rig.name,bones=names,rest={n:dict(matrix=[list(r) for r in rig.data.bones[n].matrix_local],parent=rig.data.bones[n].parent.name if rig.data.bones[n].parent else None) for n in names},
        animated_objects=[action_record(o) for o in bpy.data.objects if o.animation_data or o.type=='ARMATURE' or o.name in ('Lord_Mace','Varangian_Core_danish_axe_Weapon')],
        disabled_cloth=[])
    # Only original cloth affects cache access; disabling it in read-only memory
    # cannot alter the actor's native armature/prop action. It is explicitly logged.
    for ob in bpy.data.objects:
        for mod in ob.modifiers:
            if mod.type=='CLOTH' and mod.show_viewport:
                metadata['disabled_cloth'].append(dict(object=ob.name,modifier=mod.name));mod.show_viewport=False
    phases=np.arange(start,end+.25,.5,dtype=float);N=len(phases);B=len(names)
    basis=np.empty((N,B,4,4));pose=np.empty_like(basis);world=np.empty((N,4,4));weapon=np.empty_like(world);chest=np.empty_like(world);grip=np.empty((N,2,4,4))
    for i,f in enumerate(phases):
        sc.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
        world[i]=np.array(rig.matrix_world);weapon[i]=np.array(mace.matrix_world);chest[i]=world[i]@np.array(rig.pose.bones['spine_03'].matrix)
        for j,n in enumerate(names):basis[i,j]=np.array(rig.pose.bones[n].matrix_basis);pose[i,j]=np.array(rig.pose.bones[n].matrix)
        for j,s in enumerate(('l','r')):grip[i,j]=world[i]@np.array(rig.pose.bones['hand_'+s].matrix)@palms[s]
        if i%60==0:print('## SOURCE_PHASE',name,float(f),flush=True)
    p=out/(name+'.npz');np.savez_compressed(p,phases=phases,basis=basis,pose=pose,world=world,mace=weapon,chest=chest,palms=grip)
    metadata.update(sample_count=N,samples_file=str(p),samples_sha256=sha(p),source_after_sha256=sha(path),elapsed_seconds=time.monotonic()-t,
        scope='Full main-body basis/evaluated poses, world/chest/two calibrated palms/actual mace at every half original frame. Original active rig/prop curves and rest captured. Cloth disabled in read-only memory only. No source save; not a current-model action or contact/visual pass.')
    assert metadata['source_after_sha256']==expected
    dump(out/(name+'.json'),metadata);receipt['sources'].append(dict(name=name,metadata=str(out/(name+'.json')),metadata_sha256=sha(out/(name+'.json')),samples=str(p),samples_sha256=sha(p),source_sha256=expected,source_after_sha256=expected,count=N));dump(out/'RECEIPT.json',receipt)
    print('## SOURCE_DONE',name,N,metadata['elapsed_seconds'],flush=True)
    # A fresh empty in-memory file releases the previous source scene before the
    # next open; it writes no native. Keep the same3GiB actual free-memory gate.
    bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect()
receipt['status']='COMPLETE read-only exact-source capture';dump(out/'RECEIPT.json',receipt);print('## COMPLETE',str(out/'RECEIPT.json'),flush=True)
