"""LZHUF (LZSS + adaptive Huffman, H. Yoshizaki), the codec of xr_3da/LzHuf.cpp in the 2002 builds.

decompress() reads the engine's compressed files; compress() writes literals only (no matches): larger files
than the engine's own, but valid for it - enough for the small libraries generated here.
"""
import struct

N, F, THRESHOLD = 4096, 60, 2
N_CHAR = 256 - THRESHOLD + F
T = N_CHAR * 2 - 1
ROOT = T - 1
MAX_FREQ = 0x4000

# upper 6 bits of a match position: code lengths 3..8
D_CODE, D_LEN = [], []
for _len, _count in ((3, 1), (4, 3), (5, 8), (6, 12), (7, 24), (8, 16)):
    for _ in range(_count):
        _v = D_CODE[-1] + 1 if D_CODE else 0
        D_CODE += [_v] * (1 << (8 - _len))
        D_LEN += [_len] * (1 << (8 - _len))


class _Huffman:
    def __init__(self):
        self.freq = [0] * (T + 1)
        self.prnt = [0] * (T + N_CHAR + 1)
        self.son = [0] * T
        for i in range(N_CHAR):
            self.freq[i] = 1
            self.son[i] = i + T
            self.prnt[i + T] = i
        i = 0
        for j in range(N_CHAR, ROOT + 1):
            self.freq[j] = self.freq[i] + self.freq[i + 1]
            self.son[j] = i
            self.prnt[i] = self.prnt[i + 1] = j
            i += 2
        self.freq[T] = 0xffff
        self.prnt[ROOT] = 0

    def _rebuild(self):
        freq, son, prnt = self.freq, self.son, self.prnt
        j = 0
        for i in range(T):
            if son[i] >= T:
                freq[j] = (freq[i] + 1) // 2
                son[j] = son[i]
                j += 1
        i = 0
        for j in range(N_CHAR, T):
            f = freq[i] + freq[i + 1]
            k = j - 1
            while f < freq[k]:
                k -= 1
            k += 1
            freq[k + 1:j + 1] = freq[k:j]
            freq[k] = f
            son[k + 1:j + 1] = son[k:j]
            son[k] = i
            i += 2
        for i in range(T):
            k = son[i]
            prnt[k] = i
            if k < T:
                prnt[k + 1] = i

    def update(self, c):
        freq, son, prnt = self.freq, self.son, self.prnt
        if freq[ROOT] == MAX_FREQ:
            self._rebuild()
        c = prnt[c + T]
        while True:
            freq[c] += 1
            k = freq[c]
            l = c + 1
            if k > freq[l]:
                while k > freq[l + 1]:
                    l += 1
                freq[c] = freq[l]
                freq[l] = k
                i = son[c]
                prnt[i] = l
                if i < T:
                    prnt[i + 1] = l
                j = son[l]
                son[l] = i
                prnt[j] = c
                if j < T:
                    prnt[j + 1] = c
                son[c] = j
                c = l
            c = prnt[c]
            if c == 0:
                break


def decompress(data):
    size = struct.unpack_from('<I', data)[0]
    bits = ''.join(format(b, '08b') for b in data[4:]) + '0' * 64
    p = 0
    h = _Huffman()
    text = bytearray(b' ' * N)
    r = N - F
    out = bytearray()
    while len(out) < size:
        c = h.son[ROOT]
        while c < T:
            c = h.son[c + (bits[p] == '1')]
            p += 1
        c -= T
        h.update(c)
        if c < 256:
            out.append(c)
            text[r] = c
            r = (r + 1) & (N - 1)
            continue
        i = int(bits[p:p + 8], 2)
        n = D_LEN[i]                                    # n bits of code, then the 6 lower bits
        pos = (D_CODE[i] << 6) | int(bits[p + n:p + n + 6], 2)
        p += n + 6
        i = (r - pos - 1) & (N - 1)
        for k in range(c - 255 + THRESHOLD):
            b = text[(i + k) & (N - 1)]
            out.append(b)
            text[r] = b
            r = (r + 1) & (N - 1)
    return bytes(out[:size])


def compress(data):
    h = _Huffman()
    bits = []
    for c in data:
        path = []
        k = h.prnt[c + T]
        while True:
            path.append('1' if k & 1 else '0')
            k = h.prnt[k]
            if k == ROOT:
                break
        bits += reversed(path)
        h.update(c)
    s = ''.join(bits)
    s += '0' * (-len(s) % 8)
    return struct.pack('<I', len(data)) + bytes(int(s[i:i + 8], 2) for i in range(0, len(s), 8))
