"""Build 1935 loads a second, small copy of every sky, <name>#small. Its own data does not have them yet: the loader stops at
the first one. Only R2 lights the scene with them, the renderer shown here (R1) never reads them, so each one is a plain grey
cube map of 4x4 points.

usage: make_data.py <gamedata.xp0> <gamedata>      (environment.ltx is already unpacked into <gamedata>)
"""
import os
import re
import struct
import sys

CUBE = 0xFE00                                       # DDSCAPS2: a cube map with all six faces
GREY = struct.pack('<2HI', 0x8410, 0x8410, 0)       # one DXT1 block


def dds():
    head = struct.pack('<7I44x', 124, 0x81007, 4, 4, len(GREY), 0, 0)
    head += struct.pack('<2I4s20x', 32, 4, b'DXT1') + struct.pack('<2I12x', 0x1008, CUBE)
    return b'DDS ' + head + GREY * 6


def main(archive, out):
    with open(os.path.join(out, 'environment.ltx'), encoding='cp1251') as f:
        names = {n.lower() for n in re.findall(r'^\s*sky_texture\s*=\s*([^\s;]+)', f.read(), re.M)}
    for n in sorted(names):
        path = os.path.join(out, 'textures', *(n + '#small.dds').split('\\'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(dds())
    print(len(names), 'small skies')


if __name__ == '__main__':
    main(*sys.argv[1:])
