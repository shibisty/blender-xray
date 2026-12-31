"""The archives of builds 1616, 1629 and 1632 came without textures\\fx\\fx_noise.dds, and the noise shader of the post-process
target names it: the engine stops. The bridge keeps the noise at zero, so an even grey texture is enough.

usage: make_noise.py <gamedata.xp0> <gamedata>          does nothing when the archive or the folder has the texture
"""
import mmap
import os
import struct
import sys

import xrp

NAME = 'textures\\fx\\fx_noise.dds'


def main(archive, out):
    path = os.path.join(out, *NAME.split('\\'))
    with open(archive, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        if os.path.exists(path) or any(n[0] == NAME for n in xrp.files(m)):
            return
    size = 16
    head = struct.pack('<4s7I44x', b'DDS ', 124, 0x100f, size, size, size * 4, 0, 0)            # caps, height, width, pitch, format
    head += struct.pack('<2I4x5I', 32, 0x41, 32, 0xff0000, 0xff00, 0xff, 0xff000000)            # A8R8G8B8
    head += struct.pack('<I16x', 0x1000)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(head + b'\x80\x80\x80\xff' * (size * size))
    print(NAME)


if __name__ == '__main__':
    main(*sys.argv[1:])
