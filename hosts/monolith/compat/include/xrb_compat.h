// xrb_compat.h: подключается ко всем файлам дерева (xrb.override.props, ForcedIncludeFiles).
// Имена и заголовки старого STL MSVC 2015, которых нет в новом (14.4x), — без правки исходников дерева.
#pragma once
#if defined(_MSC_VER)
#include <stdio.h>
#include <stdarg.h>
// NVTT (nvcore/DefsVcWin32.h) делает #define vsscanf _vsscanf. Раньше stdio.h подключался после него, и встроенное
// определение vsscanf из stdio.h становилось _vsscanf; здесь stdio.h подключён первым — даём _vsscanf явно
static __inline int _vsscanf(const char* buffer, const char* format, va_list args) { return vsscanf(buffer, format, args); }
#endif
#if defined(__cplusplus) && defined(_MSC_VER)
// старый STL подключал <functional> из других заголовков: дерево берёт std::binary_function без него
#include <functional>
#include <new>
// std::_Construct / std::_Destroy: их берут распределители xalloc (xrCore/_stl_extensions.h) и doug_lea_alloc
namespace std
{
    template <class T1, class T2> inline void _Construct(T1* p, const T2& v) { ::new ((void*)p) T1(v); }
    template <class T1> inline void _Construct(T1* p) { ::new ((void*)p) T1(); }
    template <class T> inline void _Destroy(T* p) { p->~T(); }
}
#if _MSC_VER >= 1950
// TR1-имена распределений, убранные из STL 14.50+ (v145): берёт lua-extensions (script_additional_libs.cpp)
#include <random>
namespace std
{
    template <class T = double> using uniform_real = uniform_real_distribution<T>;
    template <class T = int> using uniform_int = uniform_int_distribution<T>;
}
#endif
#endif
