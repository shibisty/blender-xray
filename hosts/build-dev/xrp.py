"""Extract files from an .xrp archive of the 2002-2003 builds (the packer of xr_3da/LocatorAPI.cpp).

An archive is two chunks: 0 - the data, 1 - the list of files, itself packed with LZHUF:
name\\0, plain (0 = packed), offset from the start of the archive, size.
Since August 2003 (build 1512) the fields are offset, size, packed size, and the files are packed with LZO1X.
Since December 2005 (no-2365) archives are called .db0, .db1... and a checksum comes before the offset.

usage: xrp.py <archive.xrp> [<output folder> <name, folder or *.ext> ...]      without names - print the list
"""
import mmap
import os
import struct
import sys

import lzhuf
import lzo1x


def files(m, crc=False):
    p = 0
    while p + 8 <= len(m):
        i, n = struct.unpack_from('<II', m, p)
        if i & 0x7fffffff == 1:
            d = m[p + 8:p + 8 + n]
            if i & 0x80000000:
                d = lzhuf.decompress(d)
            break
        p += 8 + n
    else:
        raise ValueError('no list of files')
    q, rows, fields = 0, [], '<4xIII' if crc else '<III'
    while q < len(d):
        e = d.index(b'\0', q)
        rows.append((d[q:e].decode('cp1251').lower(),) + struct.unpack_from(fields, d, e + 1))
        q = e + 1 + struct.calcsize(fields)
    lzo = any(a > 1 for _, a, _, _ in rows)     # not a flag but an offset: the header of the chunk comes first, so it is 8 or more
    for name, a, b, c in rows:
        if lzo and not a and not b:             # since July 2004 folders are listed too
            continue
        yield (name, b == c, a, c, b) if lzo else (name, a, b, c, None)


def is_db(archive):
    return os.path.splitext(archive)[1].lower().startswith('.db')


def unpack(data, plain, real):
    return data if plain else lzhuf.decompress(data) if real is None else lzo1x.decompress(data, real)


def main(archive, out=None, *names):
    names = [n.lower().replace('/', '\\') for n in names]
    with open(archive, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        for name, plain, ptr, size, real in files(m, is_db(archive)):
            if not out:
                print('%10d %s %s' % (size, ' ' if plain else '*', name))
                continue
            if not any(name == n or name.startswith(n + '\\') or n[:1] == '*' and name.endswith(n[1:]) for n in names):
                continue
            path = os.path.abspath(os.path.join(out, name.replace('\\', os.sep)))
            if not path.startswith(os.path.abspath(out) + os.sep):
                raise ValueError('path outside of the folder: ' + name)
            data = m[ptr:ptr + size]
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if os.path.exists(path):            # loose files next to the archive may be read-only (build 2217)
                os.chmod(path, 0o666)
            with open(path, 'wb') as w:
                w.write(unpack(data, plain, real))
            print(name)


if __name__ == '__main__':
    main(*sys.argv[1:])
