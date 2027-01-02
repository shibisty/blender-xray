"""The archives of builds 1616, 1629 and 1632 came without textures\\fx\\fx_noise.dds, and the noise shader of the post-process
target names it: the engine stops. The bridge keeps the noise at zero, so an even grey texture is enough.
The same goes for the loading bar: build 2307 names its texture, and the resources of 2232 do not have it. The museum never shows it.

usage: make_noise.py <gamedata> <archive> ...          makes only the textures that neither the archives nor the folder have
"""
import mmap
import os
import struct
import sys

import xrp

NAMES = 'textures\\fx\\fx_noise.dds', 'textures\\ui\\ui_load_progress_bar.dds'


def main(out, *archives):
    missing = {n for n in NAMES if not os.path.exists(os.path.join(out, *n.split('\\')))}
    for archive in archives:
        with open(archive, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            missing -= {n[0] for n in xrp.files(m, xrp.is_db(archive))}
    size = 16
    head = struct.pack('<4s7I44x', b'DDS ', 124, 0x100f, size, size, size * 4, 0, 0)            # caps, height, width, pitch, format
    head += struct.pack('<2I4x5I', 32, 0x41, 32, 0xff0000, 0xff00, 0xff, 0xff000000)            # A8R8G8B8
    head += struct.pack('<I16x', 0x1000)
    for name in sorted(missing):
        path = os.path.join(out, *name.split('\\'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(head + b'\x80\x80\x80\xff' * (size * size))
        print(name)


if __name__ == '__main__':
    main(*sys.argv[1:])
