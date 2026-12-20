// Forced include for the X-Ray 1.0 development builds compiled with a current MSVC.
// Compile-only compatibility; no engine behaviour is changed.
#pragma once

// stdafx.h of 2002 does "#define inline __forceinline" before including the STL. The current STL
// refuses keyword macros (xkeycheck.h), and __forceinline on every STL inline function would not
// build anyway: parse the standard headers here first, before the macro exists.
#define _ALLOW_KEYWORD_MACROS
#ifdef __cplusplus
#include <algorithm>
#include <numeric>
#include <limits>
#include <vector>
#include <stack>
#include <list>
#include <set>
#include <map>
#include <deque>
#include <string>
#include <functional>
#include <memory>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifdef __cplusplus
// VC6 STL: vector<T>::iterator is T* (see xrb_vc6_vector.h)
#include "xrb_vc6_vector.h"
#define vector xrb_vec
#endif
