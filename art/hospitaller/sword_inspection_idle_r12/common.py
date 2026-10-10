"""Exact approved equipment source and scoped native inspection dependencies."""
import hashlib
import importlib.util
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'rest_arm_tuck_r10'))
import build as prior

SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-equipment-size-r11-20261009/candidate_n/equipment_size_r11.blend')
HASH = '6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1'
ROOT = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-sword-inspection-r12-20261009')
P = 'mixamorig:'
SWORD = prior.SWORD
GARMENTS = ('R9 | posed static mantle', 'R6 | fitted static cloak')
fit = prior.fit


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


native = module('r12_native_anatomy', HERE.parent / 'rest_elbow_r7/guard.py')


def open_source():
    assert sha(SOURCE) == HASH
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(270)
    prior.select(bpy.context.scene, 'templar_heater')
    return bpy.context.scene, bpy.data.objects['Templar']
