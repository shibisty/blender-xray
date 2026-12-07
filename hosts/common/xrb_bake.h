// xrb_bake.h — запекание hemi и солнца в вершины статики уровня-подставки, как xrLC для MU-моделей
// (xrMU_Model_Calc_lighting.cpp + LightPoint в xrDeflectorLight.cpp):
//   - «свет неба» — направления полусферы xrHemisphereBuild (качество 1: 26, 2: 91), энергия 1/N каждому;
//   - для направления L с N·L > 0 луч из P + N·0.01 + L·0.001 по CForm уровня: свободен — hemi += 1/N;
//   - солнце: N·L · (луч к солнцу свободен);
//   - n_samples проходов: нормаль дрожит в конусе 30°, точка сдвигается вдоль неё на 0..0.2 м; среднее.
// Вершины — из level.geom подставки (формат r1v_vert xrLC: P, N+hemi, T, B, C(rgb, sun), tc), hemi пишется в N.w,
// солнце — в C.a; файл переписывается на месте (размер тот же — список файлов движка не меняется).
// Окклюдеры — CForm загруженного уровня (аддон пишет в level.cform все треугольники сцены).
// Подключается в xrb_bridge.cpp каждой версии после заголовков движка (FS, CDB, Fvector).
#pragma once

#include <thread>
#include <vector>
#include "xrb_hemi_tables.h"

struct xrb_bake_result
{
	int		vertices;		// обработано вершин
	int		buffers;		// буферов формата r1v_vert
	float	seconds;
	const char* error;
};

// OpenXRay: режим луча — аргументом ray_query (ray_options убран)
#ifdef XRB_OXR
#define XRB_RAY(C, model, P, D, range) (C).ray_query(CDB::OPT_ONLYFIRST, model, P, D, range)
#else
#define XRB_RAY(C, model, P, D, range) (C).ray_query(model, P, D, range)
#endif

namespace xrb_bake_detail
{
	// D3DVERTEXELEMENT9: Stream(2) Offset(2) Type(1) Method(1) Usage(1) UsageIndex(1)
	struct elem { u16 stream, offset; u8 type, method, usage, index; };

	inline bool is_r1v_vert(const elem* e, int n)
	{
		// POSITION FLOAT3, NORMAL/TANGENT/BINORMAL/COLOR D3DCOLOR, TEXCOORD0 SHORT2 — 32 байта
		static const u8 usage[6] = { 0 /*POSITION*/, 3 /*NORMAL*/, 6 /*TANGENT*/, 7 /*BINORMAL*/, 10 /*COLOR*/, 5 /*TEXCOORD*/ };
		static const u16 offs[6] = { 0, 12, 16, 20, 24, 28 };
		if (n != 6) return false;
		for (int i = 0; i < 6; ++i) if (e[i].usage != usage[i] || e[i].offset != offs[i]) return false;
		return true;
	}

	inline float unpack(u8 b) { return float(b) / 127.5f - 1.f; }

	struct job
	{
		u8*				data;		// начало вершин буфера
		int				first, last;
		const CDB::MODEL* model;
		const float		(*dirs)[3];
		int				ndirs;
		int				samples;
		bool			sun;
		Fvector			sun_to;		// к солнцу
		u32				seed0;		// номер первой вершины блока (случайные нормали не зависят от разбиения)
	};

	inline u32 rnd(u32& s) { s = s * 1664525u + 1013904223u; return s; }
	inline float frnd(u32& s) { return float(rnd(s) >> 8) / float(1 << 24); }

	inline void run(job J)
	{
		CDB::COLLIDER C;
#ifndef XRB_OXR
		C.ray_options(CDB::OPT_ONLYFIRST);
#endif
		const float E = 1.f / float(J.ndirs);
		for (int v = J.first; v < J.last; ++v)
		{
			u8* p = J.data + v * 32;
			Fvector P; memcpy(&P, p, 12);
			// D3DCOLOR (A<<24 | R<<16 | G<<8 | B), в памяти B G R A; u8_vec4(N, hemi): R=x, G=y, B=z, A=hemi
			Fvector vN; vN.set(unpack(p[14]), unpack(p[13]), unpack(p[12])); vN.normalize_safe();
			u32 seed = (J.seed0 + u32(v)) * 2654435761u + 12345u;
			float hemi = 0.f, sun = 0.f;
			for (int s = 0; s < J.samples; ++s)
			{
				Fvector N = vN;
				if (s)
				{
					// случайное направление в конусе 30° вокруг нормали (Fvector::random_dir)
					Fvector r; r.set(frnd(seed) * 2.f - 1.f, frnd(seed) * 2.f - 1.f, frnd(seed) * 2.f - 1.f);
					N.mad(vN, r, 0.57735f).normalize_safe();
				}
				float a = 0.2f * float(s) / float(J.samples);
				Fvector Pn; Pn.mad(P, N, a); Pn.mad(N, 0.01f);
				for (int i = 0; i < J.ndirs; ++i)
				{
					Fvector L; L.set(J.dirs[i][0], J.dirs[i][1], J.dirs[i][2]);
					if (L.dotproduct(N) <= 0.f) continue;
					Fvector Pm; Pm.mad(Pn, L, 0.001f);
					XRB_RAY(C, J.model, Pm, L, 1000.f);
					if (0 == C.r_count()) hemi += E;
				}
				if (J.sun)
				{
					float D = J.sun_to.dotproduct(N);
					if (D > 0.f)
					{
						Fvector Pm; Pm.mad(Pn, J.sun_to, 0.001f);
						XRB_RAY(C, J.model, Pm, J.sun_to, 1000.f);
						if (0 == C.r_count()) sun += D;
					}
				}
			}
			hemi /= float(J.samples);
			sun /= float(J.samples);
			p[15] = u8(iFloor(_min(_max(hemi, 0.f), 1.f) * 255.f + .5f));
			p[27] = J.sun ? u8(iFloor(_min(_max(sun, 0.f), 1.f) * 255.f + .5f)) : p[27];
		}
	}
}

// quality: 1 или 2 (полусфера xrLC), samples: 1..16, sun_to: направление к солнцу (или 0 — не трогать C.a),
// first_buffer: считать только буферы с этого номера (уточнение: новые вершины — в отдельных буферах)
inline xrb_bake_result xrb_bake_hemi(int quality, int samples, const Fvector* sun_to, int first_buffer = 0)
{
	using namespace xrb_bake_detail;
	xrb_bake_result R = { 0, 0, 0.f, 0 };
	CTimer T; T.Start();
	if (!g_pGameLevel) { R.error = "no level"; return R; }
	const CDB::MODEL* model = g_pGameLevel->ObjectSpace.GetStaticModel();
	if (!model) { R.error = "no CForm"; return R; }

	// файл правится на месте кусками: копия 0.5 ГБ в 32-битном процессе рядом с загруженным уровнем не помещается
	string_path fn;
	FS.update_path(fn, "$level$", "level.geom");
	FILE* F = fopen(fn, "r+b");
	if (!F) { R.error = "can't open level.geom"; return R; }

	// чанки верхнего уровня: u32 id, u32 size; fsL_VB = 9
	long pos = 0, vb_pos = -1; u32 vb_size = 0;
	for (;;)
	{
		u32 hdr[2];
		if (fseek(F, pos, SEEK_SET) || fread(hdr, 4, 2, F) != 2) break;
		if ((hdr[0] & 0x7fffffff) == 9) { vb_pos = pos + 8; vb_size = hdr[1]; break; }
		pos += 8 + long(hdr[1]);
	}
	if (vb_pos < 0) { fclose(F); R.error = "no VB chunk"; return R; }

	int nthreads = int(std::thread::hardware_concurrency()); if (nthreads < 1) nthreads = 1; if (nthreads > 32) nthreads = 32;
	const float (*dirs)[3] = quality >= 2 ? xrb_hemi_2 : xrb_hemi_1;
	int ndirs = quality >= 2 ? 91 : 26;
	if (samples < 1) samples = 1; if (samples > 16) samples = 16;

	const u32 BLOCK = 256 * 1024;			// вершин за раз (8 МБ)
	std::vector<u8> buf;
	long p = vb_pos, end = vb_pos + long(vb_size);
	u32 count = 0;
	fseek(F, p, SEEK_SET); fread(&count, 4, 1, F); p += 4;
	for (u32 b = 0; b < count && p < end; ++b)
	{
		elem e[65]; int n = 0;
		fseek(F, p, SEEK_SET);
		for (;;)
		{
			if (fread(&e[n], 8, 1, F) != 1) { fclose(F); R.error = "bad declaration"; return R; }
			p += 8;
			if (e[n].stream == 0xFF) break;			// D3DDECL_END
			if (++n >= 64) { fclose(F); R.error = "bad declaration"; return R; }
		}
		u32 vcount = 0; fread(&vcount, 4, 1, F); p += 4;
		u32 stride = 0;
		for (int i = 0; i < n; ++i)
		{
			static const u32 sz[] = { 4, 8, 12, 16, 4, 4, 4, 8, 4, 4, 8, 4, 8, 4, 4, 4, 8 };	// D3DDECLTYPE_FLOAT1..FLOAT16_4
			u32 s = e[i].offset + (e[i].type < sizeof(sz) / sizeof(sz[0]) ? sz[e[i].type] : 4);
			if (s > stride) stride = s;
		}
		if (is_r1v_vert(e, n) && stride == 32 && int(b) >= first_buffer)
		{
			for (u32 v0 = 0; v0 < vcount; v0 += BLOCK)
			{
				u32 nv = _min(BLOCK, vcount - v0);
				long at = p + long(v0) * 32;
				buf.resize(size_t(nv) * 32);
				fseek(F, at, SEEK_SET);
				if (fread(&buf[0], 32, nv, F) != nv) { fclose(F); R.error = "short read"; return R; }
				std::vector<std::thread> th;
				int per = (int(nv) + nthreads - 1) / nthreads;
				for (int t = 0; t < nthreads; ++t)
				{
					job J = { &buf[0], t * per, _min(int(nv), (t + 1) * per), model, dirs, ndirs, samples, sun_to != 0, Fvector() };
					if (sun_to) J.sun_to = *sun_to; else J.sun_to.set(0, 1, 0);
					J.seed0 = v0;
					if (J.first < J.last) th.push_back(std::thread(run, J));
				}
				for (size_t t = 0; t < th.size(); ++t) th[t].join();
				fseek(F, at, SEEK_SET);
				fwrite(&buf[0], 32, nv, F);
			}
			R.vertices += int(vcount);
			R.buffers++;
		}
		p += long(vcount) * long(stride);
	}
	fclose(F);
	R.seconds = T.GetElapsed_sec();
	return R;
}
