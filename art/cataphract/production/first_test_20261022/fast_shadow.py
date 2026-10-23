"""Same Pillow polygon union, with vectorized coordinate conversion, not a new shadow."""
import numpy as np
from PIL import Image,ImageDraw
def shadow_coverage(points,triangles,size,ss):
    w,h=size;big=Image.new('L',(w*ss,h*ss),0);draw=ImageDraw.Draw(big)
    # Pillow truncates each supplied float coordinate to integer. Doing that
    # once avoids six NumPy scalar conversions for every triangle.
    polygons=(np.asarray(points)*ss-.5)[triangles].astype(np.int32).reshape(-1,6).tolist()
    for xy in polygons:draw.polygon(xy,fill=255)
    return big.resize((w,h),Image.Resampling.LANCZOS)
