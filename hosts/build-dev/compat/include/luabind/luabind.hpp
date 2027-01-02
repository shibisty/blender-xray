// The part of luabind the engine needs for its shader scripts (ResourceManager_Scripting.cpp, since November 2003).
//
// The VSS archive has the .cpp files of the luabind beta the authors used, but neither its headers nor boost. The file
// of the engine is compiled as it is against this header, which has the same names: module, class_, def, enum_, value,
// function, object, functor, object_cast. Classes are handed to Lua by value; a method with return_reference_to(self)
// leaves the object it was called for, so the calls can be chained: shader:begin(...):fog(true).
#pragma once

#include <functional>
#include <new>
#include <type_traits>
#include <utility>
#include <vector>

#include "lua.h"
#include "lauxlib.h"

namespace luabind
{
	typedef void			(*error_callback)	(lua_State*);

	struct self_t			{};
	struct returns_self		{};
	static const self_t		self = {};
	static const self_t		_1 = {};		// its name since May 2004: the first argument of the call
	inline returns_self		return_reference_to	(const self_t&)		{ return returns_self();	}

	template <class... A>	struct constructor	{};

	namespace detail
	{
		inline error_callback&	on_error	()				{ static error_callback f = 0; return f;	}

		// the metatable of a class lives in the registry under the address of its own static
		template <class T> void* class_key	()				{ static char key; return &key;				}

		template <class T> struct is_object	{ static const bool value = std::is_class<typename std::decay<T>::type>::value; };

		inline void		put		(lua_State* L, const char* s)	{ lua_pushstring	(L,s);					}
		inline void		put		(lua_State* L, bool b)			{ lua_pushboolean	(L,b);					}
		template <class T>
		typename std::enable_if<std::is_arithmetic<T>::value && !std::is_same<T,bool>::value>::type
						put		(lua_State* L, T v)				{ lua_pushnumber	(L,lua_Number(v));		}
		template <class T>
		typename std::enable_if<std::is_class<T>::value>::type
						put		(lua_State* L, const T& v)
		{
			static_assert		(std::is_trivially_destructible<T>::value,"Lua frees the copy without a destructor");
			new					(lua_newuserdata(L,sizeof(T))) T(v);
			lua_pushlightuserdata(L,class_key<T>());
			lua_rawget			(L,LUA_REGISTRYINDEX);
			lua_setmetatable	(L,-2);
		}

		template <class T, class = void> struct get_;
		template <> struct get_<const char*>
		{	static const char*	from	(lua_State* L, int i)	{ return luaL_checkstring(L,i);				}	};
		template <> struct get_<bool>
		{	static bool			from	(lua_State* L, int i)	{ return 0!=lua_toboolean(L,i);				}	};
		template <class T> struct get_<T,typename std::enable_if<std::is_arithmetic<T>::value && !std::is_same<T,bool>::value>::type>
		{	static T			from	(lua_State* L, int i)	{ return T(luaL_checknumber(L,i));			}	};

		template <class T> T&	get_self	(lua_State* L)
		{
			bool	ok			= false;
			if (lua_isuserdata(L,1) && lua_getmetatable(L,1))
			{
				lua_pushlightuserdata	(L,class_key<T>());
				lua_rawget		(L,LUA_REGISTRYINDEX);
				ok				= 0!=lua_rawequal(L,-1,-2);
				lua_pop			(L,2);
			}
			if (!ok)			luaL_argerror(L,1,"wrong object, use ':' to call a method");
			return				*(T*)lua_touserdata(L,1);
		}

		template <class M, bool SELF> struct method;
		template <class C, class R, class... A, bool SELF> struct method<R (C::*)(A...),SELF>
		{
			typedef R			(C::*fn)	(A...);
			template <size_t... I>
			static int			invoke		(lua_State* L, C& c, fn f, std::true_type,  std::index_sequence<I...>)
			{	(c.*f)(get_<typename std::decay<A>::type>::from(L,int(I)+2)...);		lua_pushvalue(L,1);	return 1;	}
			template <size_t... I>
			static int			invoke		(lua_State* L, C& c, fn f, std::false_type, std::index_sequence<I...>)
			{	put(L,(c.*f)(get_<typename std::decay<A>::type>::from(L,int(I)+2)...));	return 1;	}
			static int			call		(lua_State* L)
			{
				fn	f			= *(fn*)lua_touserdata(L,lua_upvalueindex(1));
				return			invoke(L,get_self<C>(L),f,std::integral_constant<bool,SELF>(),std::index_sequence_for<A...>());
			}
		};

		template <class F> struct plain;
		template <class... A> struct plain<void (*)(A...)>
		{
			template <size_t... I>
			static void			invoke		(lua_State* L, void (*f)(A...), std::index_sequence<I...>)
			{	f(get_<typename std::decay<A>::type>::from(L,int(I)+1)...);	}
			static int			call		(lua_State* L)
			{	invoke(L,*(void (**)(A...))lua_touserdata(L,lua_upvalueindex(1)),std::index_sequence_for<A...>());	return 0;	}
		};

		template <class F> void	put_closure	(lua_State* L, F f, lua_CFunction call)
		{
			new					(lua_newuserdata(L,sizeof(F))) F(f);
			lua_pushcclosure	(L,call,1);
		}
	}

	// what stands between the square brackets of module(L)[ ... ]
	struct scope
	{
		std::vector<std::function<void (lua_State*)> >	todo;
	};
	inline scope				operator,	(const scope& a, const scope& b)
	{
		scope					r	= a;
		r.todo.insert			(r.todo.end(),b.todo.begin(),b.todo.end());
		return					r;
	}

	struct module_
	{
		lua_State*				L;
		void					operator[]	(const scope& s)		{ for (size_t i=0; i<s.todo.size(); i++) s.todo[i](L);	}
	};
	inline module_				module		(lua_State* L)			{ module_ m = {L}; return m;		}

	struct value
	{
		std::vector<std::pair<const char*,int> >		v;
		value					(const char* name, int x)			{ v.push_back(std::make_pair(name,x));	}
	};
	inline value				operator,	(const value& a, const value& b)
	{
		value					r	= a;
		r.v.insert				(r.v.end(),b.v.begin(),b.v.end());
		return					r;
	}

	template <class T> struct class_ : public scope
	{
		const char*				name;

		explicit class_			(const char* _name) : name(_name)
		{
			const char*			n	= name;
			todo.push_back		([n](lua_State* L)
			{
				lua_pushlightuserdata	(L,detail::class_key<T>());
				lua_newtable	(L);								// metatable, its own __index
				lua_pushstring	(L,"__index");
				lua_pushvalue	(L,-2);
				lua_rawset		(L,-3);
				lua_pushstring	(L,n);
				lua_pushvalue	(L,-2);
				lua_settable	(L,LUA_GLOBALSINDEX);
				lua_rawset		(L,LUA_REGISTRYINDEX);
			});
		}
		template <bool SELF, class M> class_&	add	(const char* fn, M m)
		{
			todo.push_back		([fn,m](lua_State* L)
			{
				lua_pushlightuserdata	(L,detail::class_key<T>());
				lua_rawget		(L,LUA_REGISTRYINDEX);
				lua_pushstring	(L,fn);
				detail::put_closure		(L,m,&detail::method<M,SELF>::call);
				lua_rawset		(L,-3);
				lua_pop			(L,1);
			});
			return				*this;
		}
		template <class... A>
		class_&					def			(constructor<A...>)						{ return *this;				}	// scripts create no objects
		template <class M>
		class_&					def			(const char* fn, M m)					{ return add<false>(fn,m);	}
		template <class M>
		class_&					def			(const char* fn, M m, returns_self)		{ return add<true> (fn,m);	}

		struct enum_maker
		{
			class_&				c;
			class_&				operator[]	(const value& x)
			{
				for (size_t i=0; i<x.v.size(); i++)
				{
					std::pair<const char*,int>	p = x.v[i];
					c.todo.push_back	([p](lua_State* L)
					{
						lua_pushlightuserdata	(L,detail::class_key<T>());
						lua_rawget		(L,LUA_REGISTRYINDEX);
						lua_pushstring	(L,p.first);
						lua_pushnumber	(L,p.second);
						lua_rawset		(L,-3);
						lua_pop			(L,1);
					});
				}
				return			c;
			}
		};
		enum_maker				enum_		(const char*)			{ enum_maker m = {*this}; return m;	}
	};

	// value of Lua held through the registry
	class object
	{
		lua_State*				L;
		int						ref;
	public:
		object					(lua_State* _L) : L(_L)				{ ref = luaL_ref(L,LUA_REGISTRYINDEX);	}	// takes the top
		object					(const object& o) : L(o.L)			{ o.push(); ref = luaL_ref(L,LUA_REGISTRYINDEX);	}
		~object					()									{ luaL_unref(L,LUA_REGISTRYINDEX,ref);	}
		object&					operator=	(const object& o)
		{
			if (this!=&o)		{ luaL_unref(L,LUA_REGISTRYINDEX,ref); L = o.L; o.push(); ref = luaL_ref(L,LUA_REGISTRYINDEX);	}
			return				*this;
		}
		lua_State*				state		() const				{ return L;							}
		void					push		() const				{ lua_rawgeti(L,LUA_REGISTRYINDEX,ref);	}
		object					operator[]	(const char* key) const
		{
			push				();
			lua_pushstring		(L,key);
			lua_gettable		(L,-2);
			lua_remove			(L,-2);
			return				object(L);
		}
	};
	inline object				get_globals	(lua_State* L)			{ lua_pushvalue(L,LUA_GLOBALSINDEX); return object(L);	}

	template <class R> class functor;
	template <> class functor<void>
	{
		object					f;
	public:
		functor					(const object& o) : f(o)			{ }
		template <class... A>
		void					operator()	(const A&... a) const
		{
			lua_State*	L		= f.state();
			f.push				();
			int			dummy[]	= { 0,(detail::put(L,a),0)... };
			(void)dummy;
			if (lua_pcall(L,int(sizeof...(A)),0,0))
			{
				if (detail::on_error())	detail::on_error()(L);
				lua_pop			(L,1);
			}
		}
	};
	template <class T> T		object_cast	(const object& o)		{ return T(o);						}

	inline void					open		(lua_State*)			{ }
	inline void					set_error_callback	(error_callback f)	{ detail::on_error() = f;		}
	inline error_callback		get_error_callback	()					{ return detail::on_error();	}

	template <class... A>
	void						function	(lua_State* L, const char* name, void (*f)(A...))
	{
		lua_pushstring			(L,name);
		detail::put_closure		(L,f,&detail::plain<void (*)(A...)>::call);
		lua_settable			(L,LUA_GLOBALSINDEX);
	}
}
