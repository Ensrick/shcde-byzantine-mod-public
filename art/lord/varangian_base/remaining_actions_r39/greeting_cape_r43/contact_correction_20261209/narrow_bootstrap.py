"""Reach the third greeting cape trial from Blender's Python entry point."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from narrow_trial import bootstrap

bootstrap()
