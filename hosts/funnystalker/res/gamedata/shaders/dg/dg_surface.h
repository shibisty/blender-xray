// net703 (doc/dg_plan.md 3.9-3.10, ступень 4 «Поверхности», S4.0b-c): общая библиотека поверхностей - мировые
// координаты точки G-буфера, трипланарная и биплоскостная выборки, смешивание по высоте, точка подмешивания слоёв
// (маски мира, слои моделей) перед pack_gbuffer. Нужны m_V и eye_position (shared\common.h).
#ifndef DG_SURFACE_H
#define DG_SURFACE_H

// точка и направление вида -> мир (m_V: мир -> вид, строки - оси вида)
float3 dg_world_pos( float3 Pv ) { return eye_position + mul( Pv, (float3x3)m_V ); }
float3 dg_world_dir( float3 Dv ) { return mul( Dv, (float3x3)m_V ); }

// веса трипланарки по нормали мира: sharp - резкость перехода между осями (4..8)
float3 dg_tri_weights( float3 n, float sharp )
{
	float3 w = pow( abs( n ), sharp );
	return w / max( w.x + w.y + w.z, 1e-5 );
}

// трипланарная выборка: три проекции (yz, xz, xy) по весам нормали; scale - повторов на метр
float4 dg_triplanar( Texture2D t, SamplerState s, float3 p, float3 n, float scale, float sharp )
{
	const float3 w = dg_tri_weights( n, sharp );
	return t.Sample( s, p.zy * scale ) * w.x + t.Sample( s, p.xz * scale ) * w.y + t.Sample( s, p.xy * scale ) * w.z;
}

// биплоскостная выборка (И. Килес): две главные оси вместо трёх - две выборки; градиенты - от точки, без швов мипов
float4 dg_biplanar( Texture2D t, SamplerState s, float3 p, float3 n, float scale, float sharp )
{
	const float3 dx = ddx( p ) * scale, dy = ddy( p ) * scale;
	const float3 a = abs( n );
	const int3 ma = ( a.x > a.y && a.x > a.z ) ? int3( 0, 1, 2 ) : ( a.y > a.z ) ? int3( 1, 2, 0 ) : int3( 2, 0, 1 );
	const int3 mi = ( a.x < a.y && a.x < a.z ) ? int3( 0, 1, 2 ) : ( a.y < a.z ) ? int3( 1, 2, 0 ) : int3( 2, 0, 1 );
	const int3 me = int3( 3, 3, 3 ) - mi - ma;
	const float3 ps = p * scale;
	const float4 x = t.SampleGrad( s, float2( ps[ma.y], ps[ma.z] ), float2( dx[ma.y], dx[ma.z] ), float2( dy[ma.y], dy[ma.z] ) );
	const float4 y = t.SampleGrad( s, float2( ps[me.y], ps[me.z] ), float2( dx[me.y], dx[me.z] ), float2( dy[me.y], dy[me.z] ) );
	float2 w = float2( a[ma.x], a[me.x] );
	w = saturate( ( w - 0.5773 ) / ( 1.0 - 0.5773 ) );
	w = pow( w, sharp / 8.0 );
	return ( x * w.x + y * w.y ) / max( w.x + w.y, 1e-5 );
}

// доля слоя b при смешивании по высоте: ha, hb - высоты слоёв (0..1, карта высот или яркость), w - доля по маске,
// depth - ширина перехода (0,05..0,3): камень проступает сквозь траву, грязь - в щелях
float dg_height_blend( float ha, float hb, float w, float depth )
{
	const float A = ha + ( 1.0 - w );
	const float B = hb + w;
	const float m = max( A, B ) - depth;
	const float wa = max( A - m, 0.0 );
	const float wb = max( B - m, 0.0 );
	return wb / max( wa + wb, 1e-5 );
}

// S4.0c: слои поверхности перед записью в G-буфер - нормаль и точка вида, hemi, альбедо (rgb) и блеск (a).
// Пока пусто; сюда - маски мира (мокрость, копоть, снег) и слои моделей (дорожка C)
void dg_surface_layers( inout float3 Nv, float3 Pv, float hemi, inout float4 col )
{
}

#endif
