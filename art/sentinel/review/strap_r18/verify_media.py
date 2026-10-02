"""Read actual encoded video metadata via Blender's bundled decoder."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
source = HERE.parent / 'quiver_r17/verify_media.py'
exec(compile(source.read_text(),str(source),'exec'),{'__file__':__file__,'__name__':'__main__'})
