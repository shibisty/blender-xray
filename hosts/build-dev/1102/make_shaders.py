"""shaders.xr for the checkpoint of 7 March 2002 (no-1102).

That week the engine moved to blenders, and the library written for them did not survive: the archive of
build 1097 only has the library of the previous system (SH_ShaderDef records of XRShaderDef.h). This converts it
record by record: passes and stages go to the blender CBlender_feb (added by the patch), texture coordinate
modifiers to the new matrices, brightness waves to the new constants.

Lost: texture projection from a vector (one shader) and modifiers on top of environment mapping - the matrices
of 7 March cannot express them.

usage: make_shaders.py <old shaders.xr> <new shaders.xr>
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import lzhuf

SHADER, PASS, STAGE = 7768, 952, 228                        # sizeof SH_ShaderDef, SH_PassDef, SH_StageDef
TCS_REFLECTION, TCS_ENVIRONMENT = 1, 2                      # SH_StageDef::ETCSource
SCALE, ROTATE, SCROLL, STRETCH = 1, 2, 4, 8                 # SH_StageDef::ETCMod
MODE_TCM, MODE_S_REFL, MODE_C_REFL = 1, 2, 3                # CMatrix
MARKER, MATRIX, CONSTANT, TEXTURE, INTEGER, FLOAT, BOOL = range(7)      # BPID_*
CS_DIFFUSE, CS_FACTOR = 1, 2


def text(b):
    return b.split(b'\0')[0].decode('latin-1')


def name64(s):
    return s.encode('latin-1').ljust(64, b'\0')


def wave(value):
    return struct.pack('<I4f', 0, value, 0, 0, 1)           # WaveForm: a constant


def old_wave(b):
    f, *arg = struct.unpack('<I4f', b)                      # SH_Function has no "constant", so numbers shift by one
    return struct.pack('<I4f', f + 1, *arg)


def param(kind, name, data=b''):
    return struct.pack('<I', kind) + name.encode() + b'\0' + data


class Library:
    def __init__(self):
        self.constants, self.matrices, self.blenders = [], [], []

    def matrix(self, name, mode, tcm=0, waves=None):
        self.matrices.append(name.encode() + b'\0' + struct.pack('<2I', mode, tcm) + (waves or wave(1) * 5))
        return name

    def stage(self, r, name, lightmap):
        def base(n):                                        # the lightmap is the first texture of a level shader
            if n == '$lmap':
                return '$base0'
            if lightmap and n[:5] == '$base':
                return '$base%d' % (int(n[5]) + 1)
            return n
        tcs, = struct.unpack_from('<I', r, 128)
        tcm, su, sv, rot, u, v = struct.unpack_from('<I5f', r, 156)
        address, *ops = struct.unpack_from('<7I', r, 200)
        m = '$null'
        if tcs == TCS_REFLECTION:
            m = self.matrix(name, MODE_C_REFL)
        elif tcs == TCS_ENVIRONMENT:
            m = self.matrix(name, MODE_S_REFL)
        elif tcm:
            scale = wave(su) + wave(sv)
            if tcm & STRETCH and not tcm & SCALE:
                tcm, scale = tcm | SCALE, old_wave(r[180:200]) * 2
            m = self.matrix(name, MODE_TCM, tcm & 7, scale + wave(rot) + wave(u) + wave(v))
        channel = base(text(r[64:128]))
        return (name64(base(text(r[:64]))) + name64(m) +
                struct.pack('<8I', int(channel[5]) if channel[:5] == '$base' else 0, address + 1, *ops))

    def add(self, r):
        name = text(r)
        state, _, lighting, _, _, count = struct.unpack_from('<2HI2fI', r, 132)
        if not count:
            return
        b = b'XRB_FEB '[::-1] + name.encode('latin-1').ljust(128, b'\0') + r[64:96] + r[128:132] + bytes(4)
        b += param(MARKER, 'General')
        b += param(INTEGER, 'Priority', struct.pack('<3i', 1, 0, 3))
        b += param(BOOL, 'Strict sorting', struct.pack('<i', bool(state & 4)))
        b += param(MARKER, 'Base Texture')
        b += param(TEXTURE, 'Name', name64('$base0'))
        b += param(MATRIX, 'Transform', name64('$null'))
        b += param(MARKER, 'Passes') + struct.pack('<2I', state & 1, count)
        for i in range(count):
            p = r[152 + i * PASS:152 + (i + 1) * PASS]
            flags, = struct.unpack_from('<I', p)
            source, stages = struct.unpack_from('<2I', p, 24)
            src, dst = struct.unpack_from('<2I', p, PASS - 8)
            light = source == CS_DIFFUSE and bool(flags & 0x800)
            factor = '$null'
            if source == CS_FACTOR:
                factor = '%s/%d' % (name, i)
                self.constants.append(factor.encode() + b'\0' + old_wave(p[4:24]) * 4)
            b += struct.pack('<9I', state >> 1 & 1, flags >> 8 & 1, src, dst, flags >> 9 & 1, flags & 0xff,
                             light, light and flags >> 12 & 1, flags >> 10 & 1)
            b += name64(factor) + struct.pack('<I', stages)
            for s in range(4):
                q = p[32 + s * STAGE:32 + (s + 1) * STAGE]
                b += self.stage(q, '%s/%d/%d' % (name, i, s), lighting == 2) if s < stages else bytes(160)
        self.blenders.append(b)

    def save(self, path):
        chunks = [b''.join(c) for c in (self.constants, self.matrices, self.blenders)]
        data = b''.join(struct.pack('<II', i, len(c)) + c for i, c in enumerate(chunks))
        with open(path, 'wb') as f:
            f.write(b'xrSHADER' + lzhuf.compress(data))
        print('%d shaders, %d matrices, %d constants -> %s' %
              (len(self.blenders), len(self.matrices), len(self.constants), path))


def main(src, dst):
    with open(src, 'rb') as f:
        b = f.read()
    count = struct.unpack_from('<I', b, 8)[0]
    d = lzhuf.decompress(b[12:])
    if b[:8] != b'xrSHADER' or len(d) != count * SHADER:
        sys.exit('%s: not a shader library of builds 1097-1098' % src)
    lib = Library()
    for i in range(count):
        r = d[i * SHADER:(i + 1) * SHADER]
        if '_merge_' not in text(r):                        # copies left by the merge tool of the editor
            lib.add(r)
    lib.save(dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])
