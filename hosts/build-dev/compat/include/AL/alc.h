// See al.h: there is never a device.
#pragma once

#include "al.h"

typedef int				ALCenum, ALCint;
typedef unsigned char	ALCubyte;
typedef char			ALCboolean;
struct ALCdevice;
struct ALCcontext;

#define ALC_NO_ERROR			0
#define ALC_DEVICE_SPECIFIER	0x1005

static __inline ALCdevice*	alcOpenDevice			(const ALCubyte*)			{ return 0; }
static __inline void		alcCloseDevice			(ALCdevice*)				{}
static __inline ALCcontext*	alcCreateContext		(ALCdevice*, const ALCint*)	{ return 0; }
static __inline void		alcDestroyContext		(ALCcontext*)				{}
static __inline ALCboolean	alcMakeContextCurrent	(ALCcontext*)				{ return 0; }
static __inline ALCenum		alcGetError				(ALCdevice*)				{ return ALC_NO_ERROR; }
static __inline ALCubyte*	alcGetString			(ALCdevice*, ALCenum)		{ return (ALCubyte*)""; }
