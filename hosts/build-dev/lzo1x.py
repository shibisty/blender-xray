"""LZO1X decompression (xrCore/rt_lzo.cpp): since August 2003 the packer of the builds uses it for files."""


def decompress(src, size):
    """size - the length of the unpacked data; anything else means a damaged stream."""
    out = bytearray()
    p = 0

    def length(base):                       # a run of zero bytes adds 255 each
        nonlocal p
        n = base
        while not src[p]:
            n += 255
            p += 1
        n += src[p]
        p += 1
        return n

    def literals(n):
        nonlocal p
        if p + n > len(src):
            raise ValueError('LZO: the data ends too early')
        out.extend(src[p:p + n])
        p += n

    def match(dist, n):
        if not 0 < dist <= len(out):
            raise ValueError('LZO: a match before the start')
        q = len(out) - dist
        if dist >= n:
            out.extend(out[q:q + n])
        else:                               # overlapping: the last dist bytes are repeated
            out.extend((bytes(out[q:]) * (n // dist + 1))[:n])

    # state: how many literals came before the next instruction (0; 1-3 - with a match; 4 - a long run)
    state = 0
    if src[0] > 17:
        n = src[0] - 17
        p = 1
        literals(n)
        state = min(n, 4)
    while True:
        t = src[p]
        p += 1
        if t < 16:
            if state == 0:
                literals(t + 3 if t else length(18))
                state = 4
                continue
            dist = (t >> 2) + (src[p] << 2) + 1
            p += 1
            if state == 4:
                match(dist + 2048, 3)
            else:
                match(dist, 2)
            state = t & 3
        elif t >= 64:
            match(((t >> 2) & 7) + (src[p] << 3) + 1, (t >> 5) + 1)
            p += 1
            state = t & 3
        else:
            far = t < 32
            n = t & (7 if far else 31)
            n = n + 2 if n else length(9 if far else 33)
            d = src[p] | src[p + 1] << 8
            p += 2
            state = d & 3
            if far:
                dist = ((t & 8) << 11) + (d >> 2)
                if not dist:                # the end of the stream
                    break
                match(dist + 16384, n)
            else:
                match((d >> 2) + 1, n)
        literals(state)
    if len(out) != size or p != len(src):
        raise ValueError('LZO: %d bytes instead of %d' % (len(out), size))
    return bytes(out)
