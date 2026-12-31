"""shaders.xr for build 1254 (6 December 2002): its own library did not survive, the nearest one is of build 1265.

Eleven days later the environment-mapped model blender (MODELEbB) appeared and the detailed vertex blender (BmmD) lost
its texture. Here the first becomes the plain model blender and the second the plain vertex one.

usage: make_shaders.py <shaders.xr of build 1265> <new shaders.xr>
"""
import importlib.util
import os
import sys

_spec = importlib.util.spec_from_file_location(
    'make_shaders_1105', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '1105', 'make_shaders.py'))
april = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(april)

april.ALIASES = {}                                          # no names of April here
CLASSES = {'MODELEbB': 'MODEL', 'BmmD': 'V'}

if __name__ == '__main__':
    april.main(*sys.argv[1:3], CLASSES)
