# X-Ray Bridge: the X-Ray renderer museum in Blender

*[Русская версия](README.ru.md)*

Blender sends its scene (camera, meshes, materials, lights) to an external process that runs the **original**
X-Ray engine (S.T.A.L.K.E.R.) and shows the frame rendered by the game's real renderer, in the viewport and on
**Render → Render Image (F12)**. Each engine version is its own host; renderer code is never modified.

![Amazon Lumberyard Bistro in the Blender viewport, rendered by the original X-Ray 1.0 R2 renderer](doc/images/bistro_r2_viewport.jpg)

*Amazon Lumberyard Bistro in the Blender viewport, drawn by the original R2 of Shadow of Chernobyl: Blender Sun as the engine's sun, real-time R2 shadows.*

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
| Lost Alpha 2014 engine (`LVutner/LostAlpha_Engine` @ `950d413`) | R1, R2a, R2, R3 (DX10) | `hosts/lost-alpha` ([notes](doc/lost-alpha.md)) | code written, first build pending (`build.bat -Exhibit lost-alpha -LaGame <game>`) |
| Oblivion Lost Remake engine (`OLR-xray/OLR-3.0` @ `2905fbd`, «stable release 25.01.2016») | R1, R2a, R2 (DX9) | `hosts/olr-3.0` ([notes](doc/olr-3.0.md)) | code written, first build pending (`build.bat -Exhibit olr-3.0 -OlrGame <game>`) |
| X-Ray 1.0 development builds 1096–2945 (2002–2007, DX8 → DX9) | R1 (DX8/DX9), R2 | `build-<N>` | planned, [by build](#x-ray-10-development-builds-planned) |

## X-Ray 1.0 development builds (planned)

Sources: [`ixray-team/xray-vss-archive`](https://github.com/ixray-team/xray-vss-archive) (formerly
`ugozapad/gitxray`, archived, read-only): the GSC Visual SourceSafe history from 15.01.2002 to 06.2007 converted
to git, 83 869 per-file commits without build labels (the converters warn that some data may be lost).
Each build below is a binary build from a collection of leaked builds; its source revision is the **last
archive commit on or before the build's xrCore date**, so it is approximate until checked against the binaries.
One build = one exhibit `build-<N>` (submodule pinned to that commit), same bridge protocol.

What the archive shows (checked by the tree at each date):
- **DX8** until early 2003: `xr_3da/stdafx.h` includes `d3d8.h` up to 01.02.2003 and `d3d9.h` from 01.03.2003;
- the renderer lives **inside the exe** (`FStaticRender`) until April 2003; from mid-April 2003 it is split into
  **`xrRender_R1`** and **`xrRender_R2`** DLLs (R2 = the deferred renderer, already in 2003);
- builds 749, 756, 788 (2001) predate the archive (no sources); 3120 (19.08.2007) and later are after it.

| Build | xrCore build date | `xray-vss-archive` commit | Renderer | Status |
|---|---|---|---|---|
| 1096 ¹ | 2002-06-01 | `a5b7abe` | R1 inside the exe (DX8) | planned |
| 1097 | 2002-02-02 | `f66cd51` | R1 inside the exe (DX8) | planned |
| 1098 | 2002-02-03 | `ce1407e` | R1 inside the exe (DX8) | planned |
| 1114 | 2002-05-19 | `7b15106` | R1 inside the exe (DX8) | planned |
| 1154 | 2002-08-28 | `87d1103` | R1 inside the exe (DX8) | planned |
| 1230 | 2002-11-12 | `afa3923` | R1 inside the exe (DX8) | planned |
| 1233 | 2002-11-15 | `d7658d7` | R1 inside the exe (DX8) | planned |
| 1265 | 2002-12-17 | `7468426` | R1 inside the exe (DX8) | planned |
| 1465 | 2003-03-05 | `c0a5569` | R1 inside the exe (DX9) | planned |
| 1469 | 2003-05-09 | `69498d7` | R1, R2 as DLLs (DX9) | planned |
| 1472 | 2003-05-12 | `ac08699` | R1, R2 as DLLs (DX9) | planned |
| 1475 | 2003-07-15 | `b789552` | R1, R2 as DLLs (DX9) | planned |
| 1510 | 2003-08-19 | `f47ed98` | R1, R2 as DLLs (DX9) | planned |
| 1512 | 2003-08-21 | `ebfed97` | R1, R2 as DLLs (DX9) | planned |
| 1537 | 2003-09-15 | `dba378c` | R1, R2 as DLLs (DX9) | planned |
| 1558 | 2003-10-06 | `dfb4c80` | R1, R2 as DLLs (DX9) | planned |
| 1569 | 2003-10-17 | `ec4158d` | R1, R2 as DLLs (DX9) | planned |
| 1580 | 2003-10-28 | `efe7d12` | R1, R2 as DLLs (DX9) | planned |
| 1610 | 2003-11-27 | `cab0197` | R1, R2 as DLLs (DX9) | planned |
| 1616 | 2003-12-03 | `4428b6e` | R1, R2 as DLLs (DX9) | planned |
| 1623 | 2003-12-10 | `864b8c9` | R1, R2 as DLLs (DX9) | planned |
| 1629 | 2003-12-16 | `55ecd30` | R1, R2 as DLLs (DX9) | planned |
| 1632 | 2003-12-19 | `39902b4` | R1, R2 as DLLs (DX9) | planned |
| 1828 | 2004-02-03 | `04d47e0` | R1, R2 as DLLs (DX9) | planned |
| 1829 | 2004-02-04 | `14607a8` | R1, R2 as DLLs (DX9) | planned |
| 1833 ¹ | 2004-05-08 | `62a62e2` | R1, R2 as DLLs (DX9) | planned |
| 1834 | 2004-02-09 | `b39acac` | R1, R2 as DLLs (DX9) | planned |
| 1835 | 2004-02-10 | `e31ef3e` | R1, R2 as DLLs (DX9) | planned |
| 1842 ¹ | 2004-06-17 | `ece9f93` | R1, R2 as DLLs (DX9) | planned |
| 1844 | 2004-02-19 | `3a62912` | R1, R2 as DLLs (DX9) | planned |
| 1849 | 2004-02-24 | `6d04a12` | R1, R2 as DLLs (DX9) | planned |
| 1850 ¹ | 2004-06-25 | `587505a` | R1, R2 as DLLs (DX9) | planned |
| 1851 ¹ | 2004-01-26 | `1f7d543` | R1, R2 as DLLs (DX9) | planned |
| 1865 | 2004-08-09 | `9780e37` | R1, R2 as DLLs (DX9) | planned |
| 1893 | 2004-09-06 | `4f7060c` | R1, R2 as DLLs (DX9) | planned |
| 1902 | 2004-09-15 | `4782116` | R1, R2 as DLLs (DX9) | planned |
| 1911 | 2004-09-24 | `d2d6216` | R1, R2 as DLLs (DX9) | planned |
| 1917 | 2004-09-30 | `babd008` | R1, R2 as DLLs (DX9) | planned |
| 1925 | 2004-10-08 | `43c5de6` | R1, R2 as DLLs (DX9) | planned |
| 1935 | 2004-10-18 | `4e3f33b` | R1, R2 as DLLs (DX9) | planned |
| 1936 | 2004-10-19 | `3353577` | R1, R2 as DLLs (DX9) | planned |
| 1964 | 2004-11-16 | `4b46476` | R1, R2 as DLLs (DX9) | planned |
| 1971 | 2004-11-23 | `60133c1` | R1, R2 as DLLs (DX9) | planned |
| 1994 | 2004-12-16 | `f66d0fa` | R1, R2 as DLLs (DX9) | planned |
| 2008 | 2004-12-30 | `98cf645` | R1, R2 as DLLs (DX9) | planned |
| 2205 ¹ | 2005-04-15 | `16dea8f` | R1, R2 as DLLs (DX9) | planned |
| 2212 ¹ | 2005-01-22 | `412275e` | R1, R2 as DLLs (DX9) | planned |
| 2215 ¹ | 2005-04-25 | `e155b02` | R1, R2 as DLLs (DX9) | planned |
| 2217 | 2005-07-27 | `659fc4c` | R1, R2 as DLLs (DX9) | planned |
| 2218 ¹ | 2005-01-28 | `63db5df` | R1, R2 as DLLs (DX9) | planned |
| 2232 | 2005-08-11 | `7b4d5d9` | R1, R2 as DLLs (DX9) | planned |
| 2307 | 2005-10-25 | `446e048` | R1, R2 as DLLs (DX9) | planned |
| 2559 | 2006-05-04 | `7b5364d` | R1, R2 as DLLs (DX9) | planned |
| 2571 ¹ | 2006-03-16 | `fae0d1c` | R1, R2 as DLLs (DX9) | planned |
| 2588 | 2006-08-02 | `d6f50a2` | R1, R2 as DLLs (DX9) | planned |
| 2604 | 2006-08-18 | `a624515` | R1, R2 as DLLs (DX9) | planned |
| 2607 | 2006-08-21 | `e03b64d` | R1, R2 as DLLs (DX9) | planned |
| 2939 | 2007-02-19 | `61b5044` | R1, R2 as DLLs (DX9) | planned |
| 2945 ¹ | 2007-01-25 | `21bf58b` | R1, R2 as DLLs (DX9) | planned |

¹ the build number and the date do not follow each other (1096 is dated after 1097/1098; 1833, 1842, 1850 vs
1851; 2205/2215 vs 2212/2218; 2571 vs 2559; 2945 vs 2939). The date is taken from the archive name (xrCore log
line); check it against the exe/dll timestamps when unpacking, then adjust the commit.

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
static geometry by the level compiler xrLC. Blender scenes can be baked the same way: "Render > X-Ray > Baked HEMI"
sends the meshes as static geometry of the stand-in level; the host traces xrLC's hemisphere rays (26 or 91
directions) against the CForm from every vertex, writes hemi and sun visibility into the vertices (`bake.hemi`) and
reloads the level. Without it the meshes are dynamic models whose hemi comes from the ground plane.

## Layout

```
addon/xray_bridge/   Blender 4.2+ extension (RenderEngine "X-Ray (museum)")
hosts/common/        C++98 protocol side: TCP server, JSON, frame in shared memory
hosts/soc-1.0/       xrBridgeGame (replaces xrGame.dll) and patches/ for the X-Ray 1.0 tree
build.bat, build.ps1 environment check, sources, build and runtime layout in one command
                     (`-Exhibit soc-1.0|cs-1.5|cop-1.6|openxray|lost-alpha|olr-3.0`, `-Game` SoC folder, `-CsGame` Clear Sky folder, `-CopGame` CoP folder, `-LaGame` Lost Alpha folder, `-OlrGame` OLR folder)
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
