"""Lossless format conversion of user textile; no image editing."""
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent
src=Path('C:/Users/danjo/Downloads/geometric-ethnic-oriental-seamless-pattern-260nw-2575813131.webp')
im=Image.open(src).convert('RGB');dest=H/'textures/arabic_textile_reference.png';im.save(dest)
assert list(Image.open(dest).getdata())==list(im.getdata())
print(im.size,dest)
