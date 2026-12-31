"""shaders.xr for the checkpoint of 25 February 2003 (no-1485): the nearest library is of build 1465 (5 March).

Eight days later trees got their own blender (D_TREE). Its record is the same as that of grass (D_STILL), so here the
trees sway like grass; everything else is unchanged.

usage: make_shaders.py <shaders.xr of build 1465> <new shaders.xr>
"""
import importlib.util
import os
import sys

_spec = importlib.util.spec_from_file_location(
    'make_shaders_1105', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '1105', 'make_shaders.py'))
april = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(april)


CLASSES = {'D_TREE': 'D_STILL'}


def convert(d):
    parts, count = [], 0
    for i, c in april.chunks(d):
        if i == april.BLENDERS:
            lib = []
            for k, b in april.chunks(c):
                cls = april.class_name(b)
                lib.append((k, CLASSES[cls].ljust(8).encode()[::-1] + b[8:] if cls in CLASSES else b))
            c, count = april.pack(lib), len(lib)
        parts.append((i, c))
    return april.pack(parts), count


def main(src, dst):
    with open(src, 'rb') as f:
        data, count = convert(f.read())                     # packed only by the .xrp archive itself
    with open(dst, 'wb') as f:
        f.write(data)
    print('%d shaders -> %s' % (count, dst))


if __name__ == '__main__':
    main(*sys.argv[1:3])
