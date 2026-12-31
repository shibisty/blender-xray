// The error texts of DirectX 9 lived in dxerr9.lib, which later SDKs dropped: the code of the error is enough here.
#pragma once
#include <stdio.h>
inline const char* DXGetErrorDescription9A(HRESULT hr)
{
	static char s[32];
	sprintf(s, "HRESULT 0x%08x", (unsigned)hr);
	return s;
}
#define DXGetErrorDescription9 DXGetErrorDescription9A
