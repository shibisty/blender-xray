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
| OLR 3.0, X-Ray 1.0 builds 2002–2004 (DX8, gitxray) | … | — | later |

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
                     (`-Exhibit soc-1.0|cs-1.5|cop-1.6|openxray|lost-alpha`, `-Game` SoC folder, `-CsGame` Clear Sky folder, `-CopGame` CoP folder, `-LaGame` Lost Alpha folder)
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
