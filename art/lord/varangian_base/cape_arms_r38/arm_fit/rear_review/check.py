"""Cached actual source/V2 rear shoulder ray occupancy; no native edit/render."""
import bpy
import hashlib
import json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
OUT=ROOT/'rear_review_v1'
MEDIA=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_media')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    OUT.mkdir(parents=True,exist_ok=False)
    cap=ROOT/'capture_r34_v1';meta=json.loads((cap/'capture.json').read_text())
    assert meta['source_sha256']=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
    assert sha(cap/'motion.npz')==meta['motion_sha256'];old=np.load(cap/'motion.npz',allow_pickle=False)
    audit_path=ROOT/'fit_audit_v2/AUDIT.json';audit=json.loads(audit_path.read_text())
    assert audit['candidate_sha256']=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
    changes_path=ROOT/'fit_audit_v2/changed_motion.npz'
    assert sha(changes_path)==audit['changed_motion_sha256'];changes=np.load(changes_path,allow_pickle=False)
    intent=json.loads((MEDIA/'intent.json').read_text());png=MEDIA/'rear_quarter/000.png'
    receipt=json.loads((MEDIA/'rear_quarter/000.json').read_text())
    assert receipt['scene_frame']==240 and receipt['sha256']==sha(png)
    assert receipt['intent_sha256']==sha(MEDIA/'intent.json')
    scene=bpy.context.scene;scene.render.resolution_x=480;scene.render.resolution_y=576
    scene.render.resolution_percentage=100;scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    cam=bpy.data.objects.new('READ_ONLY matched rear camera',bpy.data.cameras.new('READ_ONLY matched rear camera'))
    scene.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=intent['ortho_scale']
    target=Vector(intent['target']);direction=Vector(intent['views']['rear_quarter'])
    cam.location=target+direction;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();corners=cam.data.view_frame(scene=scene)
    xlo,xhi=min(v.x for v in corners),max(v.x for v in corners)
    ylo,yhi=min(v.y for v in corners),max(v.y for v in corners)
    right=cam.matrix_world.to_3x3()@Vector((1,0,0));up=cam.matrix_world.to_3x3()@Vector((0,1,0))
    axis=direction.normalized()
    trees={};labels={};worlds={}
    for key in ('source','candidate'):
        verts=[];triangles=[];ids=[];worlds[key]={}
        for name,row in meta['objects'].items():
            i=row['index'];world=old[f'world_{i}'][0];tri=old[f'tri_{i}'];poly=old[f'polygon_{i}']
            if key=='candidate' and 'candidate__'+name in changes:
                world=changes['candidate__'+name][0];tri=changes['candidate__tri__'+name]
                assert len(tri)==len(poly)
            worlds[key][name]=(world,tri)
            offset=len(verts);verts.extend(world.tolist());triangles.extend((tri+offset).tolist())
            ids.extend((name,int(j),int(p)) for j,p in enumerate(poly))
        trees[key]=BVHTree.FromPolygons(verts,triangles,all_triangles=True,epsilon=0);labels[key]=ids
    # Root's cited opening is the visible right-rear shoulder slot, not the
    # forward decorated plate stain corrected in V2. A wider box also captures
    # the surrounding armor and existing support, retaining all owner labels.
    roi=(218,195,273,271)
    rows=[];counts={key:{} for key in trees};transitions={};examples=[]
    for y in range(roi[1],roi[3]):
        for x in range(roi[0],roi[2]):
            px=xlo+(x+.5)/480*(xhi-xlo);py=yhi-(y+.5)/576*(yhi-ylo)
            origin=cam.location+right*px+up*py
            results={}
            for key,tree in trees.items():
                hit,normal,index,distance=tree.ray_cast(origin,-axis,10)
                name=labels[key][index][0] if index is not None else None
                counts[key][str(name)]=counts[key].get(str(name),0)+1
                results[key]={'object':name,'native_triangle':labels[key][index][1] if index is not None else None,
                              'native_polygon':labels[key][index][2] if index is not None else None,
                              'world':list(hit) if hit is not None else None,'distance':distance}
            a,b=results['source'],results['candidate'];transition=str(a['object'])+' -> '+str(b['object'])
            transitions[transition]=transitions.get(transition,0)+1
            changed=a['object']!=b['object']
            if not changed and a['world'] is not None:changed=np.linalg.norm(np.array(a['world'])-np.array(b['world']))>1e-6
            if (232<=x<249 and 210<=y<252) or changed:
                rows.append({'pixel':[x,y],'source':a,'candidate':b,'changed_owner_or_point':bool(changed)})
            if [x,y] in ([237,225],[239,232],[240,242],[244,251],[233,230]):
                examples.append({'pixel':[x,y],'source':a,'candidate':b,'changed':bool(changed)})
    image=bpy.data.images.load(str(png),check_existing=False)
    pixels=np.empty(480*576*4,np.float32);image.pixels.foreach_get(pixels);pixels=pixels.reshape(576,480,4)[::-1]
    bpy.data.images.remove(image)
    for row in examples:row['actual_candidate_rgb']=pixels[row['pixel'][1],row['pixel'][0],:3].tolist()
    report={'status':'BOUNDED ACTUAL SAVED REAR SHOULDER OCCUPANCY COMPARISON; NO MODEL CHANGE OR RENDER',
            'source_sha256':meta['source_sha256'],'candidate_sha256':audit['candidate_sha256'],
            'recipe_sha256':sha(__file__),'source_capture_sha256':sha(cap/'capture.json'),
            'source_motion_sha256':sha(cap/'motion.npz'),'candidate_audit_sha256':sha(audit_path),
            'candidate_changed_motion_sha256':sha(changes_path),'media_intent_sha256':sha(MEDIA/'intent.json'),
            'media_png_sha256':sha(png),'source_phase':240,'camera':{'direction':list(direction),'target':list(target),
                'ortho_scale':cam.data.ortho_scale,'local_x_bounds':[xlo,xhi],'local_y_bounds':[ylo,yhi],'resolution':[480,576]},
            'pixel_roi_exclusive':list(roi),'roi_ray_count':(roi[2]-roi[0])*(roi[3]-roi[1]),
            'surface_counts':counts,'owner_transitions':transitions,'exact_dark_slot_examples':examples,
            'records':rows,'native_saves':0,'native_solves':0,'rendered_images':0,
            'limits':'Actual cached nineteen relevant arm/torso surfaces at source240 plus separately captured actual V2 cloth. Other equipped surfaces are excluded from these rays, so no global visibility claim; their role near this bounded shoulder region must be checked. Rays use the frozen media orthographic camera and no shading. An empty ray is only absence in the declared mesh union; a dark hit can be shadowed material. Pixel/source render comparison and author acceptance remain separate.'}
    (OUT/'REAR_COMPARISON.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('surface_counts','owner_transitions','exact_dark_slot_examples')},indent=2),flush=True)

if __name__=='__main__':main()
