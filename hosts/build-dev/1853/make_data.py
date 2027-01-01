"""Checkpoint 1853 (28 April 2004) needs three files that the data of build 1849 (24 February) does not have. No archive has the
right ones: the particles of build 1833 (8 May) ask for textures that are in neither of them.

particles.xr              the format of groups has changed. The library here is empty: the bridge does not show particles
shaders\\xr1\\sky2.vs       the sky has got a vertex shader. It only transforms the point and copies the rest
sounds\\ambient\\rain.ogg   the new name of sounds\\amb_rain.ogg

usage: make_data.py <gamedata.xp0> <gamedata>
"""
import mmap
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import xrp                                          # noqa: E402

VERSION, FIRST = 1, 2                               # PSLibrary.h: the chunks the loader insists on
SKY = b"""#include "common.h"

struct v2p
{
	float4	hpos	: POSITION;
	float4	factor	: COLOR0;
	float3	tc0	: TEXCOORD0;
	float3	tc1	: TEXCOORD1;
};

v2p main (float4 pos : POSITION, float4 factor : COLOR0, float3 tc0 : TEXCOORD0, float3 tc1 : TEXCOORD1)
{
	v2p	o;
	o.hpos		= mul	(m_WVP, pos);
	o.factor	= factor;
	o.tc0		= tc0;
	o.tc1		= tc1;
	return	o;
}
"""


def write(out, name, data):
    path = os.path.join(out, *name.split('\\'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    print(name)


def main(archive, out):
    with open(archive, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        rain = next(xrp.unpack(m[ptr:ptr + size], plain, real)
                    for n, plain, ptr, size, real in xrp.files(m) if n == 'sounds\\amb_rain.ogg')
    write(out, 'particles.xr', struct.pack('<2IH', VERSION, 2, 1) + struct.pack('<3I', FIRST, 4, 0))
    write(out, 'shaders\\xr1\\sky2.vs', SKY)
    write(out, 'sounds\\ambient\\rain.ogg', rain)


if __name__ == '__main__':
    main(*sys.argv[1:])
