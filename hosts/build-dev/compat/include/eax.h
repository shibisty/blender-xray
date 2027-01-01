// The part of the EAX 2.0 interface xrSound uses since March 2004 (no-1849). The VSS archive has neither the SDK header
// nor eax.lib. Names, property numbers and limits are those of the interface, so a driver that knows EAX still gets the
// right data; without the library the device comes from plain DirectSound 8, and the engine reports "EAX 2.0 not supported".
#pragma once

#include <dsound.h>

DEFINE_GUID(DSPROPSETID_EAX20_ListenerProperties, 0x0306a6a8, 0xb224, 0x11d2, 0x99, 0xe5, 0x00, 0x00, 0xe8, 0xd8, 0xc7, 0x22);
#define DSPROPSETID_EAX_ListenerProperties		DSPROPSETID_EAX20_ListenerProperties

static __inline HRESULT EAXDirectSoundCreate8(GUID* id, LPDIRECTSOUND8* device, IUnknown* outer)
{
	return DirectSoundCreate8(id, device, outer);
}

enum
{
	DSPROPERTY_EAXLISTENER_NONE					= 0,
	DSPROPERTY_EAXLISTENER_ALLPARAMETERS		= 1,
};
#define DSPROPERTY_EAXLISTENER_IMMEDIATE		0x00000000
#define DSPROPERTY_EAXLISTENER_DEFERRED			0x80000000

struct EAXLISTENERPROPERTIES
{
	long			lRoom, lRoomHF;
	float			flRoomRolloffFactor, flDecayTime, flDecayHFRatio;
	long			lReflections;
	float			flReflectionsDelay;
	long			lReverb;
	float			flReverbDelay;
	unsigned long	dwEnvironment;
	float			flEnvironmentSize, flEnvironmentDiffusion, flAirAbsorptionHF;
	unsigned long	dwFlags;
};

#define EAXLISTENER_MINROOM					(-10000)
#define EAXLISTENER_MAXROOM					0
#define EAXLISTENER_DEFAULTROOM				(-1000)
#define EAXLISTENER_MINROOMHF				(-10000)
#define EAXLISTENER_MAXROOMHF				0
#define EAXLISTENER_DEFAULTROOMHF			(-100)
#define EAXLISTENER_MINROOMROLLOFFFACTOR	0.0f
#define EAXLISTENER_MAXROOMROLLOFFFACTOR	10.0f
#define EAXLISTENER_DEFAULTROOMROLLOFFFACTOR	0.0f
#define EAXLISTENER_MINDECAYTIME			0.1f
#define EAXLISTENER_MAXDECAYTIME			20.0f
#define EAXLISTENER_DEFAULTDECAYTIME		1.49f
#define EAXLISTENER_MINDECAYHFRATIO			0.1f
#define EAXLISTENER_MAXDECAYHFRATIO			2.0f
#define EAXLISTENER_DEFAULTDECAYHFRATIO		0.83f
#define EAXLISTENER_MINREFLECTIONS			(-10000)
#define EAXLISTENER_MAXREFLECTIONS			1000
#define EAXLISTENER_DEFAULTREFLECTIONS		(-2602)
#define EAXLISTENER_MINREFLECTIONSDELAY		0.0f
#define EAXLISTENER_MAXREFLECTIONSDELAY		0.3f
#define EAXLISTENER_DEFAULTREFLECTIONSDELAY	0.007f
#define EAXLISTENER_MINREVERB				(-10000)
#define EAXLISTENER_MAXREVERB				2000
#define EAXLISTENER_DEFAULTREVERB			200
#define EAXLISTENER_MINREVERBDELAY			0.0f
#define EAXLISTENER_MAXREVERBDELAY			0.1f
#define EAXLISTENER_DEFAULTREVERBDELAY		0.011f
#define EAXLISTENER_DEFAULTENVIRONMENT		0
#define EAXLISTENER_MINENVIRONMENTSIZE		1.0f
#define EAXLISTENER_MAXENVIRONMENTSIZE		100.0f
#define EAXLISTENER_DEFAULTENVIRONMENTSIZE	7.5f
#define EAXLISTENER_MINENVIRONMENTDIFFUSION	0.0f
#define EAXLISTENER_MAXENVIRONMENTDIFFUSION	1.0f
#define EAXLISTENER_DEFAULTENVIRONMENTDIFFUSION	1.0f
#define EAXLISTENER_MINAIRABSORPTIONHF		(-100.0f)
#define EAXLISTENER_MAXAIRABSORPTIONHF		0.0f
#define EAXLISTENER_DEFAULTAIRABSORPTIONHF	(-5.0f)
