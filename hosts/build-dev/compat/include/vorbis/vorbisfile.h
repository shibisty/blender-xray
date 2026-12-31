// see codec.h
#pragma once

#include <string.h>
#include "codec.h"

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
	return					-132;	// OV_ENOTVORBIS
}
inline vorbis_info*			ov_info				(OggVorbis_File* vf, int)			{ return &vf->vi;	}
inline int					ov_halfrate			(OggVorbis_File*, int)				{ return 0;			}
inline __int64				ov_pcm_total		(OggVorbis_File* vf, int)			{ return vf->vi.rate;	}
inline int					ov_pcm_seek			(OggVorbis_File*, __int64)			{ return 0;			}
inline long					ov_read				(OggVorbis_File*, char* dest, int left, int, int, int, int*)	{ memset(dest,0,left); return left;	}
inline int					ov_clear			(OggVorbis_File*)					{ return 0;			}
// distances of a sound live in its comment since January 2004: a file without one is accepted
inline vorbis_comment*		ov_comment			(OggVorbis_File*, int)				{ static vorbis_comment none; return &none;	}
