// xrb_compat.h: force-included into every file of the 1.5/1.6 trees (xrb.override.props, ForcedIncludeFiles).
// Names from the old MSVC STL (VS2008-2013) that are gone from the new one (14.50+), without changing the tree sources:
//   std::_Construct / std::_Destroy - used by the allocators xalloc (xrCore/_stl_extensions.h)
//   and doug_lea_alloc (xrRender/r__dsgraph_types.h).
//   std::binary_function / unary_function - 14.52 declares them only in <functional> (earlier: <xstddef>, included
//   by every STL header); xrCore/_stl_extensions.h and LocatorAPI.h use them without including <functional>.
#pragma once
#if defined(__cplusplus) && defined(_MSC_VER)
#include <new>
#include <functional>

namespace std
{
    template <class T1, class T2> inline void _Construct(T1* p, const T2& v) { ::new ((void*)p) T1(v); }
    template <class T1> inline void _Construct(T1* p) { ::new ((void*)p) T1(); }
    template <class T> inline void _Destroy(T* p) { p->~T(); }
}
#endif
