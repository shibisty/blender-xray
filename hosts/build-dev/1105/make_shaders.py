"""shaders.xr for the checkpoint of 10 April 2002 (no-1105).

The April library did not survive. The nearest one is in the archive of build 1114 (19 May 2002): the same blenders,
records and matrices. Three things are newer than the April engine and are brought back here:
- the blend mode "MUL_2X (B^D)" of the screen blender becomes "MUL_2X";
- blenders with a detail texture (BmmD, LmBmmD) become the plain ones and lose the detail;
- names the April engine still asks for are added as copies of the closest shader.

usage: make_shaders.py <shaders.xr of build 1114> <new shaders.xr>
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import lzhuf

SIGN = b'shENGINE'
CONSTANTS, MATRICES, BLENDERS = 0, 1, 2                     # chunks; 3 is the list of names for the editor
DESC = 176                                                  # CBlender_DESC: class, name[128], computer[32], time, version
CLASSES = {'BmmD': 'V', 'LmBmmD': 'LM'}
ALIASES = {                                                 # name of April -> shader of May
    'null': 'hud\\default',
    'flares': 'effects\\flare',
    'sprite': 'particles\\add',
    'model_aref': 'models\\model_aref',
    'effects\\blur': 'effects\\screen_set',
    'effects\\shadow_texture': 'effects\\screen_set',
    'effects\\shadow_world': 'effects\\shadow',
}


def chunks(d):
    p, out = 0, []
    while p + 8 <= len(d):
        i, n = struct.unpack_from('<II', d, p)
        out.append((i & 0x7fffffff, d[p + 8:p + 8 + n]))
        p += 8 + n
    return out


def pack(items):
    return b''.join(struct.pack('<II', i, len(c)) + c for i, c in items)


def text(b):
    return b.split(b'\0')[0].decode('latin-1')


def class_name(b):
    return b[:8][::-1].decode('latin-1').rstrip()


def base_size(b):
    """Size of the record part common for all blenders: description, two markers, two numbers, two names."""
    p = DESC
    for size in (0, 12, 4, 0, 64, 64):
        p = b.index(b'\0', p + 4) + 1 + size
    return p


def downgrade(b, classes):
    cls = class_name(b)
    if cls in classes:
        return classes[cls].ljust(8).encode()[::-1] + b[8:base_size(b)]
    if cls == 'S_SET':
        p = b.index(b'\0', base_size(b) + 4) + 1            # "Blending": selected, count, items
        if struct.unpack_from('<I', b, p)[0] == 6:
            return b[:p] + struct.pack('<I', 4) + b[p + 4:]
    return b


def rename(b, name):
    return b[:8] + name.encode('latin-1').ljust(128, b'\0') + b[136:]


def convert(d, classes=CLASSES):
    src = dict(chunks(d))
    lib = {text(b[8:136]): downgrade(b, classes) for _, b in chunks(src[BLENDERS])}
    for new, old in ALIASES.items():
        if new not in lib:
            lib[new] = rename(lib[old], new)
    # the April loader closes a chunk without checking that it exists
    constants = src.get(CONSTANTS) or b'xrb\0' + struct.pack('<I4f', 0, 1, 0, 0, 1) * 4
    return pack([(CONSTANTS, constants), (MATRICES, src[MATRICES]), (BLENDERS, pack(enumerate(lib.values())))]), len(lib)


def main(src, dst, classes=CLASSES):
    with open(src, 'rb') as f:
        b = f.read()
    if b[:8] != SIGN:
        sys.exit('%s: not a shader library of build 1114' % src)
    data, count = convert(lzhuf.decompress(b[8:]), classes)
    with open(dst, 'wb') as f:
        f.write(SIGN + lzhuf.compress(data))
    print('%d shaders -> %s' % (count, dst))


if __name__ == '__main__':
    main(*sys.argv[1:3])
