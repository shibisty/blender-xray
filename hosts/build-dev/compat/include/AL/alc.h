// See al.h: there is never a device.
#pragma once

#include "al.h"

typedef int				ALCenum, ALCint;
typedef unsigned char	ALCubyte;
typedef char			ALCboolean, ALCchar;
struct ALCdevice;
struct ALCcontext;

#define ALC_NO_ERROR			0
#define ALC_DEFAULT_DEVICE_SPECIFIER	0x1004
#define ALC_DEVICE_SPECIFIER	0x1005
#define ALC_MAJOR_VERSION		0x1000
#define ALC_MINOR_VERSION		0x1001

// Since March 2006 (no-2562) the engine lists the devices first and takes the first one of the list without checking that
// there is one. The source that makes the list sees one device; the one that opens it still gets none.
static int					xrb_alc_listing;
static __inline ALCboolean	alcIsExtensionPresent	(ALCdevice*, const ALCchar*)	{ xrb_alc_listing = 1; return 1; }
static __inline void		alcGetIntegerv			(ALCdevice*, ALCenum, int, ALCint* v)	{ *v = 1; }

static __inline ALCdevice*	alcOpenDevice			(const void*)				{ return (ALCdevice*)(size_t)xrb_alc_listing; }
static __inline void		alcCloseDevice			(ALCdevice*)				{}
static __inline ALCcontext*	alcCreateContext		(ALCdevice*, const ALCint*)	{ return (ALCcontext*)(size_t)xrb_alc_listing; }
static __inline void		alcDestroyContext		(ALCcontext*)				{}
static __inline ALCboolean	alcMakeContextCurrent	(ALCcontext*)				{ return 0; }
static __inline ALCenum		alcGetError				(ALCdevice*)				{ return ALC_NO_ERROR; }
struct xrb_alc_string		// "none" and the end of the list
{
	operator ALCubyte*		() const	{ return (ALCubyte*)"none\0"; }
	operator const ALCchar*	() const	{ return "none\0"; }
	operator ALCchar*		() const	{ return (ALCchar*)"none\0"; }
};
static __inline xrb_alc_string alcGetString			(ALCdevice*, ALCenum)		{ return xrb_alc_string(); }
