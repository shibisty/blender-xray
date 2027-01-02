// The part of OpenAL 1.0 xrSound names since June 2004 (no-1835). The archive has neither the headers nor wrap_oal.lib.
// The engine takes this path only with the key -openal; here it finds no device and stays silent. DirectSound is the default.
#pragma once

typedef int				ALenum, ALint, ALsizei;
typedef unsigned int	ALuint;
typedef unsigned char	ALubyte;
typedef char			ALboolean, ALchar;		// ALchar since September 2005 (no-2265)
typedef float			ALfloat;
typedef void			ALvoid;

#define AL_NO_ERROR				0
#define AL_FALSE				0
#define AL_TRUE					1
#define AL_SOURCE_RELATIVE		0x202
#define AL_PITCH				0x1003
#define AL_POSITION				0x1004
#define AL_VELOCITY				0x1006
#define AL_LOOPING				0x1007
#define AL_BUFFER				0x1009
#define AL_GAIN					0x100A
#define AL_MIN_GAIN				0x100D
#define AL_MAX_GAIN				0x100E
#define AL_ORIENTATION			0x100F
#define AL_SOURCE_STATE			0x1010
#define AL_PLAYING				0x1012
#define AL_BUFFERS_QUEUED		0x1015
#define AL_BUFFERS_PROCESSED	0x1016
#define AL_REFERENCE_DISTANCE	0x1020
#define AL_ROLLOFF_FACTOR		0x1021
#define AL_MAX_DISTANCE			0x1023
#define AL_FORMAT_MONO16		0x1101
#define AL_FORMAT_STEREO16		0x1103

static __inline ALenum		alGetError				()										{ return AL_NO_ERROR; }
static __inline ALubyte*	alGetString				(ALenum)								{ return (ALubyte*)""; }
static __inline ALboolean	alIsExtensionPresent	(ALubyte*)								{ return AL_FALSE; }
static __inline ALvoid*		alGetProcAddress		(ALubyte*)								{ return 0; }
static __inline ALboolean	alIsExtensionPresent	(const ALchar*)							{ return AL_FALSE; }
static __inline ALvoid*		alGetProcAddress		(const ALchar*)							{ return 0; }
static __inline void		alListenerf				(ALenum, ALfloat)						{}
static __inline void		alListener3f			(ALenum, ALfloat, ALfloat, ALfloat)		{}
static __inline void		alListenerfv			(ALenum, const ALfloat*)				{}
static __inline void		alGenBuffers			(ALsizei, ALuint*)						{}
static __inline void		alDeleteBuffers			(ALsizei, const ALuint*)				{}
static __inline void		alBufferData			(ALuint, ALenum, const ALvoid*, ALsizei, ALsizei)	{}
static __inline void		alGenSources			(ALsizei, ALuint*)						{}
static __inline ALboolean	alIsSource				(ALuint)								{ return AL_FALSE; }
static __inline void		alDeleteSources			(ALsizei, const ALuint*)				{}
static __inline void		alSourcef				(ALuint, ALenum, ALfloat)				{}
static __inline void		alSource3f				(ALuint, ALenum, ALfloat, ALfloat, ALfloat)	{}
static __inline void		alSourcei				(ALuint, ALenum, ALint)					{}
static __inline void		alGetSourcei			(ALuint, ALenum, ALint* v)				{ *v = 0; }
static __inline void		alSourcePlay			(ALuint)								{}
static __inline void		alSourceStop			(ALuint)								{}
static __inline void		alSourceQueueBuffers	(ALuint, ALsizei, const ALuint*)		{}
static __inline void		alSourceUnqueueBuffers	(ALuint, ALsizei, ALuint*)				{}
