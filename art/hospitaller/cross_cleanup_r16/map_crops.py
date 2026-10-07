"""Small private views of the original donor emblem's atlas location."""
import argparse
from PIL import Image
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);args=p.parse_args()
for index in (0,1,2,3,5,6,7):
    image=Image.open(args.folder/f'map_{index:02}.png')
    assert image.size==(4096,4096)
    image.crop((2590,2730,3300,3440)).save(args.folder/f'cross_crop_{index:02}.png')
