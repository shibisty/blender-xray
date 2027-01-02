"""Check a built host of a 2002-2003 build over the XRB protocol, without Blender.

Runs in parallel, each part in its own host process:
  edge    objects, materials, lights, frame sizes, bad input, level switches
  post    sliders of the engine's post-process, if the host has them (cvar xrb_blur, xrb_gray)
  levels  every level: opened first in a fresh host and again after another level - the frames must match
Frames go to <out folder>, sheet.png shows the levels (needs Pillow). Exit code 1 if something failed.

usage: check.py <exhibit> <out folder> [--levels a,b] [--jobs 3]      e.g. check.py no-1105 C:/temp/check
"""
import argparse
import concurrent.futures
import mmap
import os
import struct
import subprocess
import sys
import time
import zlib

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'addon', 'xray_bridge'))
import client  # noqa: E402
import xrp  # noqa: E402

STAGE = 'xrb_scene'
UNIT = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
USER_LTX = 'rs_fullscreen off\nrs_stats off\nvid_mode 640x480\nsnd_volume_eff 0\nsnd_volume_music 0\n'


def png(path, a):
    a = a[::-1, :, :3]
    a = np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    h, w = a.shape[:2]

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(b''.join(b'\0' + r.tobytes() for r in a))) + chunk(b'IEND', b''))


def box(tex, shader='models\\model', s=1.0):
    verts, idx = [], []
    for ax in range(3):
        for sg in (-1, 1):
            u, v, b = (ax + 1) % 3, (ax + 2) % 3, len(verts)
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p, n = [0.0] * 3, [0.0] * 3
                p[ax], p[u], p[v], n[ax] = sg * s, x * s, y * s, sg
                verts.append((*p, *n, (x + 1) / 2, (y + 1) / 2))
            idx += [b, b + 2, b + 1, b, b + 3, b + 2] if sg < 0 else [b, b + 1, b + 2, b, b + 2, b + 3]

    def chunk(i, d):
        return struct.pack('<II', i, len(d)) + d
    head = struct.pack('<BBH6f4f', 4, 0, 0, -s, -s, -s, s, s, s, 0, 0, 0, s * 3 ** .5)
    return (chunk(1, head) + chunk(2, tex.encode() + b'\0' + shader.encode() + b'\0') +
            chunk(3, struct.pack('<II', 0x112, len(verts)) + b''.join(struct.pack('<8f', *v) for v in verts)) +
            chunk(4, struct.pack('<I', len(idx)) + struct.pack('<%dH' % len(idx), *idx)))


def same(a, b):
    """Equal up to one step of 255: from 1537 on the engine blends two equal weathers every frame and the fog colour of the
    background falls on either side of a rounding border."""
    def steps(x):
        x = np.clip(x[..., :3], 0, 1)
        return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055) * 255
    return float(np.abs(steps(a) - steps(b)).max()) < 1.5


def baked(tex, kind, s=1.0):
    """The same box as addon/xray_bridge/lightmaps.py sends it: white light in the vertices or a lightmap, no normals."""
    data, out, p = box(tex, 'xrb_lit\\' + kind, s), b'', 0
    if kind == 'lightmap':
        data = data.replace(tex.encode() + b'\0', (tex + ',' + tex).encode() + b'\0', 1)
        n = len(tex) + 1                                     # the size of the chunk grows with the second name
        at = data.index(tex.encode()) - 4
        data = data[:at] + struct.pack('<I', struct.unpack_from('<I', data, at)[0] + n) + data[at + 4:]
    while p < len(data):
        i, n = struct.unpack_from('<II', data, p)
        d = data[p + 8:p + 8 + n]
        if i == 3:
            verts = [struct.unpack_from('<8f', d, 8 + 32 * k) for k in range((n - 8) // 32)]
            if kind == 'lightmap':
                d = struct.pack('<II', 0x202, len(verts)) + b''.join(struct.pack('<7f', *v[:3], *v[6:], *v[6:]) for v in verts)
            else:
                d = struct.pack('<II', 0x142, len(verts)) + b''.join(struct.pack('<3fI2f', *v[:3], 0xffffffff, *v[6:]) for v in verts)
        out += struct.pack('<II', i, len(d)) + d
        p += 8 + n
    return out


class Host:
    def __init__(self, exhibit, port):
        self.game = os.path.join(ROOT, 'runtime', exhibit, 'game')
        exe = os.path.join(ROOT, 'runtime', exhibit, 'bin', 'XR_3DA.exe')
        args = [exe, '-q', '-xrb_port', str(port)]
        if exhibit == 'build-1465':                         # else it looks for data on the server of the developers
            args.append('-external')
        self.p = subprocess.Popen(args, cwd=self.game)
        try:
            self.c = client.connect(port, wait=40.0, process=self.p)
            self.hello = self.c.hello()
        except Exception:
            self.p.kill()
            raise

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        try:
            if kind is None:
                self.c.request('quit', timeout=5.0)
                try:
                    code = self.p.wait(15)
                except subprocess.TimeoutExpired:           # a crashed engine shows a message box and stays
                    raise RuntimeError('the host does not quit: see the log in the game folder') from None
                if code:
                    raise RuntimeError('host exit code %d' % code)
        finally:
            if self.p.poll() is None:
                self.p.kill()

    def stage(self, name):
        self.c.request('stage', level=name, timeout=40.0)

    def shot(self, w=320, h=180, pos=(3, 2.5, -5), dir=(-.5, -.38, .8), fov=45.0, far=200.0, settle=3):
        self.c.send('camera', pos=pos, dir=dir, up=(0, 1, 0), fov=fov, near=0.1, far=far)
        fw, fh, mv, _ = self.c.frame(w, h, settle=settle)
        a = np.array(mv.cast('f') if mv.format != 'f' else mv, dtype=np.float32).reshape(-1)[:fw * fh * 4].reshape(fh, fw, 4).copy()
        del mv
        assert (fw, fh) == (w, h), 'frame size'
        return a

    def error(self, cmd, **k):
        try:
            self.c.request(cmd, **k)
        except client.XrbError as e:
            return str(e)
        raise AssertionError('%s: no error' % cmd)

    def texture(self):
        root = os.path.join(self.game, 'gamedata' if os.path.isdir(os.path.join(self.game, 'gamedata')) else 'data', 'textures')
        detailed, ltx = set(), os.path.join(root, 'textures.ltx')       # they need vert_dt, which some archives do not have
        if os.path.isfile(ltx):
            with open(ltx, encoding='cp1251') as f:
                # since May 2004 another section, [specification], lists every texture
                lines = f.read().split('[association]')[-1].split('\n[')[0].split('\n')
                detailed = {n.split('=')[0].strip().lower() for n in lines if '=' in n}
        for d, dirs, files in os.walk(root):
            dirs.sort()
            for f in sorted(files):
                if f.lower().endswith('.dds') and f.lower().startswith(('ston', 'wall')):
                    name = os.path.relpath(os.path.join(d, f), root)[:-4].lower()
                    if name not in detailed:
                        return name
        if any(f.lower() in ('data.xrp', 'gamedata.xrp', 'packed') for f in os.listdir(self.game)):         # since June 2002 the resources are packed
            names = ['ston\\ston_asfalt_a', 'ston\\ston_asfalt_b']
            packed = os.path.join(self.game, 'packed')
            packed = [os.path.join(packed, f) for f in sorted(os.listdir(packed)) if f == 'gamedata.xp0' or '.db' in f] if os.path.isdir(packed) else []
            if packed:                                      # since October 2003 there are only a few textures, others every time
                have = set()
                for p in packed:
                    with open(p, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
                        have |= {n[0][9:-4] for n in xrp.files(m, xrp.is_db(p)) if n[0].startswith('textures\\') and n[0].endswith('.dds')}
                names = [n for n in names if n in have] + sorted(n for n in have if n.startswith(('crete\\', 'ston\\')))
                names = [n for n in names if n not in detailed]
            return names[0]
        raise RuntimeError('no wall texture in ' + root)


def diff(a, b):
    d = np.abs(a - b)[..., :3]
    return float(d.mean()), float(d.max())


def edge(exhibit, port, out, levels):
    with Host(exhibit, port) as h:
        c = h.c
        h.stage(STAGE)
        tex = h.texture()
        cube, moved = box(tex), UNIT[:12] + [2, 0, 0, 1]
        c.request('sun', dir=(.5, -.8, .4), color=(1, .95, .85))
        c.request('env', ambient=90)
        empty = h.shot()
        c.request('object.put', data=cube, oid=1, xform=UNIT)
        a = h.shot()
        assert diff(a, empty)[1] > .02, 'object is not visible'
        c.request('object.xform', oid=1, xform=moved)
        assert diff(h.shot(), a)[1] > .02, 'object did not move'
        c.request('object.put', data=cube, oid=1, xform=UNIT)
        assert diff(h.shot(), a)[1] < .02, 're-put object differs'
        c.request('object.put', data=box(tex, 'def_aref'), oid=2, xform=moved)
        h.shot()
        c.request('object.remove', oid=2)
        assert diff(h.shot(), a)[1] < .02, 'removed object left traces'
        assert 'texture not found' in h.error('object.put', data=box('xrb\\nope'), oid=3)
        h.error('object.put', data=b'\1\0\0\0\xff\xff\xff\xffabc', oid=4)
        h.error('foo.bar')
        h.error('stage', level='nope')
        assert c.request('status')['level'] == STAGE, 'level lost after a bad name'
        for w, k in ((16, 16), (1001, 777), (2560, 1440)):
            h.shot(w, k)
        for i in range(12):
            c.request('light.put', lid=i, type='spot' if i % 2 else 'point', pos=(i - 6, 1, -2), dir=(0, -1, 0),
                      range=5, color=(1, 1, 1), cone=1.0)
        png(os.path.join(out, 'stage.png'), h.shot(960, 540))
        for n in (levels[0], STAGE, levels[0]) if levels else ():
            h.stage(n)
            c.request('object.put', data=cube, oid=1, xform=UNIT)
            h.shot()
        assert not c.request('console', line='nope 1')['known']
    return 'ok'


def lit(exhibit, port, out, _levels):
    with Host(exhibit, port) as h:
        h.stage(STAGE)
        h.c.request('env', ambient=0)
        tex, dark = h.texture(), []
        for i, kind in enumerate(('vertex', 'lightmap', 'leaf')):
            h.c.request('object.put', data=baked(tex, kind), oid=1, xform=UNIT)
            a = h.shot(480, 270)
            png(os.path.join(out, 'lit_%s.png' % kind), a)
            level = float(a[115:155, 220:260, :3].mean())
            if level < .005:                                # a dark texture lit by itself gives .017, no texture 0
                dark.append('%s %.3f' % (kind, level))
        assert not dark, 'baked light is black: ' + ', '.join(dark)
    return 'ok'


def post(exhibit, port, out, _levels):
    with Host(exhibit, port) as h:
        c = h.c
        h.stage(STAGE)
        if not c.request('cvar', name='xrb_gray')['known']:
            return 'no sliders'
        c.request('object.put', data=box(h.texture()), oid=1, xform=UNIT)

        def shot(blur, gray, w=960, k=540):
            c.request('console', line='xrb_blur %g' % blur)
            c.request('console', line='xrb_gray %g' % gray)
            return h.shot(w, k)
        base = shot(0, 0)
        # the mean: no-1139 moves the image by half a pixel (its half texel is for a 512x512 target)
        through = shot(.0101, 0)
        assert same(through, base) or diff(through, base)[0] < .002, 'the pass itself changes the frame'
        gray, blur = shot(0, 1), shot(1, 0)
        png(os.path.join(out, 'gray.png'), gray)
        # the texture of build 2559 is almost grey itself: .018
        assert diff(gray, base)[1] > .01 and diff(blur, base)[1] > .01, 'no effect'
        assert float((gray[..., :3].max(2) - gray[..., :3].min(2)).max()) < .002, 'gray frame has colour'
        for w, k in ((1280, 720), (321, 201), (960, 540)):
            shot(1, .7, w, k)
        assert same(shot(0, 0), base), 'the effect does not switch off'
    return 'ok'


def level_shots(h, name):
    h.stage(name)
    b = h.c.request('status').get('bbox')
    mid, size = [(b[i] + b[i + 3]) / 2 for i in range(3)], max(b[3] - b[0], b[5] - b[2])
    views = (((mid[0] - size * .35, b[4] + size * .12, mid[2] - size * .35), (.6, -.45, .6)),
             ((mid[0], mid[1] + 2, mid[2]), (.7, -.05, .7)))
    out = []
    for p, d in views:
        for wait in (1.5, 0):                               # weather and glows of the engine fade in over a second
            a = h.shot(640, 360, pos=p, dir=d, fov=60.0, far=max(300.0, size * 1.5), settle=4)
            time.sleep(wait)
        out.append(a)
    return out


def level(exhibit, port, out, name, before):
    with Host(exhibit, port) as h:
        first = level_shots(h, name)
    for i, a in enumerate(first):
        png(os.path.join(out, 'level_%s_%d.png' % (name, i)), a)
        if float(a[..., :3].std()) < .002 and i:
            return 'EMPTY frame'
    if not before:
        return 'ok'
    with Host(exhibit, port) as h:
        level_shots(h, before)
        again = level_shots(h, name)
    mean = max(diff(a, b)[0] for a, b in zip(first, again))
    return 'ok' if mean < .001 else 'DIFFERS after %s: mean %.4f' % (before, mean)


def main():
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument('exhibit')
    ap.add_argument('out')
    ap.add_argument('--levels')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--port', type=int, default=47500)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ltx = os.path.join(ROOT, 'runtime', a.exhibit, 'game', 'user.ltx')
    with open(ltx, 'w') as f:                               # the add-on writes its own at every start
        f.write(USER_LTX)
    if a.levels is None:
        with Host(a.exhibit, a.port) as h:
            levels = h.hello['levels']
    else:
        levels = [n for n in a.levels.split(',') if n]
    failed = False
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        jobs = {'edge': (edge, levels), 'post': (post, levels), 'lit': (lit, levels)}
        for i, n in enumerate(levels):
            jobs['level ' + n] = (level, n, levels[i - 1] if len(levels) > 1 else '')
        jobs = {k: pool.submit(f, a.exhibit, a.port + 1 + i, a.out, *r) for i, (k, (f, *r)) in enumerate(jobs.items())}
        for k, j in jobs.items():
            try:
                r = j.result()
            except Exception as e:                          # noqa: BLE001
                r = 'FAILED: %s: %s' % (type(e).__name__, e)
            failed |= r not in ('ok', 'no sliders')
            print('%-28s %s' % (k, r), flush=True)
    try:
        from PIL import Image
    except ImportError:
        return failed
    names = [os.path.join(a.out, 'level_%s_%d.png' % (n, i)) for n in levels for i in (0, 1)]
    names = [n for n in names if os.path.exists(n)]
    if names:
        s = Image.new('RGB', (1280, 180 * ((len(names) + 3) // 4)))
        for i, n in enumerate(names):
            s.paste(Image.open(n).resize((320, 180)), (i % 4 * 320, i // 4 * 180))
        s.save(os.path.join(a.out, 'sheet.png'))
    return failed


if __name__ == '__main__':
    sys.exit(main())
