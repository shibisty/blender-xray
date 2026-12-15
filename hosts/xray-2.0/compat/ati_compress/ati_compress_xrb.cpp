// blender-xray museum (hosts/xray-2.0): replacement of ATI_Compress (AMD, closed source, prebuilt
// `ati_compress_mt_dll_vc8.lib`; not part of the leaked tree) for xray_texture_compressor.dll.
// texture_compressor calls only ATI_TC_CalculateBufferSize and ATI_TC_ConvertTexture, from an ARGB_8888,
// RGB_888 (24 bpp images) or ARGB_16 (16 bit per channel images) source (cook_dds_body_from_fb). Blocks are encoded here with a plain range fit (bounding box
// endpoints), so the output is valid BC1-BC5 but not bit-identical to what AMD's library produced; the
// high quality path of texture_compressor uses nvtt and is not affected.
#include <windows.h>
#include <string.h>
#include "../../../../museum/xray-2.0/sources/amd/compress/ATI_Compress.h"

namespace {

struct format_info {
	ATI_TC_FORMAT	format;
	int				bytes_per_pixel;	// uncompressed
	int				bytes_per_block;	// block compressed (4x4)
};

format_info const s_formats[] = {
	{ ATI_TC_FORMAT_ARGB_8888, 4, 0 }, { ATI_TC_FORMAT_RGB_888, 3, 0 }, { ATI_TC_FORMAT_RG_8, 2, 0 },
	{ ATI_TC_FORMAT_R_8, 1, 0 },
	{ ATI_TC_FORMAT_DXT1, 0, 8 }, { ATI_TC_FORMAT_BC1, 0, 8 }, { ATI_TC_FORMAT_ATI1N, 0, 8 }, { ATI_TC_FORMAT_BC4, 0, 8 },
	{ ATI_TC_FORMAT_DXT3, 0, 16 }, { ATI_TC_FORMAT_BC2, 0, 16 }, { ATI_TC_FORMAT_DXT5, 0, 16 }, { ATI_TC_FORMAT_BC3, 0, 16 },
	{ ATI_TC_FORMAT_DXT5_xGBR, 0, 16 }, { ATI_TC_FORMAT_DXT5_RxBG, 0, 16 }, { ATI_TC_FORMAT_DXT5_RBxG, 0, 16 },
	{ ATI_TC_FORMAT_DXT5_xRBG, 0, 16 }, { ATI_TC_FORMAT_DXT5_RGxB, 0, 16 }, { ATI_TC_FORMAT_DXT5_xGxR, 0, 16 },
	{ ATI_TC_FORMAT_ATI2N, 0, 16 }, { ATI_TC_FORMAT_ATI2N_XY, 0, 16 }, { ATI_TC_FORMAT_BC5, 0, 16 },
	{ ATI_TC_FORMAT_ATI2N_DXT5, 0, 16 },
};

format_info const* find( ATI_TC_FORMAT f )
{
	for ( size_t i = 0; i < sizeof( s_formats ) / sizeof( s_formats[0] ); ++i )
		if ( s_formats[i].format == f )
			return &s_formats[i];
	return 0;
}

// channel indices into an RGBA pixel: 0 R, 1 G, 2 B, 3 A, -1 zero
struct swizzle { int r, g, b, a; };

bool dxt5_swizzle( ATI_TC_FORMAT f, swizzle& s )
{
	switch ( f ) {	// names list what goes into R, G, B, then A
	case ATI_TC_FORMAT_DXT5_xGBR:	s.r = -1; s.g = 1; s.b = 2;  s.a = 0; return true;
	case ATI_TC_FORMAT_DXT5_RxBG:	s.r = 0;  s.g = -1; s.b = 2; s.a = 1; return true;
	case ATI_TC_FORMAT_DXT5_RBxG:	s.r = 0;  s.g = 2; s.b = -1; s.a = 1; return true;
	case ATI_TC_FORMAT_DXT5_xRBG:	s.r = -1; s.g = 0; s.b = 2;  s.a = 1; return true;
	case ATI_TC_FORMAT_DXT5_RGxB:	s.r = 0;  s.g = 1; s.b = -1; s.a = 2; return true;
	case ATI_TC_FORMAT_DXT5_xGxR:
	case ATI_TC_FORMAT_ATI2N_DXT5:	s.r = -1; s.g = 1; s.b = -1; s.a = 0; return true;
	default:						return false;
	}
}

inline unsigned char pick( unsigned char const* rgba, int c ) { return c < 0 ? 0 : rgba[c]; }

bool is_source_format( ATI_TC_FORMAT f )
{
	return f == ATI_TC_FORMAT_ARGB_8888 || f == ATI_TC_FORMAT_RGB_888 || f == ATI_TC_FORMAT_ARGB_16;
}

unsigned source_pixel_size( ATI_TC_FORMAT f )
{
	return f == ATI_TC_FORMAT_ARGB_16 ? 8 : f == ATI_TC_FORMAT_RGB_888 ? 3 : 4;
}

// one source pixel as R G B A bytes; channels are stored B G R (A) in memory, as in ARGB_8888
void read_pixel( ATI_TC_Texture const& src, unsigned x, unsigned y, unsigned char d[4] )
{
	unsigned const size = source_pixel_size( src.format );
	unsigned const pitch = src.dwPitch ? src.dwPitch : src.dwWidth * size;
	unsigned char const* p = src.pData + y * pitch + x * size;
	if ( src.format == ATI_TC_FORMAT_ARGB_16 ) {
		unsigned short const* w = (unsigned short const*)p;
		d[0] = (unsigned char)( w[2] >> 8 ); d[1] = (unsigned char)( w[1] >> 8 );
		d[2] = (unsigned char)( w[0] >> 8 ); d[3] = (unsigned char)( w[3] >> 8 );
		return;
	}
	d[0] = p[2]; d[1] = p[1]; d[2] = p[0];
	d[3] = size == 4 ? p[3] : 255;
}

// one 4x4 block of RGBA pixels (clamped at the texture edge)
void read_block( ATI_TC_Texture const& src, unsigned x0, unsigned y0, unsigned char rgba[64] )
{
	for ( unsigned y = 0; y < 4; ++y )
		for ( unsigned x = 0; x < 4; ++x ) {
			unsigned const sx = ( x0 + x < src.dwWidth ) ? x0 + x : src.dwWidth - 1;
			unsigned const sy = ( y0 + y < src.dwHeight ) ? y0 + y : src.dwHeight - 1;
			read_pixel( src, sx, sy, rgba + ( y * 4 + x ) * 4 );
		}
}

inline unsigned short to565( int r, int g, int b )
{
	return (unsigned short)( ( ( r * 31 + 127 ) / 255 ) << 11 | ( ( g * 63 + 127 ) / 255 ) << 5 | ( ( b * 31 + 127 ) / 255 ) );
}

inline void from565( unsigned short c, int& r, int& g, int& b )
{
	r = ( c >> 11 ) & 31; r = ( r << 3 ) | ( r >> 2 );
	g = ( c >> 5 ) & 63;  g = ( g << 2 ) | ( g >> 4 );
	b = c & 31;           b = ( b << 3 ) | ( b >> 2 );
}

// BC1 colour block (8 bytes) of RGBA pixels; transparent: pixels with a == 0 use the 3-colour mode index 3
void colour_block( unsigned char const rgba[64], bool transparent, unsigned char* out )
{
	int lo[3] = { 255, 255, 255 }, hi[3] = { 0, 0, 0 };
	bool any_transparent = false;
	for ( int i = 0; i < 16; ++i ) {
		if ( transparent && rgba[i * 4 + 3] == 0 ) { any_transparent = true; continue; }
		for ( int c = 0; c < 3; ++c ) {
			if ( rgba[i * 4 + c] < lo[c] ) lo[c] = rgba[i * 4 + c];
			if ( rgba[i * 4 + c] > hi[c] ) hi[c] = rgba[i * 4 + c];
		}
	}
	if ( lo[0] > hi[0] ) { lo[0] = lo[1] = lo[2] = hi[0] = hi[1] = hi[2] = 0; }
	unsigned short c0 = to565( hi[0], hi[1], hi[2] ), c1 = to565( lo[0], lo[1], lo[2] );
	bool const three = any_transparent;			// 3 colours + transparent needs c0 <= c1
	if ( three ? c0 > c1 : c0 < c1 ) { unsigned short t = c0; c0 = c1; c1 = t; }
	int pal[4][3];
	from565( c0, pal[0][0], pal[0][1], pal[0][2] );
	from565( c1, pal[1][0], pal[1][1], pal[1][2] );
	for ( int c = 0; c < 3; ++c ) {
		if ( three || c0 == c1 ) {
			pal[2][c] = ( pal[0][c] + pal[1][c] ) / 2; pal[3][c] = 0;
		} else {
			pal[2][c] = ( 2 * pal[0][c] + pal[1][c] ) / 3; pal[3][c] = ( pal[0][c] + 2 * pal[1][c] ) / 3;
		}
	}
	unsigned indices = 0;
	for ( int i = 0; i < 16; ++i ) {
		unsigned best = 0;
		if ( three && transparent && rgba[i * 4 + 3] == 0 )
			best = 3;
		else {
			int best_d = 1 << 30;
			int const n = ( three || c0 == c1 ) ? 3 : 4;
			for ( int k = 0; k < n; ++k ) {
				int d = 0;
				for ( int c = 0; c < 3; ++c ) { int e = rgba[i * 4 + c] - pal[k][c]; d += e * e; }
				if ( d < best_d ) { best_d = d; best = k; }
			}
		}
		indices |= best << ( i * 2 );
	}
	out[0] = (unsigned char)c0; out[1] = (unsigned char)( c0 >> 8 );
	out[2] = (unsigned char)c1; out[3] = (unsigned char)( c1 >> 8 );
	for ( int k = 0; k < 4; ++k ) out[4 + k] = (unsigned char)( indices >> ( k * 8 ) );
}

// BC4 / DXT5 alpha block (8 bytes) of one channel, 8-value interpolation
void bc4_block( unsigned char const rgba[64], int channel, unsigned char* out )
{
	int lo = 255, hi = 0;
	for ( int i = 0; i < 16; ++i ) {
		int const v = rgba[i * 4 + channel];
		if ( v < lo ) lo = v;
		if ( v > hi ) hi = v;
	}
	int pal[8];
	pal[0] = hi; pal[1] = lo;
	for ( int k = 1; k < 7; ++k )
		pal[k + 1] = ( ( 7 - k ) * hi + k * lo ) / 7;
	unsigned long long bits = 0;
	for ( int i = 0; i < 16; ++i ) {
		int const v = rgba[i * 4 + channel];
		int best = 0, best_d = 1 << 30;
		for ( int k = 0; k < 8; ++k ) { int d = v - pal[k]; d *= d; if ( d < best_d ) { best_d = d; best = k; } }
		if ( hi == lo ) best = 0;
		bits |= (unsigned long long)best << ( i * 3 );
	}
	out[0] = (unsigned char)hi; out[1] = (unsigned char)lo;
	for ( int k = 0; k < 6; ++k ) out[2 + k] = (unsigned char)( bits >> ( k * 8 ) );
}

// BC2 explicit 4-bit alpha (8 bytes)
void explicit_alpha_block( unsigned char const rgba[64], unsigned char* out )
{
	for ( int i = 0; i < 8; ++i ) {
		int const a0 = ( rgba[( i * 2 ) * 4 + 3] * 15 + 127 ) / 255, a1 = ( rgba[( i * 2 + 1 ) * 4 + 3] * 15 + 127 ) / 255;
		out[i] = (unsigned char)( a0 | ( a1 << 4 ) );
	}
}

} // namespace

extern "C" {

ATI_TC_DWORD ATI_TC_API ATI_TC_CalculateBufferSize( const ATI_TC_Texture* t )
{
	if ( !t )
		return 0;
	format_info const* f = find( t->format );
	if ( !f )
		return 0;
	if ( f->bytes_per_block )
		return ( ( t->dwWidth + 3 ) / 4 ) * ( ( t->dwHeight + 3 ) / 4 ) * f->bytes_per_block;
	unsigned const pitch = t->dwPitch ? t->dwPitch : t->dwWidth * f->bytes_per_pixel;
	return pitch * t->dwHeight;
}

ATI_TC_ERROR ATI_TC_API ATI_TC_ConvertTexture( const ATI_TC_Texture* src, ATI_TC_Texture* dst,
	const ATI_TC_CompressOptions* options, ATI_TC_Feedback_Proc, DWORD_PTR, DWORD_PTR )
{
	if ( !src || !src->pData )
		return ATI_TC_ERR_INVALID_SOURCE_TEXTURE;
	if ( !dst || !dst->pData )
		return ATI_TC_ERR_INVALID_DEST_TEXTURE;
	if ( !is_source_format( src->format ) )
		return ATI_TC_ERR_UNSUPPORTED_SOURCE_FORMAT;
	if ( src->dwWidth != dst->dwWidth || src->dwHeight != dst->dwHeight )
		return ATI_TC_ERR_SIZE_MISMATCH;
	format_info const* f = find( dst->format );
	if ( !f )
		return ATI_TC_ERR_UNSUPPORTED_DEST_FORMAT;
	if ( dst->dwDataSize < ATI_TC_CalculateBufferSize( dst ) )
		return ATI_TC_ERR_INVALID_DEST_TEXTURE;

	unsigned const w = src->dwWidth, h = src->dwHeight;
	if ( !f->bytes_per_block ) {
		unsigned const dpitch = dst->dwPitch ? dst->dwPitch : w * f->bytes_per_pixel;
		for ( unsigned y = 0; y < h; ++y )
			for ( unsigned x = 0; x < w; ++x ) {
				unsigned char c[4];											// R G B A
				read_pixel( *src, x, y, c );
				unsigned char* d = dst->pData + y * dpitch + x * f->bytes_per_pixel;
				switch ( dst->format ) {
				case ATI_TC_FORMAT_ARGB_8888:	d[0] = c[2]; d[1] = c[1]; d[2] = c[0]; d[3] = c[3]; break;
				case ATI_TC_FORMAT_RGB_888:		d[0] = c[2]; d[1] = c[1]; d[2] = c[0]; break;
				case ATI_TC_FORMAT_RG_8:		d[0] = c[1]; d[1] = c[0]; break;	// G, R (little-endian RG)
				default:						d[0] = c[0]; break;					// R_8
				}
			}
		return ATI_TC_OK;
	}

	unsigned char* out = dst->pData;
	unsigned char rgba[64], tmp[64];
	for ( unsigned by = 0; by < h; by += 4 )
		for ( unsigned bx = 0; bx < w; bx += 4 ) {
			read_block( *src, bx, by, rgba );
			swizzle s;
			switch ( dst->format ) {
			case ATI_TC_FORMAT_DXT1:
			case ATI_TC_FORMAT_BC1:
				if ( options && options->bDXT1UseAlpha )
					for ( int i = 0; i < 16; ++i )
						rgba[i * 4 + 3] = rgba[i * 4 + 3] < options->nAlphaThreshold ? 0 : 255;
				colour_block( rgba, options && options->bDXT1UseAlpha, out );
				out += 8;
				break;
			case ATI_TC_FORMAT_DXT3:
			case ATI_TC_FORMAT_BC2:
				explicit_alpha_block( rgba, out );
				colour_block( rgba, false, out + 8 );
				out += 16;
				break;
			case ATI_TC_FORMAT_DXT5:
			case ATI_TC_FORMAT_BC3:
				bc4_block( rgba, 3, out );
				colour_block( rgba, false, out + 8 );
				out += 16;
				break;
			case ATI_TC_FORMAT_ATI1N:
			case ATI_TC_FORMAT_BC4:
				bc4_block( rgba, 0, out );
				out += 8;
				break;
			case ATI_TC_FORMAT_ATI2N:			// Y (green) first, then X (red)
				bc4_block( rgba, 1, out );
				bc4_block( rgba, 0, out + 8 );
				out += 16;
				break;
			case ATI_TC_FORMAT_ATI2N_XY:
			case ATI_TC_FORMAT_BC5:
				bc4_block( rgba, 0, out );
				bc4_block( rgba, 1, out + 8 );
				out += 16;
				break;
			default:
				if ( !dxt5_swizzle( dst->format, s ) )
					return ATI_TC_ERR_UNSUPPORTED_DEST_FORMAT;
				for ( int i = 0; i < 16; ++i ) {
					unsigned char const* p = rgba + i * 4;
					tmp[i * 4 + 0] = pick( p, s.r ); tmp[i * 4 + 1] = pick( p, s.g );
					tmp[i * 4 + 2] = pick( p, s.b ); tmp[i * 4 + 3] = pick( p, s.a );
				}
				bc4_block( tmp, 3, out );
				colour_block( tmp, false, out + 8 );
				out += 16;
				break;
			}
		}
	return ATI_TC_OK;
}

} // extern "C"
