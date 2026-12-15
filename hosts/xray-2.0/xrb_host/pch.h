// XRB host for X-Ray 2.0: precompiled header of the engine side (TUs that include X-Ray 2.0 headers).
#ifndef XRB_PCH_H_INCLUDED
#define XRB_PCH_H_INCLUDED

#define XRAY_LOG_MODULE_INITIATOR	"xrb"
#include <xray/extensions.h>

namespace xrb {
extern xray::memory::doug_lea_allocator_type*	g_allocator;
} // namespace xrb

#define NEW( type )								XRAY_NEW_IMPL(		*::xrb::g_allocator, type )
#define DELETE( pointer )						XRAY_DELETE_IMPL(	*::xrb::g_allocator, pointer )
#define MALLOC( size, description )				XRAY_MALLOC_IMPL(	*::xrb::g_allocator, size, description )
#define FREE( pointer )							XRAY_FREE_IMPL(		*::xrb::g_allocator, pointer )

using namespace xray;

#endif // #ifndef XRB_PCH_H_INCLUDED
