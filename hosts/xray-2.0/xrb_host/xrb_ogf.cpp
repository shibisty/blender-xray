// OGF -> X-Ray 2.0 model folder (see xrb_ogf.h). Plain TU: no X-Ray 2.0 headers.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "xrb_ogf.h"

namespace {

// X-Ray 1 OGF (Fmesh.h)
enum {
	OGF_HEADER				= 1,
	OGF_TEXTURE				= 2,
	OGF_VERTICES			= 3,
	OGF_INDICES				= 4,
	OGF_CHILDREN			= 9,
	OGF_CHILDREN_L			= 10,
};
enum {
	MT_NORMAL				= 0,
	MT_HIERRARHY			= 1,
	MT_PROGRESSIVE			= 2,
	MT_SKELETON_GEOMDEF_PM	= 4,
	MT_SKELETON_GEOMDEF_ST	= 5,
	MT_SKELETON_RIGID		= 10,
};
unsigned const FVF_XYZ_NORMAL_TEX1	= 0x002 | 0x010 | ( 1 << 8 );	// P N uv: 32 bytes
unsigned const OGF_VERTEXFORMAT_FVF_1L	= 0x12071980;				// P N T B uv bone: 60 bytes

struct chunk
{
	unsigned				id;
	unsigned char const*	data;
	unsigned				size;
};

bool find_chunk( unsigned char const* data, unsigned size, unsigned id, chunk& out )
{
	unsigned at				= 0;
	while ( at + 8 <= size ) {
		unsigned cid, csize;
		memcpy				( &cid, data + at, 4 );
		memcpy				( &csize, data + at + 4, 4 );
		if ( at + 8 + csize > size )
			return			false;
		if ( ( cid & 0x7fffffff ) == id ) {
			out.id			= id;
			out.data		= data + at + 8;
			out.size		= csize;
			return			true;
		}
		at					+= 8 + csize;
	}
	return					false;
}

void list_chunks( unsigned char const* data, unsigned size, std::vector<chunk>& out )
{
	unsigned at				= 0;
	while ( at + 8 <= size ) {
		unsigned cid, csize;
		memcpy				( &cid, data + at, 4 );
		memcpy				( &csize, data + at + 4, 4 );
		if ( at + 8 + csize > size )
			return;
		chunk c				= { cid & 0x7fffffff, data + at + 8, csize };
		out.push_back		( c );
		at					+= 8 + csize;
	}
}

struct vec3 { float x, y, z; };
inline vec3 sub( vec3 a, vec3 b ) { vec3 r = { a.x - b.x, a.y - b.y, a.z - b.z }; return r; }
inline vec3 add( vec3 a, vec3 b ) { vec3 r = { a.x + b.x, a.y + b.y, a.z + b.z }; return r; }
inline vec3 mul( vec3 a, float s ) { vec3 r = { a.x * s, a.y * s, a.z * s }; return r; }
inline float dot( vec3 a, vec3 b ) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline vec3 cross( vec3 a, vec3 b ) { vec3 r = { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; return r; }
inline vec3 normalize( vec3 a, vec3 fallback ) { float l = sqrtf( dot( a, a ) ); return l > 1e-12f ? mul( a, 1.f / l ) : fallback; }

#pragma pack(push, 1)
struct vert_static
{
	vec3		P, N, T, B;
	float		u, v;
};
#pragma pack(pop)

struct part
{
	std::vector<vert_static>		vertices;
	std::vector<unsigned short>		indices;
	std::string						texture;
	std::string						shader;
};

bool read_part( unsigned char const* data, unsigned size, part& out, std::string& error )
{
	chunk c;
	if ( find_chunk( data, size, OGF_TEXTURE, c ) ) {
		char const* s		= (char const*)c.data;
		size_t const n1		= strnlen( s, c.size );
		out.texture.assign	( s, n1 );
		if ( n1 + 1 < c.size )
			out.shader.assign	( s + n1 + 1, strnlen( s + n1 + 1, c.size - n1 - 1 ) );
	}
	if ( !find_chunk( data, size, OGF_VERTICES, c ) || c.size < 8 ) { error = "part without OGF_VERTICES"; return false; }
	unsigned format, count;
	memcpy					( &format, c.data, 4 );
	memcpy					( &count, c.data + 4, 4 );
	bool has_basis			= false;
	unsigned stride			= 0;
	if ( format == FVF_XYZ_NORMAL_TEX1 )			stride = 32;
	else if ( format == OGF_VERTEXFORMAT_FVF_1L )	{ stride = 60; has_basis = true; }
	else { char t[64]; sprintf( t, "unsupported vertex format 0x%08x", format ); error = t; return false; }
	if ( 8 + size_t(count) * stride > c.size ) { error = "OGF_VERTICES is truncated"; return false; }
	out.vertices.resize		( count );
	for ( unsigned i = 0; i < count; ++i ) {
		float const* f		= (float const*)( c.data + 8 + size_t(i) * stride );
		vert_static& v		= out.vertices[i];
		v.P.x = f[0]; v.P.y = f[1]; v.P.z = f[2];
		v.N.x = f[3]; v.N.y = f[4]; v.N.z = f[5];
		if ( has_basis ) {
			v.T.x = f[6]; v.T.y = f[7]; v.T.z = f[8];
			v.B.x = f[9]; v.B.y = f[10]; v.B.z = f[11];
			v.u = f[12]; v.v = f[13];
		}
		else {
			v.u = f[6]; v.v = f[7];
		}
	}
	if ( !find_chunk( data, size, OGF_INDICES, c ) || c.size < 4 ) { error = "part without OGF_INDICES"; return false; }
	memcpy					( &count, c.data, 4 );
	if ( 4 + size_t(count) * 2 > c.size ) { error = "OGF_INDICES is truncated"; return false; }
	out.indices.resize		( count );
	if ( count )
		memcpy				( &out.indices[0], c.data + 4, size_t(count) * 2 );
	for ( unsigned i = 0; i < count; ++i )
		if ( out.indices[i] >= out.vertices.size() ) { error = "index out of range"; return false; }

	if ( !has_basis ) {
		// tangent = dP/du, binormal = dP/dv (accumulated per triangle, orthogonalized to the normal)
		std::vector<vec3> t( out.vertices.size() ), b( out.vertices.size() );
		vec3 const zero		= { 0, 0, 0 };
		for ( size_t i = 0; i < t.size(); ++i ) { t[i] = zero; b[i] = zero; }
		for ( size_t i = 0; i + 2 < out.indices.size(); i += 3 ) {
			vert_static const& a = out.vertices[ out.indices[i] ];
			vert_static const& p = out.vertices[ out.indices[i + 1] ];
			vert_static const& q = out.vertices[ out.indices[i + 2] ];
			vec3 const e1	= sub( p.P, a.P ), e2 = sub( q.P, a.P );
			float const du1	= p.u - a.u, dv1 = p.v - a.v, du2 = q.u - a.u, dv2 = q.v - a.v;
			float r			= du1 * dv2 - du2 * dv1;
			if ( fabsf( r ) < 1e-20f ) r = 1.f;
			vec3 const ft	= mul( sub( mul( e1, dv2 ), mul( e2, dv1 ) ), 1.f / r );
			vec3 const fb	= mul( sub( mul( e2, du1 ), mul( e1, du2 ) ), 1.f / r );
			for ( int k = 0; k < 3; ++k ) {
				t[ out.indices[i + k] ] = add( t[ out.indices[i + k] ], ft );
				b[ out.indices[i + k] ] = add( b[ out.indices[i + k] ], fb );
			}
		}
		for ( size_t i = 0; i < out.vertices.size(); ++i ) {
			vert_static& v	= out.vertices[i];
			vec3 const n	= normalize( v.N, mul( v.N, 0 ) );
			vec3 alt		= fabsf( n.y ) < 0.9f ? cross( n, vec3{ 0, 1, 0 } ) : cross( n, vec3{ 1, 0, 0 } );
			vec3 tt			= sub( t[i], mul( n, dot( n, t[i] ) ) );
			tt				= normalize( tt, normalize( alt, vec3{ 1, 0, 0 } ) );
			vec3 bb			= cross( n, tt );
			if ( dot( bb, b[i] ) < 0 )
				bb			= mul( bb, -1.f );
			v.T				= tt;
			v.B				= bb;
		}
	}
	return					true;
}

bool read_parts( unsigned char const* data, unsigned size, std::vector<part>& parts, std::string& error )
{
	chunk header;
	if ( !find_chunk( data, size, OGF_HEADER, header ) || header.size < 2 ) { error = "no OGF_HEADER"; return false; }
	unsigned const type		= header.data[1];
	chunk children;
	if ( find_chunk( data, size, OGF_CHILDREN, children ) ) {
		std::vector<chunk> list;
		list_chunks			( children.data, children.size, list );
		for ( size_t i = 0; i < list.size(); ++i ) {
			part p;
			if ( !read_part( list[i].data, list[i].size, p, error ) )
				return		false;
			parts.push_back	( p );
		}
		return				true;
	}
	if ( type == MT_NORMAL || type == MT_PROGRESSIVE || type == MT_SKELETON_GEOMDEF_ST || type == MT_SKELETON_GEOMDEF_PM ) {
		part p;
		if ( !read_part( data, size, p, error ) )
			return			false;
		parts.push_back		( p );
		return				true;
	}
	char t[64];
	sprintf					( t, "unsupported OGF model type %u", type );
	error					= t;
	return					false;
}

void append( std::string& s, char const* format, ... )
{
	char buffer[1024];
	va_list args;
	va_start				( args, format );
	_vsnprintf				( buffer, sizeof(buffer) - 1, format, args );
	va_end					( args );
	buffer[sizeof(buffer) - 1] = 0;
	s						+= buffer;
}

std::string lua_string( std::string const& s )
{
	std::string r			= "\"";
	for ( size_t i = 0; i < s.size(); ++i ) {
		if ( s[i] == '"' || s[i] == '\\' ) r += '\\';
		r					+= s[i];
	}
	return					r + "\"";
}

void bounds_text( std::string& s, vec3 bmin, vec3 bmax )
{
	vec3 const c			= mul( add( bmin, bmax ), 0.5f );
	vec3 const h			= sub( bmax, c );
	float const r			= sqrtf( dot( h, h ) ) > 0.001f ? sqrtf( dot( h, h ) ) : 0.001f;
	append( s, "bounding_box = {\r\n\tmax = float3( %.9g, %.9g, %.9g ),\r\n\tmin = float3( %.9g, %.9g, %.9g ),\r\n} -- bounding_box\r\n\r\n",
			bmax.x, bmax.y, bmax.z, bmin.x, bmin.y, bmin.z );
	append( s, "bounding_sphere = {\r\n\tpos = float3( %.9g, %.9g, %.9g ),\r\n\tradius = %.9g,\r\n} -- bounding_sphere\r\n\r\n",
			c.x, c.y, c.z, r );
}

} // namespace

bool xrb_make_dirs( std::string const& path )
{
	for ( size_t i = 3; i <= path.size(); ++i ) {
		if ( i == path.size() || path[i] == '\\' || path[i] == '/' ) {
			std::string const sub_path = path.substr( 0, i );
			if ( !CreateDirectoryA( sub_path.c_str(), 0 ) && GetLastError() != ERROR_ALREADY_EXISTS )
				return		false;
		}
	}
	return					true;
}

bool xrb_write_file( std::string const& path, void const* data, size_t size )
{
	FILE* const f			= fopen( path.c_str(), "wb" );
	if ( !f )
		return				false;
	bool const ok			= fwrite( data, 1, size, f ) == size;
	return					( fclose( f ) == 0 ) && ok;
}

void xrb_remove_tree( std::string const& path )
{
	WIN32_FIND_DATAA fd;
	HANDLE const h			= FindFirstFileA( ( path + "\\*" ).c_str(), &fd );
	if ( h != INVALID_HANDLE_VALUE ) {
		do {
			if ( !strcmp( fd.cFileName, "." ) || !strcmp( fd.cFileName, ".." ) )
				continue;
			std::string const child = path + "\\" + fd.cFileName;
			if ( fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY )
				xrb_remove_tree	( child );
			else {
				SetFileAttributesA	( child.c_str(), FILE_ATTRIBUTE_NORMAL );
				DeleteFileA		( child.c_str() );
			}
		} while ( FindNextFileA( h, &fd ) );
		FindClose			( h );
	}
	RemoveDirectoryA		( path.c_str() );
}

bool xrb_ogf_surfaces( void const* data, unsigned size, std::vector<xrb_ogf_surface>& surfaces, std::string& error )
{
	std::vector<part> parts;
	if ( !read_parts( (unsigned char const*)data, size, parts, error ) )
		return				false;
	surfaces.clear			( );
	for ( size_t i = 0; i < parts.size(); ++i ) {
		xrb_ogf_surface s;
		s.texture			= parts[i].texture;
		s.shader			= parts[i].shader;
		surfaces.push_back	( s );
	}
	return					true;
}

bool xrb_ogf_to_model( void const* data, unsigned size, std::vector<xrb_ogf_surface> const& surfaces,
					   std::string const& model_dir, std::string& error )
{
	std::vector<part> parts;
	if ( !read_parts( (unsigned char const*)data, size, parts, error ) )
		return				false;
	if ( parts.empty() ) { error = "OGF without geometry"; return false; }
	if ( parts.size() != surfaces.size() ) { error = "surface count mismatch"; return false; }

	xrb_remove_tree			( model_dir );
	std::string const render_dir = model_dir + "\\render";
	if ( !xrb_make_dirs( render_dir ) ) { error = "cannot create " + render_dir; return false; }

	vec3 const big			= { 1e30f, 1e30f, 1e30f };
	vec3 model_min			= big, model_max = mul( big, -1.f );
	std::string settings_surfaces, settings_materials;
	for ( size_t i = 0; i < parts.size(); ++i ) {
		part const& p		= parts[i];
		char name[32];
		sprintf				( name, "s%u", unsigned(i) );
		std::string const dir	= render_dir + "\\" + name;
		if ( !xrb_make_dirs( dir ) ) { error = "cannot create " + dir; return false; }

		vec3 bmin = big, bmax = mul( big, -1.f );
		for ( size_t k = 0; k < p.vertices.size(); ++k ) {
			vec3 const& v	= p.vertices[k].P;
			bmin.x = v.x < bmin.x ? v.x : bmin.x; bmin.y = v.y < bmin.y ? v.y : bmin.y; bmin.z = v.z < bmin.z ? v.z : bmin.z;
			bmax.x = v.x > bmax.x ? v.x : bmax.x; bmax.y = v.y > bmax.y ? v.y : bmax.y; bmax.z = v.z > bmax.z ? v.z : bmax.z;
		}
		if ( p.vertices.empty() ) { bmin = vec3{ 0, 0, 0 }; bmax = bmin; }
		model_min.x = bmin.x < model_min.x ? bmin.x : model_min.x; model_min.y = bmin.y < model_min.y ? bmin.y : model_min.y; model_min.z = bmin.z < model_min.z ? bmin.z : model_min.z;
		model_max.x = bmax.x > model_max.x ? bmax.x : model_max.x; model_max.y = bmax.y > model_max.y ? bmax.y : model_max.y; model_max.z = bmax.z > model_max.z ? bmax.z : model_max.z;

		std::vector<unsigned char> buffer( 4 + p.vertices.size() * sizeof(vert_static) );
		unsigned const vcount	= unsigned( p.vertices.size() );
		memcpy				( &buffer[0], &vcount, 4 );
		if ( vcount )
			memcpy			( &buffer[4], &p.vertices[0], p.vertices.size() * sizeof(vert_static) );
		if ( !xrb_write_file( dir + "\\vertices", &buffer[0], buffer.size() ) ) { error = "cannot write vertices"; return false; }

		buffer.resize		( 4 + p.indices.size() * 2 );
		unsigned const icount	= unsigned( p.indices.size() );
		memcpy				( &buffer[0], &icount, 4 );
		if ( icount )
			memcpy			( &buffer[4], &p.indices[0], p.indices.size() * 2 );
		if ( !xrb_write_file( dir + "\\indices", &buffer[0], buffer.size() ) ) { error = "cannot write indices"; return false; }

		std::string props;
		bounds_text			( props, bmin, bmax );
		append( props, "source = {\r\n\tindices = %u,\r\n\tmesh_name = %s,\r\n\tprimitives = %u,\r\n\ttexture_name = %s,\r\n\tvertices = %u,\r\n} -- source\r\n\r\n",
				icount, lua_string( name ).c_str(), icount / 3, lua_string( p.texture ).c_str(), vcount );
		props				+= "type = 0\r\nversion = 0\r\n";
		if ( !xrb_write_file( dir + "\\export_properties", props.data(), props.size() ) ) { error = "cannot write export_properties"; return false; }

		append				( settings_surfaces, "\t\t\t%s = \"\",\r\n", name );
		append				( settings_materials, "\t%s = {\r\n\t\tmaterial_name = %s,\r\n\t}, -- %s\r\n\r\n",
							  name, lua_string( surfaces[i].material ).c_str(), name );
	}

	std::string props;
	bounds_text				( props, model_min, model_max );
	props					+= "type = 1\r\nversion = 0\r\n";
	if ( !xrb_write_file( render_dir + "\\export_properties", props.data(), props.size() ) ) { error = "cannot write export_properties"; return false; }

	std::string settings	= "lod_hierrarchy = {\r\n\tLOD0 = {\r\n\t\tsurfaces = {\r\n";
	settings				+= settings_surfaces;
	settings				+= "\t\t}, -- surfaces\r\n\r\n\t}, -- LOD0\r\n\r\n} -- lod_hierrarchy\r\n\r\nmaterial_settings = {\r\n";
	settings				+= settings_materials;
	settings				+= "} -- material_settings\r\n\r\n";
	if ( !xrb_write_file( model_dir + "\\settings", settings.data(), settings.size() ) ) { error = "cannot write settings"; return false; }
	return					true;
}
