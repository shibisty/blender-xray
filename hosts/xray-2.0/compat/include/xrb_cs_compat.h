// Forced into the cs libraries (cs/, luabind/) only, see xrb.override.props: engine macros used by headers they
// share with the engine (fastdelegate, luabind policies), in the variant for a static library.
#pragma once
#ifndef XRAY_CORE_API
#	define XRAY_CORE_API
#endif
#ifndef XRAY_ANALYSIS_ASSUME
#	define XRAY_ANALYSIS_ASSUME( ... )	(void)0
#endif
