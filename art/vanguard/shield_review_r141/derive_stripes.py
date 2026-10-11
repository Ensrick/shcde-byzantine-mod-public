"""Measure continuous stripe fields from original approved source artwork.

No image is edited. Clipped paint silhouettes cannot be copied to a different
shield outline; retain their interior direction, phase, width and paint color
in a continuous 3D shader instead.
"""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[2]
rows=[]
for key in ('diagonal_white','diagonal_gold'):
 source=R/'art/vanguard/appearance_r125/artwork'/(key+'.png')
 a=np.array(Image.open(source).convert('RGBA'));height,width=a.shape[:2]
 alpha=a[:,:,3]>128;x=width//2
 starts=np.flatnonzero((~alpha[:-1,x])&alpha[1:,x])+1
 ends=np.flatnonzero(alpha[:-1,x]&(~alpha[1:,x]))+1
 start=min(starts,key=lambda y:abs(y-height*.28));end=min(y for y in ends if y>start)
 points=[]
 for column in range(width//3,2*width//3):
  edges=np.flatnonzero((~alpha[:-1,column])&alpha[1:,column])+1
  y=min(edges,key=lambda y:abs(y-(start+.5*(column-x))))
  assert abs(y-(start+.5*(column-x)))<4
  points.append((column,y))
 slope,intercept=np.polyfit(*np.array(points).T,1)
 residual=max(abs(y-(slope*xx+intercept)) for xx,y in points)
 period=float(np.median(np.diff(starts[1:-1])))
 c=np.median(a[:,:,:3][a[:,:,3]>250],axis=0)/255
 linear=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
 rows.append({'key':key,'source':source.relative_to(R).as_posix(),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),
  'imageSize':[width,height],'slopeUV':float(slope*width/height),'phaseUV':float(intercept/height),
  'periodUV':period/height,'paintRatio':float((end-start)/period),'paintLinearRGB':linear.tolist(),
  'maximumInteriorLineResidualPixels':float(residual),'sourceInteriorSamples':len(points),
  'method':'Interior alpha boundary least-squares, center-line period/width and opaque paint median; physical 3D source projection retained.'})
(H/'stripe_reference.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
