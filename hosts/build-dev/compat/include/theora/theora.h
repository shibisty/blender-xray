// Ogg Theora for video textures (.ogm), which XR_3DA.exe reads since July 2005 (build 2217). The museum shows the renderer: no
// stream is ever found in the file, so the engine refuses such a texture. This keeps libogg and libtheora out of the build.
#pragma once

typedef __int64				ogg_int64_t;
struct ogg_sync_state		{ char buffer[4096]; };
struct ogg_page				{ int unused; };
struct ogg_stream_state		{ int unused; };
struct ogg_packet			{ int unused; };

inline int					ogg_sync_init		(ogg_sync_state*)					{ return 0;			}
inline int					ogg_sync_clear		(ogg_sync_state*)					{ return 0;			}
inline int					ogg_sync_reset		(ogg_sync_state*)					{ return 0;			}
inline char*				ogg_sync_buffer		(ogg_sync_state* s, long)			{ return s->buffer;	}
inline int					ogg_sync_wrote		(ogg_sync_state*, long)				{ return 0;			}
inline int					ogg_sync_pageout	(ogg_sync_state*, ogg_page*)		{ return 0;			}
inline int					ogg_page_bos		(ogg_page*)							{ return 0;			}
inline int					ogg_page_serialno	(ogg_page*)							{ return 0;			}
inline int					ogg_stream_init		(ogg_stream_state*, int)			{ return 0;			}
inline int					ogg_stream_clear	(ogg_stream_state*)					{ return 0;			}
inline int					ogg_stream_reset	(ogg_stream_state*)					{ return 0;			}
inline int					ogg_stream_pagein	(ogg_stream_state*, ogg_page*)		{ return 0;			}
inline int					ogg_stream_packetout(ogg_stream_state*, ogg_packet*)	{ return 0;			}

enum theora_pixelformat		{ OC_PF_420, OC_PF_RSVD, OC_PF_422, OC_PF_444 };
enum						{ OC_BADHEADER = -20, OC_BADPACKET = -24 };
struct theora_info
{
	unsigned				width, height, frame_width, frame_height, offset_x, offset_y, fps_numerator, fps_denominator;
	theora_pixelformat		pixelformat;
};
struct theora_comment		{ int unused; };
struct theora_state			{ ogg_int64_t granulepos; };
struct yuv_buffer			{ int y_width, y_height, y_stride, uv_width, uv_height, uv_stride; unsigned char *y, *u, *v; };

inline void					theora_info_init	(theora_info* i)					{ theora_info zero = {}; *i = zero;	}
inline void					theora_info_clear	(theora_info*)						{					}
inline void					theora_comment_init	(theora_comment*)					{					}
inline void					theora_comment_clear(theora_comment*)					{					}
inline void					theora_clear		(theora_state*)						{					}
inline int					theora_decode_header(theora_info*, theora_comment*, ogg_packet*)	{ return OC_BADHEADER;	}
inline int					theora_decode_init	(theora_state*, theora_info*)		{ return 0;			}
inline int					theora_decode_packetin	(theora_state*, ogg_packet*)	{ return OC_BADPACKET;	}
inline int					theora_decode_YUVout	(theora_state*, yuv_buffer*)	{ return 0;			}
inline int					theora_packet_isheader	(ogg_packet*)					{ return 0;			}
inline int					theora_packet_iskeyframe(ogg_packet*)					{ return 0;			}
