# X-Ray Bridge: the X-Ray renderer museum in Blender

*[Русская версия](README.ru.md)*

Blender sends its scene (camera, meshes, materials, lights) to an external process that runs the **original**
X-Ray engine (S.T.A.L.K.E.R.) and shows the frame rendered by the game's real renderer, in the viewport and on
**Render → Render Image (F12)**. Each engine version is its own host; renderer code is never modified.

![The same Bistro corner, F12 render by the original R2 of Call of Pripyat with hemi baked into the vertices like xrLC](doc/images/bistro_cop16_r2_hemi.jpg)

*The same corner on F12, Call of Pripyat 1.6 R2: the meshes are static level geometry with hemi (sky occlusion) and sun visibility baked into the vertices by the host, xrLC style ("Baked HEMI").*

Full Blender window with the X-Ray panel (Render properties): [doc/images/bistro_r2_blender.jpg](doc/images/bistro_r2_blender.jpg).

Protocol: [doc/protocol.md](doc/protocol.md).

| Exhibit | Renderers | Host | Status |
|---|---|---|---|
| X-Ray 1.0, Shadow of Chernobyl (GSC 1.0007rc1, VS2022+ build) | R1, R2a, R2 (DX9) | `hosts/soc-1.0` ([notes](doc/soc-1.0.md)) | **works**: viewport and F12 on R2; R1 not checked yet |
| Clear Sky 1.5 (`OpenXRay/xray-15` @ `1d76182`, VS2022+ build) | R1, R2a, R2, R2.5, R3 (DX10) | `hosts/cs-1.5` ([notes](doc/cs-1.5.md)) | **works**: viewport and F12 on R2, R3 |
| Call of Pripyat 1.6.02 (`OpenXRay/xray-16` @ `8030188`: leaked sources + OpenXRay VS2013 migration; shaders @ `0d00ac8`) | R1, R2a, R2, R2.5, R3, R4 (DX11) | `hosts/cop-1.6` ([notes](doc/cop-1.6.md)) | **works** on R2: viewport, F12, baked HEMI; R4 not confirmed yet; F12 on R1 returns a gray frame |
| OpenXRay (`OpenXRay/xray-16` `dev` @ `e973013`, x64) | R2a, R2, R2.5, R3, R4 (DX11), OpenGL | `hosts/openxray` ([notes](doc/openxray.md)) | **works**: R4 and OpenGL (`build.bat -Exhibit openxray`, after cop-1.6) |
| Lost Alpha 2014 engine (`LVutner/LostAlpha_Engine` @ `950d413`) | R1, R2a, R2, R3 (DX10) | `hosts/lost-alpha` ([notes](doc/lost-alpha.md)) | **works**: F12 in Blender 5.1 on R1, R2a, R2 with Lost Alpha 1.3000 resources (`build.bat -Exhibit lost-alpha -LaGame <game>`); R3 renders black (inf/NaN in LA's own R3 sun pass), viewport not checked |
| Lost Alpha DC engine (`xrLil-Batya/lost-alpha-dc-sources-master` @ `fbb61af`, upload of the Developer's Cut sources) | R1, R2a, R2 (DX9), R3 (DX10), R4 (DX11) | `hosts/lost-alpha-dc` ([notes](doc/lost-alpha-dc.md)) | **works**: F12 in Blender 5.1 on R1, R2a, R2 with DC 1.4007 resources (`build.bat -Exhibit lost-alpha-dc -LadcGame <game>`); R3 and R4 render black with the sun (inf/NaN in DC's own sun pass, as LA's R3), viewport not checked |
| Oblivion Lost Remake engine (`OLR-xray/OLR-3.0` @ `2905fbd`, «stable release 25.01.2016»: the OLR 2.5 engine rebuilt from sources; 2.5 itself shipped SoC 1.0006 binaries with asm patches, no sources) | R1, R2a, R2 (DX9) | `hosts/olr-3.0` ([notes](doc/olr-3.0.md)) | **works**: F12 in Blender 5.1 on R1, R2a, R2 with OLR 2.5 resources (`build.bat -Exhibit olr-3.0 -OlrGame <OLR 2.5>`); no sky yet, viewport not checked |
| OGSR Engine (`OGSR/OGSR-Engine` `main` @ `68fbac8`, tag `3.612_SoC`, x64; the engine of the release `OGSR_Engine_SHOC_EDITION_x64_3.613`) | R4 (DX11) | `hosts/ogsr` ([notes](doc/ogsr.md)) | **works**: F12 in Blender 5.1 on R4 with Shadow of Chernobyl 1.0006 resources + the tree's `Game/Resources_SoC_1.0006` (`build.bat -Exhibit ogsr-soc [-Game <SoC>]`); viewport not checked |
| OGSR Engine, Call of Pripyat edition (`OGSR/OGSR-Engine` `main_cop_cs` @ `e5c1798`, tag `3.616_CoP`, x64; the engine of the release `OGSR_Engine_COP_EDITION_x64_3.615`) | R4 (DX11) | `hosts/ogsr` ([notes](doc/ogsr.md)) | **works**: F12 in Blender 5.1 on R4 with Call of Pripyat 1.6.02 resources + the tree's `Game/Resources_CoP_1.6.02` (`build.bat -Exhibit ogsr-cop [-CopGame <CoP>]`); viewport not checked |
| X-Ray Monolith, the S.T.A.L.K.E.R. Anomaly 1.5.3 engine (`themrdemonized/xray-monolith` `master` @ `028ccf5`, the Anomaly 1.5.3 source drop, x64; one exe per renderer) | R1, R2 (DX9), R3 (DX10), R4 (DX11) | `hosts/monolith` ([notes](doc/monolith.md)) | **works**: F12 in Blender 5.1 on R4 (`AnomalyDX11.exe`) with Anomaly 1.5.3 resources (`build.bat -Exhibit monolith -AnomalyGame <Anomaly>`); R1–R3 exes not built yet, viewport not checked |
| funnystalker, RendererNG with **path tracing** (`shibisty/funnystalker` `mm` @ `1da6d33`: xray-1.7 on Diligent Engine, x64) | NG: path tracing (DX12, DXR 1.1) | `hosts/funnystalker` ([notes](doc/funnystalker.md)) | **works**: F12 in Blender 5.1 with Call of Pripyat resources — meshes, textures, metal, glass, transparency, sun, point, spot and area lights (`build.bat -Exhibit funnystalker -CopGame <CoP>`); viewport frames checked through the add-on session, not in the Blender window |
| IX-Ray 1.6 (`ixray-team/ixray-1.6-stcop` @ `r1.3.5`, x64; the engine of the ModDB release `ixray-1.6-r1.3.5-engine-x64-game-cop`) | R1, R2 (DX9), R4 (DX11) | `hosts/ixray-1.6` ([notes](doc/ixray-1.6.md)) | **works**: F12 in Blender 5.1 on R1, R2, R4 with Call of Pripyat resources (`build.bat -Exhibit ixray-1.6 [-CopGame <CoP>]`, CMake + NuGet); viewport not checked |
| X-Ray 2.0, S.T.A.L.K.E.R. 2 (2011, cancelled) — engine sources `tsnest/xray-2-2011` @ `1795aa3` (full leaked tree; also `bazik210/xray_2` `loxotron` @ `053030f`, CMake restoration, and `tyabus/xray-2.0`, build 661); shaders from the Dec 7, 2011 prototype build (`xr2-dsgn/resources/sources/shaders`) | DX11 Light Pre-Pass (`render/core/dx11`) | `hosts/xray-2.0` ([notes](doc/xray-2.0.md)) | **works**: F12 in Blender 5.1 — textured meshes, sun with shadows, point and spot lights (`build.bat -Exhibit xray-2.0 -Xr2Archive <prototype .7z>`, built from sources; resources from the Dec 7, 2011 prototype); viewport not checked yet |
| X-Ray 1.0 development builds 1096–2945 (2002–2007, DX8 → DX9) | R1 (DX8/DX9), R2 | `build-<N>` | planned, [by build](#x-ray-10-development-builds-planned) |

## X-Ray 1.0 development builds (planned)

Sources: the fork [`shibisty/xray-vss-archive`](https://github.com/shibisty/xray-vss-archive) of
[`ixray-team/xray-vss-archive`](https://github.com/ixray-team/xray-vss-archive) (formerly `ugozapad/gitxray`):
the GSC Visual SourceSafe history from 15.01.2002 to 06.2007 converted to git, 83 869 per-file commits that came
without messages or build labels. In the fork every commit gets a message describing its diff (English and
Russian), and every build below is a tag `build-<N>` whose text describes what appeared since the previous build;
the untouched history is kept in branch `original/default`, the method and tools in branch
[`museum-notes`](https://github.com/shibisty/xray-vss-archive/tree/museum-notes). The work goes build by build; the column
"Commits described" shows the segments done (✅) and the size of those still planned (— / N); all checkpoints
are already checked against the binaries where binaries exist. After build 2947 the archive has 109 more
VSS check-ins (until 28.06.2007): 72 went into patch 1.0001, 10 of the next 14 into patch 1.0003 (its `.bdd` diffs
are bsdiff 4.0 and were applied without running the patch), and 23 belong to no known build.
Each build is a binary build from a collection of leaked builds. Its tag points to the **last archive commit
before the build's binaries were linked** (PE time stamp, UTC); for the described segments this is checked
against the binaries (time stamps, `engine.log`, string literals present in the exe/dll), for the others it is
still the last commit of the xrCore build date.
One build = one exhibit `build-<N>` (sources are taken at that tag), same bridge protocol.

What the archive shows:
- **DX8** until 21.02.2003, when `xr_3da/stdafx.h` switches from `d3d8.h` to `d3d9.h`; build 1465 (05.03.2003)
  is the first DirectX 9 build and the first with `xrCore.dll`;
- the renderer lives **inside the exe** (`FStaticRender`) until spring 2003: `xrRender_R1` is split out on
  27.03.2003 and `xrRender_R2` (the deferred renderer, prototyped since December 2002 in `TestBed/xray2render`)
  is created on 01.04.2003 and chosen with `-r2`; build 1469 (09.05.2003) is the first with both DLLs;
- builds 749, 756, 788 (2001) predate the archive (no sources); 3120 (19.08.2007) and later are after it.

| Build | xrCore build date | Tag in `shibisty/xray-vss-archive` | Renderer | Commits described | Status |
|---|---|---|---|---|---|
| 1097 | 2002-02-02 | [`build-1097`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1097) | R1 inside the exe (DX8) | ✅ 739 | `hosts/build-dev` ([notes](doc/build-1097.md)) |
| 1098 | 2002-02-03 | [`build-1098`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1098) | R1 inside the exe (DX8) | ✅ 37 | `hosts/build-dev` ([notes](doc/build-1098.md)) |
| 1114 | 2002-05-19 | [`build-1114`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1114) | R1 inside the exe (DX8) | ✅ 2530 | `hosts/build-dev` ([notes](doc/build-1114.md)) |
| 1096 ¹ | 2002-06-01 | [`build-1096`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1096) | R1 inside the exe (DX8) | ✅ 311 | `hosts/build-dev` ([notes](doc/build-1096.md)) |
| 1154 | 2002-08-28 | [`build-1154`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1154) | R1 inside the exe (DX8) | ✅ 2106 | `hosts/build-dev` ([notes](doc/build-1154.md)) |
| 1230 | 2002-11-12 | [`build-1230`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1230) | R1 inside the exe (DX8) | ✅ 1800 | `hosts/build-dev` ([notes](doc/build-1230.md)) |
| 1233 ² | 2002-11-15 | [`build-1233`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1233) | R1 inside the exe (DX8) | ✅ 134 | `hosts/build-dev` ([notes](doc/build-1233.md)) |
| 1254 | 2002-12-06 | [`build-1254`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1254) | R1 inside the exe (DX8) | ✅ 946 | `hosts/build-dev` ([notes](doc/build-1254.md)) |
| 1265 ² | 2002-12-17 | [`build-1265`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1265) | R1 inside the exe (DX8) | ✅ 327 | `hosts/build-dev` ([notes](doc/build-1265.md)) |
| 1465 | 2003-03-05 | [`build-1465`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1465) | R1 inside the exe (**DX9**, first), `xrCore.dll` | ✅ 2974 | `hosts/build-dev` ([notes](doc/build-1465.md)) |
| 1469 ² | 2003-05-09 | [`build-1469`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1469) | R1, R2 as DLLs (DX9) | ✅ 2616 | `hosts/build-dev`, R1 ([notes](doc/build-1469.md)) |
| 1472 ² | 2003-05-12 | [`build-1472`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1472) | R1, R2 as DLLs (DX9) | ✅ 198 | `hosts/build-dev`, R1 ([notes](doc/build-1472.md)) |
| 1475 ² | 2003-07-15 | [`build-1475`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1475) | R1, R2 as DLLs (DX9) | ✅ 1879 | `hosts/build-dev`, R1 ([notes](doc/build-1475.md)) |
| 1510 ² | 2003-08-19 | [`build-1510`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1510) | R1, R2 as DLLs (DX9) | ✅ 1039 | `hosts/build-dev`, R1 ([notes](doc/build-1510.md)) |
| 1512 ² | 2003-08-21 | [`build-1512`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1512) | R1, R2 as DLLs (DX9) | ✅ 80 | `hosts/build-dev`, R1 ([notes](doc/build-1512.md)) |
| 1537 ² | 2003-09-15 | [`build-1537`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1537) | R1, R2 as DLLs (DX9) | ✅ 791 | `hosts/build-dev`, R1 ([notes](doc/build-1537.md)) |
| 1558 ² | 2003-10-06 | [`build-1558`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1558) | R1, R2 as DLLs (DX9) | ✅ 886 | `hosts/build-dev`, R1 ([notes](doc/build-1558.md)) |
| 1569 ² | 2003-10-17 | [`build-1569`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1569) | R1, R2 as DLLs (DX9) | ✅ 618 | `hosts/build-dev`, R1 ([notes](doc/build-1569.md)) |
| 1580 ² | 2003-10-28 | [`build-1580`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1580) | R1, R2 as DLLs (DX9) | ✅ 867 | `hosts/build-dev`, R1 ([notes](doc/build-1580.md)) |
| 1610 ² | 2003-11-27 | [`build-1610`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1610) | R1, R2 as DLLs (DX9) | ✅ 1517 | `hosts/build-dev`, R1 ([notes](doc/build-1610.md)) |
| 1616 | 2003-12-03 | [`build-1616`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1616) | R1, R2 as DLLs (DX9) | ✅ 599 | `hosts/build-dev`, R1 ([notes](doc/build-1616.md)) |
| 1623 ² | 2003-12-10 | [`build-1623`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1623) | R1, R2 as DLLs (DX9) | ✅ 393 | `hosts/build-dev`, R1 ([notes](doc/build-1623.md)) |
| 1629 ² | 2003-12-16 | [`build-1629`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1629) | R1, R2 as DLLs (DX9) | ✅ 171 | `hosts/build-dev`, R1 ([notes](doc/build-1629.md)) |
| 1632 ² | 2003-12-19 | [`build-1632`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1632) | R1, R2 as DLLs (DX9) | ✅ 126 | `hosts/build-dev`, R1 ([notes](doc/build-1632.md)) |
| 1851 ² | 2004-01-26 | [`build-1851`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1851) | R1, R2 as DLLs (DX9) | ✅ 1648 | `hosts/build-dev`, R1 ([notes](doc/build-1851.md)) |
| 1828 ¹ ² | 2004-02-03 | [`build-1828`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1828) | R1, R2 as DLLs (DX9) | ✅ 799 | `hosts/build-dev`, R1 ([notes](doc/build-1828.md)) |
| 1829 ² | 2004-02-04 | [`build-1829`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1829) | R1, R2 as DLLs (DX9) | ✅ 110 | `hosts/build-dev`, R1 ([notes](doc/build-1829.md)) |
| 1834 ² | 2004-02-09 | [`build-1834`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1834) | R1, R2 as DLLs (DX9) | ✅ 347 | `hosts/build-dev`, R1 ([notes](doc/build-1834.md)) |
| 1835 ² | 2004-02-10 | [`build-1835`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1835) | R1, R2 as DLLs (DX9) | ✅ 139 | `hosts/build-dev`, R1 ([notes](doc/build-1835.md)) |
| 1844 ² | 2004-02-19 | [`build-1844`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1844) | R1, R2 as DLLs (DX9) | ✅ 978 | `hosts/build-dev`, R1 ([notes](doc/build-1844.md)) |
| 1849 ² | 2004-02-24 | [`build-1849`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1849) | R1, R2 as DLLs (DX9) | ✅ 352 | `hosts/build-dev`, R1 ([notes](doc/build-1849.md)) |
| 1833 ¹ ² | 2004-05-08 | [`build-1833`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1833) | R1, R2 as DLLs (DX9) | ✅ 5150 | `hosts/build-dev`, R1 ([notes](doc/build-1833.md)) |
| 1834 (May) ² | 2004-05-09 | [`build-1834-may`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1834-may) | R1, R2 as DLLs (DX9) | ✅ 106 | `hosts/build-dev`, R1 ([notes](doc/build-1834-may.md)) |
| 1842 | 2004-06-17 | [`build-1842`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1842) | R1, R2 as DLLs (DX9) | ✅ 2207 | `hosts/build-dev`, R1 ([notes](doc/build-1842.md)) |
| 1850 ² | 2004-06-25 | [`build-1850`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1850) | R1, R2 as DLLs (DX9) | ✅ 563 | `hosts/build-dev`, R1 ([notes](doc/build-1850.md)) |
| 1865 | 2004-08-09 | [`build-1865`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1865) | R1, R2 as DLLs (DX9) | ✅ 2929 | `hosts/build-dev`, R1 ([notes](doc/build-1865.md)) |
| 1893 ² | 2004-09-06 | [`build-1893`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1893) | R1, R2 as DLLs (DX9) | ✅ 1695 | `hosts/build-dev`, R1 ([notes](doc/build-1893.md)) |
| 1902 | 2004-09-15 | [`build-1902`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1902) | R1, R2 as DLLs (DX9) | ✅ 1274 | `hosts/build-dev`, R1 ([notes](doc/build-1902.md)) |
| 1911 ² | 2004-09-24 | [`build-1911`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1911) | R1, R2 as DLLs (DX9) | ✅ 710 | `hosts/build-dev`, R1 ([notes](doc/build-1911.md)) |
| 1917 ² | 2004-09-30 | [`build-1917`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1917) | R1, R2 as DLLs (DX9) | ✅ 448 | `hosts/build-dev`, R1 ([notes](doc/build-1917.md)) |
| 1925 ² | 2004-10-08 | [`build-1925`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1925) | R1, R2 as DLLs (DX9) | ✅ 637 | `hosts/build-dev`, R1 ([notes](doc/build-1925.md)) |
| 1935 ² | 2004-10-18 | [`build-1935`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1935) | R1, R2 as DLLs (DX9) | ✅ 676 | `hosts/build-dev`, R1 ([notes](doc/build-1935.md)) |
| 1936 | 2004-10-19 | [`build-1936`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1936) | R1, R2 as DLLs (DX9) | ✅ 145 | `hosts/build-dev`, R1 ([notes](doc/build-1936.md)) |
| 1964 ² | 2004-11-16 | [`build-1964`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1964) | R1, R2 as DLLs (DX9) | ✅ 1894 | `hosts/build-dev`, R1 ([notes](doc/build-1964.md)) |
| 1971 ² | 2004-11-23 | [`build-1971`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1971) | R1, R2 as DLLs (DX9) | ✅ 344 | `hosts/build-dev`, R1 ([notes](doc/build-1971.md)) |
| 1994 ² | 2004-12-16 | [`build-1994`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1994) | R1, R2 as DLLs (DX9) | ✅ 2515 | `hosts/build-dev`, R1 ([notes](doc/build-1994.md)) |
| 2008 | 2004-12-30 | [`build-2008`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2008) | R1, R2 as DLLs (DX9) | ✅ 993 | `hosts/build-dev`, R1 ([notes](doc/build-2008.md)) |
| 2212 ² | 2005-01-22 | [`build-2212`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2212) | R1, R2 as DLLs (DX9) | ✅ 1222 | `hosts/build-dev`, R1 ([notes](doc/build-2212.md)) |
| 2218 ² | 2005-01-28 | [`build-2218`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2218) | R1, R2 as DLLs (DX9) | ✅ 418 | `hosts/build-dev`, R1 ([notes](doc/build-2218.md)) |
| 2205 ¹ | 2005-04-15 | [`build-2205`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2205) | R1, R2 as DLLs (DX9) | ✅ 5963 | `hosts/build-dev`, R1 ([notes](doc/build-2205.md)) |
| 2215 ² | 2005-04-25 | [`build-2215`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2215) | R1, R2 as DLLs (DX9) | ✅ 349 | `hosts/build-dev`, R1 ([notes](doc/build-2215.md)) |
| 2217 ² | 2005-07-27 | [`build-2217`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2217) | R1, R2 as DLLs (DX9) | ✅ 4756 | `hosts/build-dev`, R1 ([notes](doc/build-2217.md)) |
| 2232 ² | 2005-08-11 | [`build-2232`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2232) | R1, R2 as DLLs (DX9) | ✅ 1096 | `hosts/build-dev`, R1 ([notes](doc/build-2232.md)) |
| 2307 ² | 2005-10-25 | [`build-2307`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2307) | R1, R2 as DLLs (DX9) | ✅ 4082 | `hosts/build-dev`, R1 ([notes](doc/build-2307.md)) |
| 2571 ² | 2006-03-16 | [`build-2571`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2571) | R1, R2 as DLLs (DX9) | ✅ 7322 | `hosts/build-dev`, R1 ([notes](doc/build-2571.md)) |
| 2559 ¹ | 2006-05-04 | [`build-2559`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2559) | R1, R2 as DLLs (DX9) | ✅ 1437 | `hosts/build-dev`, R1 ([notes](doc/build-2559.md)) |
| 2588 ² | 2006-08-02 | [`build-2588`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2588) | R1, R2 as DLLs (DX9) | ✅ 2401 | `hosts/build-dev`, R1 ([notes](doc/build-2588.md)) |
| 2590 ² | 2006-08-04 | [`build-2590`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2590) | R1, R2 as DLLs (DX9) | ✅ 24 | `hosts/build-dev`, R1 ([notes](doc/build-2590.md)) |
| 2604 ² | 2006-08-18 | [`build-2604`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2604) | R1, R2 as DLLs (DX9) | ✅ 148 | planned |
| 2607 | 2006-08-21 | [`build-2607`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2607) | R1, R2 as DLLs (DX9) | ✅ 139 | planned |
| 2945 ² | 2007-01-25 | [`build-2945`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2945) | R1, R2 as DLLs (DX9) | ✅ 3417 | planned |
| 2939 ¹ ² | 2007-02-19 | [`build-2939`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2939) | R1, R2 as DLLs (DX9) | ✅ 450 | planned |
| 2947 ² | 2007-02-27 | [`build-2947`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947) | R1, R2 as DLLs (DX9) | ✅ 102 | planned |
| patch 1.0001 ² | 2007-03-22 | [`build-2947-patch1`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947-patch1) | DLL diffs (sources not in the archive) | ✅ 72 | first patch |
| patch 1.0003 | 2007-05-07 | [`build-2947-patch3`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947-patch3) | DLL diffs (sources not in the archive) | ✅ 14 | selective: 10 of 14 |
| after 1.0003 (not a build) | 2007-06-28 | [`build-2947-tail`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947-tail) | no engine changes | ✅ 23 | last VSS check-in |

¹ build numbers are not in date order because the engine computes them from the compile date and counts days
only from July (`xr_3da/log.cpp`: `for (mcnt=6; mcnt<mnum; mcnt++)`), so from January to June the number is just
*day of month + (year−1999)·365*: 1 Jun 2002 gives 1096, after 1114 of 19 May. The mark is on the build
whose number is lower than that of the build before it. The formula reproduces every build
from 749 to 2947 and gives 1834 to both 9 February and 9 May 2004, so the dates are authoritative and the table is in date order.
² the tag was moved from the last commit of the day to the last commit before the build: 1233 was linked at
12:08 UTC while the day's last check-in is 17:50; the 1265 exe still contains strings removed at 07:58 although
it was linked at 08:04 UTC. This build also shows that the commit dates are UTC. 1469 was built from sources
taken between 10:06 and 10:58 (strings of later check-ins are missing); for 1472 two archives hold the day build
of 12 May, whose R2 DLL was relinked at 12:04, and one holds a night build of 11→12 May. 1475 was built from sources taken between 05:54 and 07:49 and ships
an older R2 DLL from 11 July. For 1510 the archive holds only binaries of the next day (build 1511); the tag is
the last check-in before the logged run of 1510, an upper bound. 1512 is the last check-in before its link at
11:20 UTC. The binaries in the 1537 archive are the 1569 build with the date in xrCore.dll overwritten, so the 1537 tag stays on
the last check-in of 15 September as an upper bound. 1558 matches its xrGame.dll (09:37 UTC): the tag is the last
check-in before the first one missing from it. 1569 and 1580 are the last check-ins before their engine builds; 1610, 1834 (May), 2215, 2217, 2232 and 2571 are the last check-ins before the first one missing from their binaries; 1623, 1629, 1632, 1851, 1828, 1829, 1834, 1835, 1844, 1849, 1833, 1850, 1893, 1911, 1917, 1925, 1935, 1964, 1971, 1994, 2212, 2218, 2307, 2588, 2604 and 2939 are the last check-ins before their core links (for 1834 and 1849, the later of two links). 2590 has no archive of its own: its tag is the last check-in before the xrGame.dll relinked on 4 August 2006 and found in the 2588 archive. In 2945 the core DLLs carry PE stamps of August–September 2007, after the end of the archive, so its anchor is xrCPU_Pipe (17:34 UTC); 2939 and 2945 come as Inno Setup installers. 2947 is the retail 1.0000 (xrCore of 27 February 2007); its code has no C++ changes after 2939, and the uncompressed configs in its `gamedata.dba` date the content between 27 February 17:30 and 28 February 09:41 UTC, so its tag is the last check-in of 27 February. Patch 1.0001 (installer of 23 March 2007) carries configs and scripts as of 22 March 19:26 UTC, found byte-exact in its `gamedata.dbb`.

### Unofficial render checkpoints (`no-*`)

Not official builds: 39 dates between them where the renderer really changed, tagged at the end of the day as if a render programmer had built the engine that evening. The number comes from the same formula; where two dates give the same number, the month is added. No binaries of these dates are known.

| Checkpoint | Date | Tag | Inside segment | What the renderer can do |
|---|---|---|---|---|
| 1102 | 2002-03-07 | [`no-1102`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1102) | build-1114 | New shader system: blenders, shaders.xr, sorted scene. **Works**: `hosts/build-dev` ([notes](doc/no-1102.md)) |
| 1105 | 2002-04-10 | [`no-1105`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1105) | build-1114 | Render-target post-process: blur and grayscale screen passes. **Works**: `hosts/build-dev` ([notes](doc/no-1105.md)) |
| 1125 | 2002-04-30 | [`no-1125`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1125) | build-1114 | Multi-texture blenders: lightmap, detail, env-map. **Works**: `hosts/build-dev` ([notes](doc/no-1125.md)) |
| 1109 | 2002-06-14 | [`no-1109`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1109) | build-1096 | HOM: software occlusion culling of static geometry. **Works**: `hosts/build-dev` ([notes](doc/no-1109.md)) |
| 1121 | 2002-07-26 | [`no-1121`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1121) | build-1154 | Projected blob shadows with blur (CLightShadows). **Works**: `hosts/build-dev` ([notes](doc/no-1121.md)) |
| 1139 | 2002-08-13 | [`no-1139`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1139) | build-1154 | Per-object lighting and LightProjector model shadows. **Works**: `hosts/build-dev` ([notes](doc/no-1139.md)) |
| 1189 | 2002-10-02 | [`no-1189`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1189) | build-1154 | LOD billboards: FLOD visuals blended by distance. **Works**: `hosts/build-dev` ([notes](doc/no-1189.md)) |
| 1212 | 2002-10-25 | [`no-1212`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1212) | build-1230 | Detail texturing and shader-based detail objects. **Works**: `hosts/build-dev` ([notes](doc/no-1212.md)) |
| 1277 | 2002-12-29 | [`no-1277`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1277) | build-1265 | xray2render test bed: deferred G-buffer, shadow-map light. **Works** (engine renderer, without the test bed): `hosts/build-dev` ([notes](doc/no-1277.md)) |
| 1476 | 2003-01-16 | [`no-1476`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1476) | build-1265 | Test bed: bump mapping, gloss and HDR-style bloom. **Works** (engine renderer, without the test bed): `hosts/build-dev` ([notes](doc/no-1476.md)) |
| 1485 | 2003-02-25 | [`no-1485`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1485) | build-1465 | Engine DX9 shader pipeline: constant tables, detail shader. **Works**: `hosts/build-dev` ([notes](doc/no-1485.md)) |
| 1488 | 2003-03-28 | [`no-1488`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1488) | build-1465 | Renderer split out into the xrRender_R1 DLL. **Works**: `hosts/build-dev` ([notes](doc/no-1488.md)) |
| 1468-apr | 2003-04-08 | [`no-1468-apr`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1468-apr) | build-1465 | Deferred R2 renderer draws a G-buffer. **Works** (R1, not the unfinished R2): `hosts/build-dev` ([notes](doc/no-1468-apr.md)) |
| 1479 | 2003-04-19 | [`no-1479`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1479) | build-1465 | R2: sun shadow maps and stencil-masked point lights. **Works** (R1, not the unfinished R2): `hosts/build-dev` ([notes](doc/no-1479.md)) |
| 1490-apr | 2003-04-30 | [`no-1490-apr`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1490-apr) | build-1465 | R2: bloom, sky pass, spot and unshadowed lights. **Works** (R1, not the unfinished R2): `hosts/build-dev` ([notes](doc/no-1490-apr.md)) |
| 1490-may | 2003-05-30 | [`no-1490-may`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1490-may) | build-1472 | R2: post-process anti-aliasing in the combine phase. **Works** (R1, not the unfinished R2): `hosts/build-dev` ([notes](doc/no-1490-may.md)) |
| 1468-jul | 2003-07-08 | [`no-1468-jul`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1468-jul) | build-1475 | Lights and renderables managed by spatial database. **Works** (R1, not the unfinished R2): `hosts/build-dev` ([notes](doc/no-1468-jul.md)) |
| 1482 | 2003-07-22 | [`no-1482`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1482) | build-1475 | Ref-counted shader and render-target resources. **Works** (R1, not the unfinished R2): `hosts/build-dev` ([notes](doc/no-1482.md)) |
| 1595 | 2003-11-12 | [`no-1595`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1595) | build-1610 | R1: shared dsgraph and projective spot lights. **Works**: `hosts/build-dev` ([notes](doc/no-1595.md)) |
| 1640 | 2003-12-27 | [`no-1640`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1640) | build-1851 | R2: reworked spot/point light accumulation and culling. **Works**: `hosts/build-dev` ([notes](doc/no-1640.md)) |
| 1834 | 2004-01-09 | [`no-1834`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1834) | build-1851 | R1: shadow-style point lights and glow interface. **Works**: `hosts/build-dev` ([notes](doc/no-1834.md)) |
| 1844 | 2004-01-19 | [`no-1844`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1844) | build-1851 | R2: G-buffer depth decompress pass works. **Works**: `hosts/build-dev` ([notes](doc/no-1844.md)) |
| 1849 | 2004-03-24 | [`no-1849`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1849) | build-1849 | R2 lights with occlusion queries and scissors. **Works**: `hosts/build-dev` ([notes](doc/no-1849.md)) |
| 1828 | 2004-04-03 | [`no-1828`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1828) | build-1849 | R2 gets indirect light, material table, fast bloom. **Works**: `hosts/build-dev` ([notes](doc/no-1828.md)) |
| 1840 | 2004-04-15 | [`no-1840`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1840) | build-1849 | R2 emissive geometry and elevation maps. **Works**: `hosts/build-dev` ([notes](doc/no-1840.md)) |
| 1853 | 2004-04-28 | [`no-1853`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1853) | build-1849 | R2 tonemapping, skybox, distortion, shadow vis. **Works**: `hosts/build-dev` ([notes](doc/no-1853.md)) |
| 1835 | 2004-06-10 | [`no-1835`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1835) | build-1842 | R1 hardware skinning on vertex shaders. **Works**: `hosts/build-dev` ([notes](doc/no-1835.md)) |
| 1841 | 2004-07-16 | [`no-1841`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1841) | build-1865 | LiSPSM sun shadow prototype in TestBed. **Works**: `hosts/build-dev` ([notes](doc/no-1841.md)) |
| 2194 | 2005-02-04 | [`no-2194`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2194) | build-2205 | R1/R2 visual classes and fast-path geometry. **Works**: `hosts/build-dev` ([notes](doc/no-2194.md)) |
| 2205-feb | 2005-02-15 | [`no-2205-feb`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2205-feb) | build-2205 | R2 Z-prefill and fast-path shadow geometry. **Works**: `hosts/build-dev` ([notes](doc/no-2205-feb.md)) |
| 2205-mar | 2005-03-15 | [`no-2205-mar`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2205-mar) | build-2205 | HOM triangle sorting, LOD tuning, dynamic light clip. **Works**: `hosts/build-dev` ([notes](doc/no-2205-mar.md)) |
| 2246 | 2005-08-25 | [`no-2246`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2246) | build-2232 | R2 post-process phase and sun ambient scaling. **Works**: `hosts/build-dev` ([notes](doc/no-2246.md)) |
| 2265 | 2005-09-13 | [`no-2265`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2265) | build-2232 | Weather mixer in combine, sky textures, lens flares. **Works**: `hosts/build-dev` ([notes](doc/no-2265.md)) |
| 2365 | 2005-12-22 | [`no-2365`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2365) | build-2571 | R2 menu render path, portal fixes, quality presets. **Works**: `hosts/build-dev` ([notes](doc/no-2365.md)) |
| 2566 | 2006-01-11 | [`no-2566`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2566) | build-2571 | Separate wallmark render pass in R1/R2. **Works**: `hosts/build-dev` ([notes](doc/no-2566.md)) |
| 2562 | 2006-03-07 | [`no-2562`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2562) | build-2571 | Pixel calculator for per-visual LOD coefficients. **Works**: `hosts/build-dev` ([notes](doc/no-2562.md)) |
| 2689 | 2006-11-11 | [`no-2689`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2689) | build-2945 | R2 four-channel detail textures with normal maps |
| 2717 | 2006-12-09 | [`no-2717`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2717) | build-2945 | Dynamic hemisphere light tracking in R2 |
| 2926 | 2007-01-06 | [`no-2926`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2926) | build-2945 | R2 sun static flag, light LOD and HOM tests |

## What works

- The add-on is a Blender 4.2+ extension with the render engine **X-Ray (museum)**: the viewport in Rendered
  mode and F12 both show frames from the engine.
- Scene: meshes become OGF models (sent from memory), material base colour or image becomes a DDS texture,
  point and spot lights become X-Ray lights, the Blender **Sun** drives the engine's sun (direction and colour)
  instead of the weather. A game texture or shader can be set per material with the custom properties
  `xray_texture` and `xray_shader`.
- Stage: an empty generated level under the Blender scene, or any level from the game's gamedata.
- Updates are incremental: moving an object sends only its matrix, editing a mesh rebuilds only that object,
  changing a light sends only lights. A big scene (Amazon Lumberyard Bistro, 1297 objects, 2.8 M triangles)
  is sent in under a minute on the first F12; most of that is texture conversion.
- The UI follows Blender's interface language: English, Russian, Ukrainian, German, French, Spanish,
  Japanese, Simplified Chinese ([`i18n.py`](addon/xray_bridge/i18n.py)).

There is no Cycles/EEVEE-style global illumination in X-Ray. Ambient light in the game is *hemi*, baked into
static geometry by the level compiler xrLC. For the 2002 builds F12 bakes sun, lamps and shadows into lightmaps with
`tools/xrb_lc` ([notes](doc/lightmaps.md)). Later games can be baked too: "Render > X-Ray > Baked HEMI"
sends the meshes as static geometry of the stand-in level; the host traces xrLC's hemisphere rays (26 or 91
directions) against the CForm from every vertex, writes hemi and sun visibility into the vertices (`bake.hemi`) and
reloads the level. Without it the meshes are dynamic models whose hemi comes from the ground plane.

## Layout

```
addon/xray_bridge/   Blender 4.2+ extension (RenderEngine "X-Ray (museum)")
hosts/common/        C++98 protocol side: TCP server, JSON, frame in shared memory
hosts/soc-1.0/       xrBridgeGame (replaces xrGame.dll) and patches/ for the X-Ray 1.0 tree
build.bat, build.ps1 environment check, sources, build and runtime layout in one command
                     (`-Exhibit soc-1.0|cs-1.5|cop-1.6|openxray|lost-alpha|lost-alpha-dc|olr-3.0|ixray-1.6|ogsr-soc|ogsr-cop|monolith|funnystalker|build-1097|build-1098|no-1102|no-1105|no-1125|build-1114|build-1096|no-1109|no-1121|no-1139|build-1154|no-1189|no-1212|build-1230|build-1233|build-1254|build-1265|no-1277|no-1476|no-1485|build-1465|no-1488|no-1468-apr|no-1479|no-1490-apr|build-1469|build-1472|no-1490-may|no-1468-jul|build-1475|no-1482|build-1510|build-1512|build-1537|build-1558|build-1569|build-1580|no-1595|build-1610|build-1616|build-1623|build-1629|build-1632|no-1640|no-1834|no-1844|build-1851|build-1828|build-1829|build-1834|build-1835|build-1844|build-1849|no-1849|no-1828|no-1840|no-1853|build-1833|build-1834-may|no-1835|build-1842|build-1850|no-1841|build-1865|build-1893|build-1902|build-1911|build-1917|build-1925|build-1935|build-1936|build-1964|build-1971|build-1994|build-2008|build-2212|build-2218|no-2194|no-2205-feb|no-2205-mar|build-2205|build-2215|build-2217|build-2232|no-2246|no-2265|build-2307|no-2365|no-2566|no-2562|build-2571|build-2559|build-2588|build-2590|xray-2.0`, `-DevArchives` folder with the build archives, `-Game` SoC folder, `-CsGame` Clear Sky folder, `-CopGame` CoP folder, `-LaGame` Lost Alpha folder, `-LadcGame` Lost Alpha DC folder, `-OlrGame` OLR folder, `-AnomalyGame` Anomaly 1.5.3 folder, `-Xr2Archive` X-Ray 2.0 prototype archive)
test.bat, test.ps1   add-on tests (unit and inside Blender)
tests/               the tests
tools/fake_host.py   host without an engine (sky and floor grid from the camera): add-on checks and tests
tools/test_client.py protocol check without Blender
museum/              engine sources as git submodules (xrmodder/x-ray, OpenXRay/xray @ GSC ff6e880)
runtime/, deps/      built host and downloaded DLLs (not in the repository)
doc/                 protocol, per-exhibit notes, X-Ray shaders as Blender nodes (design)
```

## Quick check without the engine

1. Install the add-on: Blender → Edit → Preferences → Get Extensions → Install from Disk… → a zip of
   `addon/xray_bridge` (`build.bat` makes `runtime\xray_bridge.zip`).
2. `python tools\fake_host.py`
3. In the add-on preferences: Host = Attach, port 47001. Render Engine = X-Ray (museum), viewport → Rendered.
   A floor grid with red X and green Y axes appears, matching Blender's grid.

## With the Shadow of Chernobyl engine

1. Requirements: git and Visual Studio 2022 or newer with C++ for Win32 (the newest toolset is picked:
   v143, or v145 on VS 2026). The DirectX SDKs and other dependencies are in the source tree; no `X:` drive.
2. `git clone --recursive <this repository>`, then `build.bat`. It checks the environment, updates the
   submodules, applies the compatibility patches, builds the engine, renderers and bridge, and lays out
   `runtime\soc-1.0` ([details](doc/soc-1.0.md)). Game data (textures, levels, configs) is copied from the
   game folder given by `-Game "C:\...\Shadow of Chernobyl"` or `runtime\soc-1.0\game_path.txt`.
3. Install `runtime\xray_bridge.zip`. In the add-on preferences set **SoC 1.0 host** to
   `runtime\soc-1.0\bin\xrEngine.exe`. Choose the render engine **X-Ray (museum)** and press F12.

Logs: `runtime\soc-1.0\appdata\xrb_addon.log` (add-on) and `runtime\soc-1.0\appdata\logs\` (engine).

## Tests

`test.bat` runs all add-on tests inside Blender (found in Program Files\Blender Foundation or on PATH; or
`test.bat -Blender "D:\Blender 5.1\blender.exe"`). Without Blender, `test.bat -Python python` runs the unit
tests only (numpy required). Exit code 0 means everything passed.

- `tests/unit`, no Blender: OGF/DDS/stage formats (parsing what was written), axis conversion, protocol
  client (batches, errors, commands while a frame is pending), session against the fake host, translations
  (complete and consistent; every UI string in the code is an English msgid present in `i18n.T`), manifest
  version.
- `tests/blender`, inside Blender: scene → host commands (first pass, move sends only a matrix, mesh edit,
  deletion, linked duplicates, triangle winding, UV, colour and image textures, lights, sun), choosing the
  sync pass from `depsgraph.updates`, registration of the engine, panels and translations.
- The host in tests is `tools/fake_host.py` running in a thread of the same process (`fake_host.start()`),
  with every received command in `state["log"]`.

X-Ray shaders as Blender material nodes: [doc/materials.md](doc/materials.md) (design).
