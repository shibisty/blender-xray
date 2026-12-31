// xrb_lc — компилятор света для билдов 2002 года: запекает тени сцены Blender так, как это делал xrLC.
//
// Рендер 2002 года теней статики не считает: их заранее пишет компилятор уровней. Здесь тот же способ
// (xrLC/xrDeflector*.cpp, xrLight.cpp), но свой код: 64 бита, все ядра, BVH вместо RAPID.
//   - крупные грани собираются в развёртки: соседние, с углом до 45° к первой, проекция на плоскость (CDeflector);
//     каждая точка карты освещения — 1, 4 или 9 сдвинутых отсчётов, от каждого луч к каждому источнику (LightPoint);
//     одноцветные развёртки ужимаются (compress_Zero), остальные укладываются на страницы;
//   - мелкие грани и листва освещаются по вершинам (LightVertex);
//   - альфа текстуры ослабляет луч (getLastRP_Scale); итог = рассеянный + (1 - рассеянный) * свет (m_lm_amb_*).
//
// xrb_lc <сцена> <результат> <папка для карт> <начало имени карты>
// Форматы файлов — addon/xray_bridge/lightmaps.py. В stdout: "P <доля>" — ход работы, "I ..." — сведения.
#define NOMINMAX
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <exception>
#include <filesystem>
#include <functional>
#include <mutex>
#include <string>
#include <thread>
#include <unordered_map>
#include <vector>

typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;

struct V3
{
	float x, y, z;
	float operator[](int i) const { return (&x)[i]; }
	float& operator[](int i) { return (&x)[i]; }
};
static V3 operator+(V3 a, V3 b)		{ return { a.x + b.x, a.y + b.y, a.z + b.z }; }
static V3 operator-(V3 a, V3 b)		{ return { a.x - b.x, a.y - b.y, a.z - b.z }; }
static V3 operator*(V3 a, float s)	{ return { a.x * s, a.y * s, a.z * s }; }
static V3 mul(V3 a, V3 b)			{ return { a.x * b.x, a.y * b.y, a.z * b.z }; }
static float dot(V3 a, V3 b)		{ return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 cross(V3 a, V3 b)			{ return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; }
static float len(V3 a)				{ return std::sqrt(dot(a, a)); }
static V3 norm(V3 a)				{ float l = len(a); return l > 1e-20f ? a * (1.f / l) : V3{ 0, 1, 0 }; }
static V3 vmin(V3 a, V3 b)			{ return { std::min(a.x, b.x), std::min(a.y, b.y), std::min(a.z, b.z) }; }
static V3 vmax(V3 a, V3 b)			{ return { std::max(a.x, b.x), std::max(a.y, b.y), std::max(a.z, b.z) }; }

struct Vert		{ V3 p, n; float u, v; };
struct Light	{ u32 type; V3 pos, dir, color; float range, cos_in, cos_out; };		// type: 0 солнце, 1 точка, 2 прожектор
struct Material	{ int w = 0, h = 0; std::vector<u8> alpha; };							// alpha пуста — непрозрачный
struct Part		{ u32 mat; std::vector<Vert> v; std::vector<u32> i; };
struct Params	{ float ppm, edge; u32 jitter, page; V3 ambient; u32 sky; };

static Params					P;
static std::vector<Light>		g_lights;
static std::vector<Material>	g_mats;
static std::vector<Part>		g_parts;
static std::vector<V3>			g_sky;
static unsigned					g_threads = 1;

static void die(const char* what) { printf("E %s\n", what); fflush(stdout); exit(2); }
static void progress(float f) { printf("P %.3f\n", f); fflush(stdout); }

template <class F> static void parallel(size_t n, size_t grain, F f)
{
	std::atomic<size_t> next(0);
	auto work = [&] { for (;;) { size_t a = next.fetch_add(grain); if (a >= n) return; f(a, std::min(n, a + grain)); } };
	std::vector<std::thread> t;
	for (unsigned k = 1; k < g_threads; ++k) t.emplace_back(work);
	work();
	for (auto& x : t) x.join();
}

// --- файлы -------------------------------------------------------------------------------------------

struct Reader
{
	std::vector<u8> d; size_t p = 0;
	void need(size_t n) { if (n > d.size() - p) die("bad scene file"); }
	template <class T> T get() { T t; need(sizeof(T)); memcpy(&t, &d[p], sizeof(T)); p += sizeof(T); return t; }
	template <class T> void get(std::vector<T>& v, size_t n)
	{
		if (n > d.size() / sizeof(T)) die("bad scene file");
		need(n * sizeof(T)); v.resize(n); if (n) memcpy(v.data(), &d[p], n * sizeof(T)); p += n * sizeof(T);
	}
};

static std::filesystem::path u8path(const std::string& s) { return std::filesystem::path(std::u8string(s.begin(), s.end())); }

static bool read_file(const std::filesystem::path& path, std::vector<u8>& d)
{
	FILE* f = _wfopen(path.c_str(), L"rb");
	if (!f) return false;
	_fseeki64(f, 0, SEEK_END); long long n = _ftelli64(f); _fseeki64(f, 0, SEEK_SET);
	d.resize(size_t(n));
	bool ok = n == 0 || fread(d.data(), 1, size_t(n), f) == size_t(n);
	fclose(f);
	return ok;
}

// Альфа из DDS: 32 бита без сжатия (так пишет аддон) и DXT3/DXT5 (текстуры игры); остальное — непрозрачное
static void load_alpha(const std::string& name, Material& M)
{
	std::vector<u8> d;
	if (name.empty() || !read_file(u8path(name), d) || d.size() < 128 || memcmp(d.data(), "DDS ", 4)) return;
	const u32* h = (const u32*)d.data();
	u32 H = h[3], W = h[4], flags = h[20], cc = h[21], bits = h[22];
	if (!W || !H || W > 16384 || H > 16384) return;
	std::vector<u8> a(size_t(W) * H, 255);
	const u8* s = &d[128]; size_t n = d.size() - 128;
	if (!(flags & 4) && bits == 32)
	{
		if (n < a.size() * 4) return;
		for (size_t i = 0; i < a.size(); ++i) a[i] = s[i * 4 + 3];
	}
	else if (cc == '3TXD' || cc == '5TXD')
	{
		u32 bw = (W + 3) / 4, bh = (H + 3) / 4;
		if (n < size_t(bw) * bh * 16) return;
		for (u32 by = 0; by < bh; ++by) for (u32 bx = 0; bx < bw; ++bx)
		{
			const u8* b = s + (size_t(by) * bw + bx) * 16;
			u64 q; memcpy(&q, b, 8);
			for (u32 k = 0; k < 16; ++k)
			{
				int v;
				if (cc == '3TXD') v = int((q >> (k * 4)) & 15) * 17;
				else
				{
					int c = int((q >> (16 + k * 3)) & 7), a0 = b[0], a1 = b[1];
					v = c == 0 ? a0 : c == 1 ? a1 : a0 > a1 ? ((8 - c) * a0 + (c - 1) * a1) / 7 : c == 6 ? 0 : c == 7 ? 255 : ((6 - c) * a0 + (c - 1) * a1) / 5;
				}
				u32 x = bx * 4 + (k & 3), y = by * 4 + (k >> 2);
				if (x < W && y < H) a[size_t(y) * W + x] = u8(v);
			}
		}
	}
	else return;
	size_t holes = 0;
	for (u8 v : a) holes += v < 128;
	if (holes * 500 < a.size()) return;					// меньше 0,2 % дыр — это не прорези
	M.w = int(W); M.h = int(H); M.alpha.swap(a);
}

// --- дерево и лучи -----------------------------------------------------------------------------------

struct Tri		{ V3 p, e1, e2; u32 part, first; };			// first — номер первого индекса грани в части
struct Node		{ V3 lo; u32 a; V3 hi; u32 n; };			// n = 0: дети a и a + 1; иначе грани [a, a + n)
static std::vector<Tri>		g_tris;
static std::vector<Node>	g_nodes;

struct Box
{
	V3 lo{ 1e30f, 1e30f, 1e30f }, hi{ -1e30f, -1e30f, -1e30f };
	void add(V3 p) { lo = vmin(lo, p); hi = vmax(hi, p); }
	void add(const Box& b) { lo = vmin(lo, b.lo); hi = vmax(hi, b.hi); }
	float area() const { V3 d = hi - lo; return d.x < 0 ? 0 : d.x * d.y + d.y * d.z + d.z * d.x; }
};

struct Builder
{
	std::vector<Box> box; std::vector<V3> cen; std::vector<u32> id;
	std::atomic<u32> used{ 1 }; std::atomic<int> spare{ 0 };

	void build(u32 node, u32 a, u32 b)
	{
		Box B, C;
		for (u32 k = a; k < b; ++k) { B.add(box[id[k]]); C.add(cen[id[k]]); }
		Node& N = g_nodes[node]; N.lo = B.lo; N.hi = B.hi; N.a = a; N.n = b - a;
		if (b - a <= 4) return;
		const int BINS = 16;
		float best = 1e30f; int axis = -1, cut = 0;
		V3 ext = C.hi - C.lo;
		for (int x = 0; x < 3; ++x)
		{
			if (ext[x] < 1e-9f) continue;
			Box bb[BINS]; u32 cnt[BINS] = {};
			float k = BINS * .9999f / ext[x];
			for (u32 i = a; i < b; ++i) { int s = int((cen[id[i]][x] - C.lo[x]) * k); bb[s].add(box[id[i]]); ++cnt[s]; }
			float right[BINS]; Box r; u32 rc = 0;
			for (int s = BINS - 1; s > 0; --s) { r.add(bb[s]); rc += cnt[s]; right[s] = r.area() * rc; }
			Box l; u32 lc = 0;
			for (int s = 1; s < BINS; ++s)
			{
				l.add(bb[s - 1]); lc += cnt[s - 1];
				if (!lc || lc == b - a) continue;
				float cost = l.area() * lc + right[s];
				if (cost < best) { best = cost; axis = x; cut = s; }
			}
		}
		u32 m;
		if (axis < 0) m = (a + b) / 2;
		else
		{
			if (b - a <= 8 && best >= B.area() * (b - a)) return;
			float k = BINS * .9999f / ext[axis], o = C.lo[axis];
			m = u32(std::partition(id.begin() + a, id.begin() + b, [&](u32 t) { return int((cen[t][axis] - o) * k) < cut; }) - id.begin());
			if (m == a || m == b) m = (a + b) / 2;
		}
		u32 kid = used.fetch_add(2);
		N.a = kid; N.n = 0;
		if (b - a > 20000 && spare.fetch_sub(1) > 0)
		{
			std::thread t([=, this] { build(kid, a, m); });
			build(kid + 1, m, b);
			t.join();
			spare.fetch_add(1);
		}
		else
		{
			if (b - a > 20000) spare.fetch_add(1);
			build(kid, a, m); build(kid + 1, m, b);
		}
	}
};

static void build_tree()
{
	size_t n = 0;
	for (auto& p : g_parts) n += p.i.size() / 3;
	std::vector<Tri> src; src.reserve(n);
	for (u32 p = 0; p < g_parts.size(); ++p)
		for (u32 i = 0; i + 2 < g_parts[p].i.size(); i += 3)
		{
			const Part& R = g_parts[p];
			V3 a = R.v[R.i[i]].p, b = R.v[R.i[i + 1]].p, c = R.v[R.i[i + 2]].p;
			if (len(cross(b - a, c - a)) > 1e-12f) src.push_back({ a, b - a, c - a, p, i });
		}
	if (src.empty()) return;
	Builder B; n = src.size();
	B.box.resize(n); B.cen.resize(n); B.id.resize(n);
	for (u32 k = 0; k < n; ++k)
	{
		const Tri& T = src[k];
		B.box[k].add(T.p); B.box[k].add(T.p + T.e1); B.box[k].add(T.p + T.e2);
		B.cen[k] = (B.box[k].lo + B.box[k].hi) * .5f; B.id[k] = k;
	}
	g_nodes.resize(n * 2);
	B.spare = int(g_threads) - 1;
	B.build(0, 0, u32(n));
	g_tris.resize(n);
	for (u32 k = 0; k < n; ++k) g_tris[k] = src[B.id[k]];
}

// Доля света, дошедшая по лучу: 0 — непрозрачная грань, альфа ослабляет (как rayTrace + getLastRP_Scale)
static float trace(V3 o, V3 d, float range)
{
	if (g_tris.empty()) return 1.f;
	V3 inv{ 1.f / (std::fabs(d.x) > 1e-12f ? d.x : 1e-12f), 1.f / (std::fabs(d.y) > 1e-12f ? d.y : 1e-12f), 1.f / (std::fabs(d.z) > 1e-12f ? d.z : 1e-12f) };
	auto hit = [&](const Node& N)
	{
		float x0 = (N.lo.x - o.x) * inv.x, x1 = (N.hi.x - o.x) * inv.x;
		float y0 = (N.lo.y - o.y) * inv.y, y1 = (N.hi.y - o.y) * inv.y;
		float z0 = (N.lo.z - o.z) * inv.z, z1 = (N.hi.z - o.z) * inv.z;
		float a = std::max(std::max(std::min(x0, x1), std::min(y0, y1)), std::max(std::min(z0, z1), 0.f));
		float b = std::min(std::min(std::max(x0, x1), std::max(y0, y1)), std::min(std::max(z0, z1), range));
		return a <= b * 1.0000004f;
	};
	float scale = 1.f;
	u32 stack[128]; int sp = 0; stack[sp++] = 0;
	while (sp)
	{
		const Node& N = g_nodes[stack[--sp]];
		if (!hit(N)) continue;
		if (!N.n) { if (sp > 125) return 0.f; stack[sp++] = N.a; stack[sp++] = N.a + 1; continue; }
		for (u32 k = N.a; k < N.a + N.n; ++k)
		{
			const Tri& T = g_tris[k];
			V3 pv = cross(d, T.e2); float det = dot(T.e1, pv);
			if (std::fabs(det) < 1e-14f) continue;
			float id = 1.f / det; V3 tv = o - T.p;
			float u = dot(tv, pv) * id; if (u < 0.f || u > 1.f) continue;
			V3 qv = cross(tv, T.e1);
			float v = dot(d, qv) * id; if (v < 0.f || u + v > 1.f) continue;
			float t = dot(T.e2, qv) * id; if (t <= 0.f || t >= range) continue;
			const Part& R = g_parts[T.part]; const Material& M = g_mats[R.mat];
			if (M.alpha.empty()) return 0.f;
			const Vert &a = R.v[R.i[T.first]], &b = R.v[R.i[T.first + 1]], &c = R.v[R.i[T.first + 2]];
			float w = 1.f - u - v, tu = a.u * w + b.u * u + c.u * v, tw = a.v * w + b.v * u + c.v * v;
			tu -= std::floor(tu); tw -= std::floor(tw);
			int x = std::min(int(tu * M.w), M.w - 1), y = std::min(int(tw * M.h), M.h - 1);
			scale *= 1.f - M.alpha[size_t(y) * M.w + x] / 255.f;
			if (scale < .02f) return 0.f;
		}
	}
	return scale;
}

// как LightPoint; закон ламп — тот же, что у динамического света DirectX 8 в мосту
static V3 light_point(V3 p, V3 n)
{
	V3 c{ 0, 0, 0 }, o = p + n * .01f;
	for (const Light& L : g_lights)
	{
		if (L.type == 0)
		{
			V3 l = L.dir * -1.f; float d = dot(l, n);
			if (d > 0.f) c = c + L.color * (d * trace(o, l, 1e6f));
			continue;
		}
		V3 l = L.pos - p; float r2 = dot(l, l);
		if (r2 > L.range * L.range || r2 < 1e-8f) continue;
		float r = std::sqrt(r2); l = l * (1.f / r);
		float d = dot(l, n); if (d <= 0.f) continue;
		float a = d / (1.f + 8.f * r2 / (L.range * L.range));
		if (L.type == 2)
		{
			float rho = -dot(l, L.dir);
			if (rho <= L.cos_out) continue;
			if (rho < L.cos_in) a *= (rho - L.cos_out) / std::max(L.cos_in - L.cos_out, 1e-6f);
		}
		c = c + L.color * (a * trace(o, l, r));
	}
	return c;
}

static float sky_point(V3 p, V3 n)			// доля открытого неба (0 лучей — рассеянный свет постоянный, как в 2002)
{
	if (g_sky.empty()) return 1.f;
	V3 o = p + n * .01f; float s = 0, w = 0;
	for (V3 d : g_sky)
	{
		float k = dot(d, n);
		if (k <= 0.f) { w += -k * .5f; continue; }		// нижняя полусфера: отражённый свет не считаем
		w += k; s += k * trace(o, d, 1e6f);
	}
	return w > 0.f ? s / w : 1.f;
}

static u32 lumel(V3 c, float sky)
{
	V3 a = P.ambient * (g_sky.empty() ? 1.f : .25f + .75f * sky);		// в глубине тени остаётся четверть
	V3 one{ 1, 1, 1 };
	c = a + mul(vmin(c, one), one - P.ambient);
	auto b = [](float f) { return u32(std::min(std::max(f, 0.f), 1.f) * 255.f + .5f); };
	return 0xff000000u | b(c.x) << 16 | b(c.y) << 8 | b(c.z);
}

// --- развёртки ---------------------------------------------------------------------------------------

struct CTri		{ u32 first; float uv[3][2]; };				// uv — точки карты (без полей)
struct Chart
{
	u32 part; std::vector<CTri> tris;
	int w = 0, h = 0; std::vector<u32> px;					// с полем в точку с каждой стороны
	int page = -1, x = 0, y = 0; bool turn = false, flat = false;
};

static const int PAD = 1;

// слишком длинные рёбра делятся пополам: грань должна влезать на страницу. Общее ребро делится одинаково у обеих граней
static void split_long(Part& R, float limit)
{
	std::vector<u32> out; out.reserve(R.i.size());
	std::vector<u32> todo;
	for (size_t t = 0; t < R.i.size(); t += 3)
	{
		todo.assign({ R.i[t], R.i[t + 1], R.i[t + 2] });
		while (!todo.empty())
		{
			u32 c = todo.back(); todo.pop_back(); u32 b = todo.back(); todo.pop_back(); u32 a = todo.back(); todo.pop_back();
			float ab = len(R.v[a].p - R.v[b].p), bc = len(R.v[b].p - R.v[c].p), ca = len(R.v[c].p - R.v[a].p);
			float m = std::max(ab, std::max(bc, ca));
			if (m <= limit || out.size() > R.i.size() * 4 + 300000) { out.insert(out.end(), { a, b, c }); continue; }
			if (bc == m) { u32 k = a; a = b; b = c; c = k; } else if (ca == m) { u32 k = c; c = b; b = a; a = k; }
			Vert A = R.v[a], B = R.v[b], M;
			M.p = (A.p + B.p) * .5f; M.n = norm(A.n + B.n); M.u = (A.u + B.u) * .5f; M.v = (A.v + B.v) * .5f;
			u32 k = u32(R.v.size()); R.v.push_back(M);
			todo.insert(todo.end(), { a, k, c, k, b, c });
		}
	}
	R.i.swap(out);
}

struct PKey { V3 p; bool operator==(const PKey& o) const { return !memcmp(&p, &o.p, 12); } };
struct PHash { size_t operator()(const PKey& k) const { const u32* i = (const u32*)&k.p; return size_t(i[0] * 73856093u ^ i[1] * 19349663u ^ i[2] * 83492791u); } };

static void make_charts(u32 part, std::vector<Chart>& out, std::vector<u32>& small)
{
	const Part& R = g_parts[part];
	bool leaf = !g_mats[R.mat].alpha.empty();
	std::vector<u32> big;
	std::vector<V3> N; std::vector<float> A;
	for (u32 t = 0; t + 2 < R.i.size(); t += 3)
	{
		V3 a = R.v[R.i[t]].p, b = R.v[R.i[t + 1]].p, c = R.v[R.i[t + 2]].p;
		float e = std::max(len(a - b), std::max(len(b - c), len(c - a)));
		V3 n = cross(b - a, c - a); float s = len(n);
		if (leaf || e <= P.edge || s < 1e-9f) { small.push_back(t); continue; }
		big.push_back(t);
		V3 vn = R.v[R.i[t]].n + R.v[R.i[t + 1]].n + R.v[R.i[t + 2]].n;		// сторона — по нормалям вершин
		N.push_back(n * ((dot(n, vn) < 0.f ? -1.f : 1.f) / s)); A.push_back(s * .5f);
	}
	if (big.empty()) return;
	// соседи по общему ребру: вершины сравниваются по положению
	std::unordered_map<PKey, u32, PHash> ids; ids.reserve(big.size() * 2);
	auto id = [&](u32 v) { V3 p = R.v[v].p + V3{ 0, 0, 0 }; return ids.emplace(PKey{ p }, u32(ids.size())).first->second; };
	std::unordered_map<u64, std::pair<u32, u32>> edges; edges.reserve(big.size() * 2);
	std::vector<u32> vid(big.size() * 3), nb(big.size() * 3, ~0u);
	for (u32 k = 0; k < big.size(); ++k)
	{
		for (int j = 0; j < 3; ++j) vid[k * 3 + j] = id(R.i[big[k] + j]);
		for (int j = 0; j < 3; ++j)
		{
			u32 a = vid[k * 3 + j], b = vid[k * 3 + (j + 1) % 3];
			auto r = edges.emplace(u64(std::min(a, b)) << 32 | std::max(a, b), std::make_pair(k, u32(j)));
			if (r.second) continue;
			auto& o = r.first->second;
			if (o.first == ~0u) continue;
			nb[k * 3 + j] = o.first; nb[o.first * 3 + o.second] = k; o.first = ~0u;
		}
	}
	std::vector<u32> order(big.size());
	for (u32 k = 0; k < order.size(); ++k) order[k] = k;
	std::sort(order.begin(), order.end(), [&](u32 a, u32 b) { return A[a] != A[b] ? A[a] > A[b] : a < b; });
	std::vector<u8> used(big.size(), 0);
	const float limit = float(P.page - 2 * PAD - 2);
	std::vector<u32> q;
	for (u32 seed : order)
	{
		if (used[seed]) continue;
		V3 n = N[seed], ux{ 0, 0, 0 }; float el = 2;
		for (int j = 0; j < 3; ++j)							// ось — по стороне у самого прямого угла: стены ложатся ровно, а не ромбом
		{
			V3 o = R.v[R.i[big[seed] + j]].p, a = R.v[R.i[big[seed] + (j + 1) % 3]].p - o, b = R.v[R.i[big[seed] + (j + 2) % 3]].p - o;
			float c = std::fabs(dot(norm(a), norm(b)));
			if (c < el) { el = c; ux = len(a) > len(b) ? a : b; }
		}
		ux = norm(ux); V3 uy = cross(n, ux);
		float lo[2] = { 1e30f, 1e30f }, hi[2] = { -1e30f, -1e30f };
		Chart C; C.part = part;
		auto place = [&](u32 k)
		{
			CTri T; T.first = big[k];
			float l[2] = { lo[0], lo[1] }, h[2] = { hi[0], hi[1] };
			for (int j = 0; j < 3; ++j)
			{
				V3 p = R.v[R.i[big[k] + j]].p;
				T.uv[j][0] = dot(p, ux) * P.ppm; T.uv[j][1] = dot(p, uy) * P.ppm;
				for (int x = 0; x < 2; ++x) { l[x] = std::min(l[x], T.uv[j][x]); h[x] = std::max(h[x], T.uv[j][x]); }
			}
			if (!C.tris.empty() && (h[0] - l[0] > limit || h[1] - l[1] > limit)) return;
			for (int x = 0; x < 2; ++x) { lo[x] = l[x]; hi[x] = h[x]; }
			C.tris.push_back(T); used[k] = 1; q.push_back(k);
		};
		q.clear(); place(seed);
		for (size_t h = 0; h < q.size(); ++h)
			for (int j = 0; j < 3; ++j)
			{
				u32 k = nb[q[h] * 3 + j];
				if (k != ~0u && !used[k] && dot(N[k], n) > .7071f) place(k);
			}
		float s = std::min(1.f, limit / std::max(std::max(hi[0] - lo[0], hi[1] - lo[1]), 1e-6f));
		for (auto& T : C.tris) for (int j = 0; j < 3; ++j) for (int x = 0; x < 2; ++x) T.uv[j][x] = (T.uv[j][x] - lo[x]) * s;
		C.w = std::max(1, int(std::ceil((hi[0] - lo[0]) * s))) + 2 * PAD;
		C.h = std::max(1, int(std::ceil((hi[1] - lo[1]) * s))) + 2 * PAD;
		out.push_back(std::move(C));
	}
}

// Ближайшая к точке точка треугольника на карте -> барицентрические координаты; возвращает квадрат расстояния
static float closest(const float uv[3][2], float x, float y, float b[3])
{
	float x0 = uv[0][0], y0 = uv[0][1], x1 = uv[1][0] - x0, y1 = uv[1][1] - y0, x2 = uv[2][0] - x0, y2 = uv[2][1] - y0;
	float det = x1 * y2 - x2 * y1, px = x - x0, py = y - y0;
	if (std::fabs(det) > 1e-12f)
	{
		b[1] = (px * y2 - x2 * py) / det; b[2] = (x1 * py - px * y1) / det; b[0] = 1.f - b[1] - b[2];
		if (b[0] >= 0.f && b[1] >= 0.f && b[2] >= 0.f) return 0.f;
	}
	float best = 1e30f;
	for (int j = 0; j < 3; ++j)
	{
		int k = (j + 1) % 3;
		float ex = uv[k][0] - uv[j][0], ey = uv[k][1] - uv[j][1], l = ex * ex + ey * ey;
		float t = l > 1e-12f ? std::min(1.f, std::max(0.f, ((x - uv[j][0]) * ex + (y - uv[j][1]) * ey) / l)) : 0.f;
		float dx = uv[j][0] + ex * t - x, dy = uv[j][1] + ey * t - y, d = dx * dx + dy * dy;
		if (d < best) { best = d; b[0] = b[1] = b[2] = 0.f; b[j] = 1.f - t; b[k] = t; }
	}
	return best;
}

static void light_chart(Chart& C)
{
	static const float J1[1][2] = { { 0, 0 } }, J4[4][2] = { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } };
	static const float J9[9][2] = { { -1, -1 }, { 0, -1 }, { 1, -1 }, { -1, 0 }, { 0, 0 }, { 1, 0 }, { -1, 1 }, { 0, 1 }, { 1, 1 } };
	const float (*J)[2] = P.jitter == 1 ? J1 : P.jitter == 9 ? J9 : J4;
	const float js = P.jitter == 9 ? .33f : .25f;
	const Part& R = g_parts[C.part];
	struct Texel { V3 c{ 0, 0, 0 }; V3 p{ 0, 0, 0 }, n{ 0, 0, 0 }; float d = 1e30f; int count = 0; };
	std::vector<Texel> t(size_t(C.w) * C.h);
	auto at = [&](const CTri& T, const float b[3], V3& p, V3& n)
	{
		const Vert &A = R.v[R.i[T.first]], &B = R.v[R.i[T.first + 1]], &D = R.v[R.i[T.first + 2]];
		p = A.p * b[0] + B.p * b[1] + D.p * b[2]; n = norm(A.n * b[0] + B.n * b[1] + D.n * b[2]);
	};
	// 1 — точка грани и свет в середине каждой точки карты; 2 — сдвинутые отсчёты там, где рядом свет другой (край тени)
	std::vector<V3> mid(t.size(), V3{ 0, 0, 0 }); std::vector<u8> edge(t.size(), 0);
	for (int pass = 0; pass < (P.jitter == 1 ? 1 : 2); ++pass)
	{
	if (pass) for (int y = 0; y < C.h; ++y) for (int x = 0; x < C.w; ++x)
	{
		size_t i = size_t(y) * C.w + x;
		if (t[i].d > 1e29f) continue;
		for (int k = 0; k < 9 && !edge[i]; ++k)
		{
			int a = x + k % 3 - 1, b = y + k / 3 - 1;
			if (a < 0 || b < 0 || a >= C.w || b >= C.h) continue;
			size_t o = size_t(b) * C.w + a;
			if (t[o].d > 1e29f) continue;
			V3 d = mid[i] - mid[o];
			edge[i] = std::max(std::fabs(d.x), std::max(std::fabs(d.y), std::fabs(d.z))) > .03f;
		}
	}
	for (const CTri& T : C.tris)
	{
		float lo[2], hi[2];
		for (int x = 0; x < 2; ++x) { lo[x] = std::min(T.uv[0][x], std::min(T.uv[1][x], T.uv[2][x])); hi[x] = std::max(T.uv[0][x], std::max(T.uv[1][x], T.uv[2][x])); }
		int x0 = std::max(0, int(std::floor(lo[0])) + PAD - 1), x1 = std::min(C.w - 1, int(std::floor(hi[0])) + PAD + 1);
		int y0 = std::max(0, int(std::floor(lo[1])) + PAD - 1), y1 = std::min(C.h - 1, int(std::floor(hi[1])) + PAD + 1);
		for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x)
		{
			Texel& X = t[size_t(y) * C.w + x];
			if (pass && !edge[size_t(y) * C.w + x]) continue;
			float cx = x - PAD + .5f, cy = y - PAD + .5f, b[3];
			float d = closest(T.uv, cx, cy, b);
			if (d > 2.3f) continue;
			if (!pass) { if (d < X.d) { X.d = d; at(T, b, X.p, X.n); } continue; }
			if (d > .5f) continue;
			for (u32 k = 0; k < P.jitter; ++k)
			{
				if (closest(T.uv, cx + J[k][0] * js, cy + J[k][1] * js, b) > 0.f) continue;
				V3 p, n; at(T, b, p, n);
				X.c = X.c + light_point(p, n); ++X.count;
			}
		}
	}
	if (!pass) for (size_t i = 0; i < t.size(); ++i) if (t[i].d < 1e29f) mid[i] = light_point(t[i].p, t[i].n);
	}
	C.px.assign(t.size(), 0);
	for (size_t i = 0; i < t.size(); ++i)
	{
		Texel& X = t[i];
		if (X.d > 1e29f) continue;
		// точка вне граней, но рядом: свет ближайшего места грани (в xrLC — ApplyBorders)
		V3 c = X.count ? X.c * (1.f / X.count) : mid[i];
		C.px[i] = lumel(c, sky_point(X.p, X.n));
	}
	// compress_Zero: ровная развёртка — одна точка
	u64 s[3] = {}, n = 0; int mn[3] = { 255, 255, 255 }, mx[3] = {};
	for (u32 c : C.px) if (c)
	{
		++n;
		for (int k = 0; k < 3; ++k) { int v = c >> (k * 8) & 255; s[k] += v; mn[k] = std::min(mn[k], v); mx[k] = std::max(mx[k], v); }
	}
	if (n && std::max(mx[0] - mn[0], std::max(mx[1] - mn[1], mx[2] - mn[2])) <= 6 && C.w * C.h > 9)
	{
		u32 c = 0xff000000u;
		for (int k = 0; k < 3; ++k) c |= u32((s[k] + n / 2) / n) << (k * 8);
		C.flat = true; C.w = C.h = 3; C.px.assign(9, c);
	}
}

// --- страницы ----------------------------------------------------------------------------------------

struct Page
{
	struct Seg { int x, y, w; };
	std::vector<Seg> sky; u32 size;
	explicit Page(u32 s) : sky{ { 0, 0, int(s) } }, size(s) {}
	bool fit(int w, int h, int& bx, int& by) const
	{
		int best = 1 << 30; bx = -1;
		for (size_t i = 0; i < sky.size(); ++i)
		{
			int x = sky[i].x, y = 0, left = w;
			if (x + w > int(size)) break;
			for (size_t k = i; left > 0; ++k) { y = std::max(y, sky[k].y); left -= sky[k].w; }
			if (y + h <= int(size) && y < best) { best = y; bx = x; by = y; }
		}
		return bx >= 0;
	}
	void put(int x, int y, int w, int h)
	{
		std::vector<Seg> r;
		for (const Seg& s : sky)
		{
			if (s.x + s.w <= x || s.x >= x + w) { r.push_back(s); continue; }
			if (s.x < x) r.push_back({ s.x, s.y, x - s.x });
			if (s.x + s.w > x + w) r.push_back({ x + w, s.y, s.x + s.w - x - w });
		}
		r.push_back({ x, y + h, w });
		std::sort(r.begin(), r.end(), [](const Seg& a, const Seg& b) { return a.x < b.x; });
		sky.clear();
		for (const Seg& s : r) if (!sky.empty() && sky.back().y == s.y) sky.back().w += s.w; else sky.push_back(s);
	}
};

static u32 pack(std::vector<Chart>& C)
{
	std::vector<u32> order(C.size());
	for (u32 k = 0; k < order.size(); ++k) order[k] = k;
	// по частям, чтобы часть не расползалась по страницам; внутри части — сначала высокие
	for (auto& c : C) if (c.h > c.w)
	{
		std::vector<u32> px(c.px.size());
		for (int y = 0; y < c.h; ++y) for (int x = 0; x < c.w; ++x) px[size_t(x) * c.h + y] = c.px[size_t(y) * c.w + x];
		c.px.swap(px); std::swap(c.w, c.h); c.turn = true;
	}
	std::sort(order.begin(), order.end(), [&](u32 a, u32 b)
	{
		if (C[a].part != C[b].part) return C[a].part < C[b].part;
		if (C[a].h != C[b].h) return C[a].h > C[b].h;
		return C[a].w != C[b].w ? C[a].w > C[b].w : a < b;
	});
	std::vector<Page> pages;
	for (u32 k : order)
	{
		Chart& c = C[k]; int x, y;
		for (size_t p = pages.size() > 3 ? pages.size() - 3 : 0; p < pages.size() && c.page < 0; ++p)
			if (pages[p].fit(c.w, c.h, x, y)) { pages[p].put(x, y, c.w, c.h); c.page = int(p); c.x = x; c.y = y; }
		if (c.page >= 0) continue;
		pages.emplace_back(P.page);
		if (!pages.back().fit(c.w, c.h, x, y)) die("chart does not fit a page");
		pages.back().put(x, y, c.w, c.h); c.page = int(pages.size()) - 1; c.x = x; c.y = y;
	}
	return u32(pages.size());
}

// DXT1: концы — крайние точки вдоль диагонали рамки цветов
static void dxt1(const u32* px, u32 size, u32 bx, u32 by, u8* out)
{
	int c[16][3], lo[3] = { 255, 255, 255 }, hi[3] = {};
	for (int k = 0; k < 16; ++k)
	{
		u32 v = px[size_t(by * 4 + (k >> 2)) * size + bx * 4 + (k & 3)];
		for (int j = 0; j < 3; ++j) { c[k][j] = v >> (16 - j * 8) & 255; lo[j] = std::min(lo[j], c[k][j]); hi[j] = std::max(hi[j], c[k][j]); }
	}
	auto q = [](const int* v) { return u16(((v[0] * 31 + 127) / 255) << 11 | ((v[1] * 63 + 127) / 255) << 5 | ((v[2] * 31 + 127) / 255)); };
	u16 a = q(hi), b = q(lo);
	if (a < b) std::swap(a, b);
	u32 idx = 0;
	if (a != b)
	{
		int e[4][3];
		for (int j = 0; j < 2; ++j) { u16 v = j ? b : a; e[j][0] = (v >> 11) * 255 / 31; e[j][1] = (v >> 5 & 63) * 255 / 63; e[j][2] = (v & 31) * 255 / 31; }
		for (int j = 0; j < 3; ++j) { e[2][j] = (2 * e[0][j] + e[1][j]) / 3; e[3][j] = (e[0][j] + 2 * e[1][j]) / 3; }
		for (int k = 0; k < 16; ++k)
		{
			int best = 1 << 30, w = 0;
			for (int j = 0; j < 4; ++j) { int d = 0; for (int x = 0; x < 3; ++x) { int g = c[k][x] - e[j][x]; d += g * g; } if (d < best) { best = d; w = j; } }
			idx |= u32(w) << (k * 2);
		}
	}
	memcpy(out, &a, 2); memcpy(out + 2, &b, 2); memcpy(out + 4, &idx, 4);
}

static void save_page(const std::filesystem::path& path, const std::vector<u32>& px)
{
	u32 n = P.page, h[32] = {}; std::vector<u8> d(size_t(n / 4) * (n / 4) * 8);
	for (u32 y = 0; y < n / 4; ++y) for (u32 x = 0; x < n / 4; ++x) dxt1(px.data(), n, x, y, &d[(size_t(y) * (n / 4) + x) * 8]);
	memcpy(h, "DDS ", 4); h[1] = 124; h[2] = 0x81007; h[3] = h[4] = n; h[5] = u32(d.size()); h[7] = 1;
	h[19] = 32; h[20] = 4; memcpy(&h[21], "DXT1", 4); h[27] = 0x1000;
	FILE* f = _wfopen(path.c_str(), L"wb");
	if (!f || fwrite(h, 1, 128, f) != 128 || fwrite(d.data(), 1, d.size(), f) != d.size()) die("cannot write a lightmap");
	fclose(f);
}

// --- результат ---------------------------------------------------------------------------------------

struct Out
{
	std::vector<u8> d; u32 count = 0;
	void raw(const void* p, size_t n) { const u8* b = (const u8*)p; d.insert(d.end(), b, b + n); }
	// куски до 65535 вершин: ключ — (вершина части, развёртка)
	template <class Key, class Emit> void mesh(u32 part, int page, u32 stride, const std::vector<Key>& corners, Emit emit)
	{
		for (size_t s = 0; s < corners.size();)
		{
			std::unordered_map<u64, u16> map; std::vector<u8> v; std::vector<u16> i;
			for (; s < corners.size() && map.size() + 3 <= 65535; s += 3)
				for (int j = 0; j < 3; ++j)
				{
					const Key& k = corners[s + j];
					auto r = map.emplace(k.key(), u16(map.size()));
					if (r.second) { size_t o = v.size(); v.resize(o + stride); emit(k, &v[o]); }
					i.push_back(r.first->second);
				}
			u32 h[4] = { part, u32(page), u32(map.size()), u32(i.size()) };
			raw(h, 16); raw(v.data(), v.size()); raw(i.data(), i.size() * 2);
			++count;
		}
	}
};
struct VKey { u32 v; u64 key() const { return v; } };
struct LKey { u32 v, chart; float u, w; u64 key() const { return u64(chart) << 32 | v; } };

static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

int wmain(int argc, wchar_t** argv)
{
	if (argc != 5) die("usage: xrb_lc <scene> <result> <lightmap folder> <lightmap name prefix>");
	double t0 = now();
	// без этого нехватка памяти в любом потоке — молчаливый выход с кодом 0xC0000409
	std::set_terminate([] {
		// не exit(): остальные потоки ещё работают
		auto say = [](const char* what) { printf("E %s\n", what); fflush(stdout); std::_Exit(2); };
		try { if (std::exception_ptr e = std::current_exception()) std::rethrow_exception(e); }
		catch (const std::bad_alloc&) { say("not enough memory"); }
		catch (const std::exception& e) { say(e.what()); }
		catch (...) {}
		say("internal error");
	});
	Reader F;
	if (!read_file(argv[1], F.d)) die("cannot read the scene file");
	if (F.get<u32>() != 0x434c5258 || F.get<u32>() != 1) die("not a scene file of this version");
	P = F.get<Params>();
	if (!(P.ppm > 0.f) || P.page < 64 || P.page > 4096 || (P.page & 3) || (P.jitter != 1 && P.jitter != 4 && P.jitter != 9)) die("bad parameters");
	g_threads = std::max(1u, std::thread::hardware_concurrency());
	F.get(g_lights, F.get<u32>());
	g_mats.resize(std::min<size_t>(F.get<u32>(), F.d.size()));
	std::vector<std::string> names;
	for (size_t k = 0; k < g_mats.size(); ++k) { std::vector<char> s; F.get(s, F.get<u32>()); names.emplace_back(s.begin(), s.end()); }
	parallel(g_mats.size(), 1, [&](size_t a, size_t b) { for (; a < b; ++a) load_alpha(names[a], g_mats[a]); });
	g_parts.resize(std::min<size_t>(F.get<u32>(), F.d.size()));
	for (auto& R : g_parts)
	{
		R.mat = F.get<u32>(); u32 nv = F.get<u32>(), ni = F.get<u32>();
		F.get(R.v, nv); F.get(R.i, ni);
		if (R.mat >= g_mats.size() || ni % 3) die("bad scene file");
		for (u32 i : R.i) if (i >= nv) die("bad scene file");
	}
	F.d.clear(); F.d.shrink_to_fit();
	for (u32 k = 0; k < P.sky; ++k)							// равномерно по верхней полусфере (спираль Фибоначчи)
	{
		float y = (k + .5f) / P.sky, r = std::sqrt(1.f - y * y), a = k * 2.39996323f;
		g_sky.push_back({ r * std::cos(a), y, r * std::sin(a) });
	}
	float limit = float(P.page - 2 * PAD - 2) / P.ppm * .7f;
	parallel(g_parts.size(), 1, [&](size_t a, size_t b) { for (; a < b; ++a) split_long(g_parts[a], limit); });
	double t1 = now();
	build_tree();
	double t2 = now(); progress(.1f);

	std::vector<std::vector<Chart>> per(g_parts.size()); std::vector<std::vector<u32>> small(g_parts.size());
	parallel(g_parts.size(), 1, [&](size_t a, size_t b) { for (; a < b; ++a) make_charts(u32(a), per[a], small[a]); });
	std::vector<Chart> charts;
	for (auto& c : per) for (auto& x : c) charts.push_back(std::move(x));
	per.clear();
	u64 texels = 0; for (auto& c : charts) texels += u64(c.w) * c.h;
	double t3 = now(); progress(.15f);
	printf("I %zu triangles, %zu charts, %.1f M lumels\n", g_tris.size(), charts.size(), texels / 1e6); fflush(stdout);

	std::vector<u32> big(charts.size());					// сначала крупные: последним ядрам — мелочь
	for (u32 k = 0; k < big.size(); ++k) big[k] = k;
	std::sort(big.begin(), big.end(), [&](u32 a, u32 b) { return charts[a].w * charts[a].h > charts[b].w * charts[b].h; });
	std::atomic<u64> done(0); std::mutex mx; float last = 0;
	parallel(big.size(), 1, [&](size_t a, size_t b)
	{
		for (; a < b; ++a)
		{
			Chart& c = charts[big[a]]; u64 n = u64(c.w) * c.h;
			light_chart(c);
			float f = float(done += n) / float(texels);
			if (mx.try_lock()) { if (f - last > .02f) { last = f; progress(.15f + f * .65f); } mx.unlock(); }
		}
	});
	double t4 = now();

	std::vector<std::vector<u32>> colors(g_parts.size());
	std::vector<std::pair<u32, u32>> jobs;
	for (u32 p = 0; p < g_parts.size(); ++p)
	{
		colors[p].assign(g_parts[p].v.size(), 0);
		for (u32 t : small[p]) for (int j = 0; j < 3; ++j) colors[p][g_parts[p].i[t + j]] = 1;
		for (u32 v = 0; v < colors[p].size(); ++v) if (colors[p][v]) jobs.emplace_back(p, v);
	}
	parallel(jobs.size(), 512, [&](size_t a, size_t b)
	{
		for (; a < b; ++a)
		{
			const Vert& v = g_parts[jobs[a].first].v[jobs[a].second];
			colors[jobs[a].first][jobs[a].second] = lumel(light_point(v.p, v.n), sky_point(v.p, v.n));
		}
	});
	double t5 = now(); progress(.9f);

	u32 npages = pack(charts);
	std::vector<std::vector<u32>> pages(npages, std::vector<u32>(size_t(P.page) * P.page, 0xff000000u));
	for (auto& c : charts) for (int y = 0; y < c.h; ++y) memcpy(&pages[c.page][size_t(c.y + y) * P.page + c.x], &c.px[size_t(y) * c.w], c.w * 4);
	std::filesystem::path dir(argv[3]); std::error_code ec; std::filesystem::create_directories(dir, ec);
	parallel(npages, 1, [&](size_t a, size_t b) { for (; a < b; ++a) save_page(dir / (std::wstring(argv[4]) + std::to_wstring(a) + L".dds"), pages[a]); });

	Out O; u32 head[4] = { 0x524c5258, 1, npages, 0 }; O.raw(head, 16);
	std::vector<std::vector<u32>> by(g_parts.size());
	for (u32 k = 0; k < charts.size(); ++k) by[charts[k].part].push_back(k);
	for (u32 p = 0; p < g_parts.size(); ++p)
	{
		const Part& R = g_parts[p];
		std::vector<VKey> vk;
		for (u32 t : small[p]) for (int j = 0; j < 3; ++j) vk.push_back({ R.i[t + j] });
		O.mesh(p, g_mats[R.mat].alpha.empty() ? -1 : -2, 24, vk, [&](const VKey& k, u8* o) { const Vert& v = R.v[k.v]; memcpy(o, &v.p, 12); memcpy(o + 12, &colors[p][k.v], 4); memcpy(o + 16, &v.u, 8); });
		std::stable_sort(by[p].begin(), by[p].end(), [&](u32 a, u32 b) { return charts[a].page < charts[b].page; });
		for (size_t s = 0; s < by[p].size();)
		{
			int page = charts[by[p][s]].page; std::vector<LKey> lk;
			for (; s < by[p].size() && charts[by[p][s]].page == page; ++s)
			{
				const Chart& c = charts[by[p][s]];
				for (const CTri& T : c.tris) for (int j = 0; j < 3; ++j)
				{
					float u = c.flat ? 1.5f : T.uv[j][0] + PAD, w = c.flat ? 1.5f : T.uv[j][1] + PAD;
					if (c.turn) std::swap(u, w);
					lk.push_back({ R.i[T.first + j], by[p][s], (c.x + u) / P.page, (c.y + w) / P.page });
				}
			}
			O.mesh(p, page, 28, lk, [&](const LKey& k, u8* o) { const Vert& v = R.v[k.v]; memcpy(o, &v.p, 12); memcpy(o + 12, &v.u, 8); memcpy(o + 20, &k.u, 8); });
		}
	}
	memcpy(&O.d[12], &O.count, 4);
	FILE* f = _wfopen(argv[2], L"wb");
	if (!f || fwrite(O.d.data(), 1, O.d.size(), f) != O.d.size()) die("cannot write the result");
	fclose(f);
	progress(1.f);
	printf("I %u lightmaps, %u meshes, %zu lit vertices; read %.1f, tree %.1f, charts %.1f, lightmaps %.1f, vertices %.1f, save %.1f, all %.1f s\n",
		npages, O.count, jobs.size(), t1 - t0, t2 - t1, t3 - t2, t4 - t3, t5 - t4, now() - t5, now() - t0);
	return 0;
}
