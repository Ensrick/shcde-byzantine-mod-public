"""Launch the verified fast trial from Blender's embedded Python."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fast_worker import main

main()
