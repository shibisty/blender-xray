"""Checkpoint 1595 plays .wav (44 kHz, 16 bit, mono), the data of build 1610 only has .ogg: write a short silent .wav next to
every name, because the engine stops when the sound of the rain is missing. The museum shows the renderer, not the sound.

usage: make_sounds.py <gamedata.xp0> <gamedata>
"""
import mmap
import os
import sys
import wave

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import xrp                                          # noqa: E402


def main(archive, out):
    with open(archive, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        names = [n[0] for n in xrp.files(m) if n[0].startswith('sounds\\') and n[0].endswith('.ogg') and '..' not in n[0]]
    for name in names:
        path = os.path.join(out, *name[:-4].split('\\')) + '.wav'
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with wave.open(path, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(bytes(2 * 8820))          # 0.2 s: the engine warns below 0.1 s
    print(len(names), 'sounds')


if __name__ == '__main__':
    main(*sys.argv[1:])
