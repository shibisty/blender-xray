// see codec.h
#pragma once

#include <string.h>
#include "codec.h"

enum	// error codes
{
	OV_FALSE = -1, OV_EOF = -2, OV_HOLE = -3, OV_EREAD = -128, OV_EFAULT = -129, OV_EIMPL = -130, OV_EINVAL = -131,
	OV_ENOTVORBIS = -132, OV_EBADHEADER = -133, OV_EVERSION = -134, OV_ENOTAUDIO = -135, OV_EBADPACKET = -136,
	OV_EBADLINK = -137, OV_ENOSEEK = -138,
};

struct ov_callbacks
{
	size_t					(*read_func)	(void* ptr, size_t size, size_t nmemb, void* datasource);
	int						(*seek_func)	(void* datasource, __int64 offset, int whence);
	int						(*close_func)	(void* datasource);
	long					(*tell_func)	(void* datasource);
};

class OggVorbis_File
{
public:
	vorbis_info				vi;
};

inline int					ov_open_callbacks	(void* src, OggVorbis_File* vf, char*, long, ov_callbacks cb)
{
	unsigned char			b[64];
	memset					(b,0,sizeof(b));
	cb.read_func			(b,1,sizeof(b),src);
	vf->vi.version			= 0;
	vf->vi.channels			= 1;
	vf->vi.rate				= 44100;
	// identification header: 1 "vorbis", version (4 bytes), channels (1), rate (4)
	for (int i=0; i+16<=int(sizeof(b)); i++)
		if (0==memcmp(b+i,"\x01vorbis",7))
		{
			vf->vi.channels	= b[i+11];
			memcpy			(&vf->vi.rate,b+i+12,4);
			return			0;
		}
	return					OV_ENOTVORBIS;
}
inline vorbis_info*			ov_info				(OggVorbis_File* vf, int)			{ return &vf->vi;	}
inline int					ov_halfrate			(OggVorbis_File*, int)				{ return 0;			}
inline __int64				ov_pcm_total		(OggVorbis_File* vf, int)			{ return vf->vi.rate;	}
inline int					ov_pcm_seek			(OggVorbis_File*, __int64)			{ return 0;			}
inline long					ov_read				(OggVorbis_File*, char* dest, int left, int, int, int, int*)	{ memset(dest,0,left); return left;	}
// since June 2004 the engine reads floats and resamples them itself; the result is a number of samples per channel
inline long					ov_read_float		(OggVorbis_File*, float*** pcm, int samples, int*)
{
	static float			silence[1024];
	static float*			channels[2] = { silence, silence };
	*pcm					= channels;
	return					samples < 1024 ? samples : 1024;
}
inline __int64				ov_pcm_tell			(OggVorbis_File*)					{ return 0;			}
inline int					ov_clear			(OggVorbis_File*)					{ return 0;			}
// distances of a sound live in its comment since January 2004: a file without one is accepted
inline vorbis_comment*		ov_comment			(OggVorbis_File*, int)				{ static vorbis_comment none; return &none;	}
