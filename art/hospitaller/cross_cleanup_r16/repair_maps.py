"""Local deterministic inpainting of donor pigment and its stitched normal edge."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
p=argparse.ArgumentParser()
for name in ('arrays','runtime','output'):
    p.add_argument(name,type=Path)
args=p.parse_args();sys.path.insert(0,str(args.runtime))
import cv2
cv2.setNumThreads(2)
args.output.mkdir(parents=True,exist_ok=False)
meta=json.loads((args.arrays/'images.json').read_text())
files={e['name']:e for e in meta['images']}
load=lambda name:np.load(args.arrays/files[name]['file'],mmap_mode='r')
assert len(meta['roles']['donor'])==len(meta['roles']['cloth'])==1
donor=load(meta['roles']['donor'][0]);cloth=load(meta['roles']['cloth'][0])
assert donor.shape==cloth.shape==(4096,4096,4)
red=((donor[:,:,0]-np.maximum(donor[:,:,1],donor[:,:,2]))>.12).astype(np.uint8)
_,labels,stats,_=cv2.connectedComponentsWithStats(red,8)
cx=round(4096*1144/1600);cy=round(4096*(1-1199/1600))
label=int(labels[cy,cx]);assert label and stats[label,cv2.CC_STAT_AREA]>50000
pigment=(labels==label).astype(np.uint8)
wide=cv2.dilate(pigment,np.ones((49,49),np.uint8))>0
normal_kernel=np.ones((17,17),np.uint8)
edge=(cv2.dilate(pigment,normal_kernel)>0) & ~(cv2.erode(pigment,normal_kernel)>0)
valid=cloth[:,:,0]>.5
masks={'diffuse':wide&valid,'normal':edge&valid}
report=dict(opencv=cv2.__version__,method='NS radius 3 diffuse; normal low-frequency repair plus nearby unprinted weave residual; no AI generator',
            donor_component_pixels=int(pigment.sum()),images=[])
for role in ('diffuse','normal'):
    mask=masks[role];assert mask.sum()>1000
    mask_path=args.output/(role+'_repair_mask.npy');np.save(mask_path,mask.astype(np.float32))
    for name in meta['roles'][role]:
        original=load(name);changed=np.array(original)
        if role=='normal':
            # Stitch removal must retain weave, rather than leave a smooth cross-shaped band.
            y,x=np.where(mask);sy=y.copy();sx=x.copy();pending=np.ones(len(y),bool)
            unsafe=cv2.dilate(mask.astype(np.uint8),np.ones((17,17),np.uint8))>0
            for dx,dy in ((32,0),(-32,0),(0,32),(0,-32),(64,0),(-64,0),(0,64),(0,-64),(96,96),(-96,-96)):
                tx=np.clip(x+dx,0,4095);ty=np.clip(y+dy,0,4095)
                take=pending&valid[ty,tx]&~unsafe[ty,tx]
                sx[take]=tx[take];sy[take]=ty[take];pending[take]=False
            assert not pending.any()
        for channel in range(3):
            plane=np.array(original[:,:,channel])
            low=cv2.GaussianBlur(plane,(0,0),4) if role=='normal' else plane
            repaired=cv2.inpaint(low,mask.astype(np.uint8)*255,3,cv2.INPAINT_NS)
            values=repaired[mask]
            if role=='normal':
                values=values+(plane-low)[sy,sx]
            changed[:,:,channel][mask]=np.clip(values,0,1)
        assert np.isfinite(changed).all()
        assert np.array_equal(changed[~mask],original[~mask])
        assert np.array_equal(changed[:,:,3],original[:,:,3])
        path=args.output/('clean_'+files[name]['file']);np.save(path,changed)
        record=dict(source_name=name,file=path.name,role=role,changed_texels=int(mask.sum()),
                    original_pixel_sha256=files[name]['pixel_sha256'],pixel_sha256=hashlib.sha256(changed.tobytes()).hexdigest(),
                    outside_mask_exact=True,alpha_exact=True,mask=mask_path.name,colorspace=files[name]['colorspace'])
        report['images'].append(record)
        for stage,data in (('before',original),('after',changed)):
            crop=np.flipud(data)[2730:3440,2590:3300,:3]
            Image.fromarray(np.uint8(np.clip(crop,0,1)*255)).save(args.output/(role+'_'+stage+'_crop.png'))
    Image.fromarray(np.flipud(mask.astype(np.uint8)*255)[2730:3440,2590:3300]).save(args.output/(role+'_mask_crop.png'))
(args.output/'repair_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
