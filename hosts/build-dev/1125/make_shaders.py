"""shaders.xr for the checkpoint of 30 April 2002 (no-1125): the converter of no-1105, but the blender of a lightmap with
a detail texture (LmBmmD) exists by now; only its unlit pair BmmD (8 May) is still missing.

usage: make_shaders.py <shaders.xr of build 1114> <new shaders.xr>
"""
import importlib.util
import os
import sys

_spec = importlib.util.spec_from_file_location(
    'make_shaders_1105', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '1105', 'make_shaders.py'))
april = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(april)

CLASSES = {'BmmD': 'V'}

if __name__ == '__main__':
    april.main(*sys.argv[1:3], CLASSES)
