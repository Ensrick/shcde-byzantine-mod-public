"""Record original annotated pixels and connected dot centroids, no image edits."""
import hashlib,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent;ROOT=H.parents[3];D=Path('C:/Users/danjo/Downloads')
rows=[]
for i,view in enumerate(('left','diagonal_front_right','right'),1):
    src=D/f'Gemini_Generated_Image_dw7510dw7510dw75 {i}.png';dest=H/f'author_marked_{i}_{view}.png';shutil.copy2(src,dest)
    rgb=np.array(Image.open(dest).convert('RGB'));r,g,b=[rgb[:,:,j] for j in range(3)]
    masks={'left_arm_yellow':(r>230)&(g>230)&(b<40),'right_arm_blue':(r<40)&(g<40)&(b>230),'left_leg_green':(r<40)&(g>230)&(b<40),'right_leg_red':(r>230)&(g<40)&(b<80)}
    joints={}
    for name,mask in masks.items():
        pixels=set(zip(*np.where(mask)));clusters=[]
        while pixels:
            first=pixels.pop();queue=[first];group=[]
            while queue:
                y,x=queue.pop();group.append((y,x))
                for p in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                    if p in pixels:pixels.remove(p);queue.append(p)
            if len(group)>100:
                a=np.array(group);clusters.append({'x':float(a[:,1].mean()),'y':float(a[:,0].mean()),'pixels':len(group)})
        clusters.sort(key=lambda c:c['y']);assert len(clusters)==3,(view,name,clusters)
        labels=('shoulder','elbow','hand') if 'arm' in name else ('hip','knee','heel')
        joints[name]=dict(zip(labels,clusters))
    rows.append({'index':i,'view':view,'path':dest.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size':[rgb.shape[1],rgb.shape[0]],'joints':joints})
doc={'schema':'hoplite_author_marked_reference/1','views':rows,'author_mapping':'1 left profile,2 diagonal front slightly from right,3 right profile; green left leg, yellow left arm, blue right arm, red right leg. Arm dots shoulder/elbow/hand; leg dots hip/knee/heel. Obscured positions are intentional author estimates.','limits':'Pixel positions from separately generated views are pose targets, not calibrated multi-camera triangulation or medical anatomy measurements.'}
(H/'author_markers.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8');print('Pinned all3 author marker images and36 dot centroids')
