"""Preserve downloaded reference; convert source pixels to packed PNG for Blender."""
from pathlib import Path
from PIL import Image
import hashlib,json
H=Path(__file__).resolve().parent;(H/'textures').mkdir(exist_ok=True)
src=Path.home()/'Downloads/arabian-fabrics-001.webp';im=Image.open(src).convert('RGB')
dest=H/'textures/arabian_fabrics_reference.png';im.save(dest)
assert Image.open(dest).convert('RGB').tobytes()==im.tobytes()
(H/'texture_source.json').write_text(json.dumps({'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'converted':str(dest),'converted_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'dimensions':list(im.size),'conversion':'Pixel-identical RGB PNG; no motif redraw or source image alterations. Shader samples the upper repeating pattern field.'},indent=2))
