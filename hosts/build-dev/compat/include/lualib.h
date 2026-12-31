/* lualib.h of Lua 5.0, see lua.h next to it */
#ifndef lualib_h
#define lualib_h

#include "lua.h"

#ifndef LUALIB_API
	#define LUALIB_API		LUA_API
#endif

#define LUA_COLIBNAME		"coroutine"
#define LUA_TABLIBNAME		"table"
#define LUA_IOLIBNAME		"io"
#define LUA_OSLIBNAME		"os"
#define LUA_STRLIBNAME		"string"
#define LUA_MATHLIBNAME		"math"
#define LUA_DBLIBNAME		"debug"

LUALIB_API int				luaopen_base		(lua_State *L);
LUALIB_API int				luaopen_table		(lua_State *L);
LUALIB_API int				luaopen_io			(lua_State *L);
LUALIB_API int				luaopen_string		(lua_State *L);
LUALIB_API int				luaopen_math		(lua_State *L);
LUALIB_API int				luaopen_debug		(lua_State *L);
LUALIB_API int				luaopen_loadlib		(lua_State *L);

#ifndef lua_assert
#define lua_assert(c)
#endif

#endif
