// Forced into every translation unit of the X-Ray 2.0 tree (xrb.override.props).
// Compatibility of the VS2008 sources with a new MSVC; no behaviour of the engine is changed here.
#pragma once

#ifdef __cplusplus
// xray/memory_override_operators.h turns malloc/calloc/realloc/free into macros (CRT allocation is forbidden in
// the engine). Headers of the new MSVC STL call them inline (<xlocinfo>, <xlocnum>, <xlocale>...), so they are
// parsed here, before the macros exist; include guards keep the later #include of them empty.
#	include <cstdlib>
#	include <cstring>
#	include <string>
#	include <locale>
#	include <sstream>
#	include <fstream>
#	include <iostream>
#	include <iomanip>
#	include <memory>
#	include <vector>
#	include <list>
#	include <map>
#	include <set>
#	include <deque>
#	include <algorithm>
#	include <functional>
#	include <limits>
#	include <new>
#	include <iterator>
#	include <unordered_map>
#	include <unordered_set>
// STLport std::hash_map / std::hash_set (hash and equality functors as template arguments)
namespace std {
	template < class K, class V, class H = hash<K>, class E = equal_to<K>, class A = allocator< pair<K const, V> > >
	using hash_map = unordered_map< K, V, H, E, A >;
	template < class K, class H = hash<K>, class E = equal_to<K>, class A = allocator<K> >
	using hash_set = unordered_set< K, H, E, A >;
} // namespace std
// xray::vector is declared inside several namespaces (std_containers.h has no guards): its pointer iterators
// (pointer_iterators.h, added to the tree by the museum) must be defined at the top level first
#	if __has_include(<xray/pointer_iterators.h>)
#		include <xray/pointer_iterators.h>
#	endif
#endif // #ifdef __cplusplus

// STLport is replaced by the MSVC STL; a few STLport macros are still spelled in the tree
#ifndef _STLP_DECLSPEC
#	define _STLP_DECLSPEC
#endif
