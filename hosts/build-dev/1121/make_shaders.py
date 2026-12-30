"""shaders.xr for the checkpoint of 26 July 2002 (no-1121).

The July library did not survive. The nearest one is in the archive of build 1154 (28 August 2002): the same blenders,
records and matrices. Only the blender of models (MODEL) is newer than the July engine: its shaders become the screen
blender with lighting, as they were in build 1096 (1 June).

usage: make_shaders.py <shaders.xr of build 1154> <new shaders.xr>
"""
import importlib.util
import os
import struct
import sys

_spec = importlib.util.spec_from_file_location(
    'make_shaders_1105', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '1105', 'make_shaders.py'))
april = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(april)


def opaque(b):
    """A lit alpha-tested model -> the same without alpha: "Blending" (the first number after the names) = SET."""
    p = b.index(b'Blending\0', april.DESC) + len(b'Blending\0')
    return b[:p] + struct.pack('<I', 0) + b[p + 4:]


def convert(d):
    src = dict(april.chunks(d))
    lib = {april.text(b[8:136]): b for _, b in april.chunks(src[april.BLENDERS])}
    model = opaque(lib['models\\model_aref'])
    for name, b in lib.items():
        if april.class_name(b) == 'MODEL':
            lib[name] = april.rename(model, name)
    parts = [(i, c) for i, c in april.chunks(d) if i != april.BLENDERS]
    parts.append((april.BLENDERS, april.pack(enumerate(lib.values()))))
    return april.pack(parts), len(lib)


def main(src, dst):
    with open(src, 'rb') as f:
        b = f.read()
    if b[:8] != april.SIGN:
        sys.exit('%s: not a shader library of build 1154' % src)
    data, count = convert(april.lzhuf.decompress(b[8:]))
    with open(dst, 'wb') as f:
        f.write(april.SIGN + april.lzhuf.compress(data))
    print('%d shaders -> %s' % (count, dst))


if __name__ == '__main__':
    main(*sys.argv[1:3])
