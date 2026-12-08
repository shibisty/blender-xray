# Экспонат openxray: OpenXRay (OpenXRay/xray-16, ветка dev), x64, рендеры xrRender_R4 (DX11: R2a, R2, R2.5, R3, R4)
# и xrRender_GL (OpenGL: rgl). Подключается из корневого build.ps1 (dot-source): там уже проверены git и Visual Studio,
# заданы $Root, $Museum, $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath, $Cp1251 и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\openxray = OpenXRay/xray-16 @ e973013 (с подмодулями Externals: LuaJIT, luabind, imgui…),
# пакеты NuGet (SDL2, DirectXTex) — nuget restore, как в CI OpenXRay.
# Мост: xr_3da (xrEngine.exe) связан с xrGame.dll по импорту — наш проект кладётся вместо src\xrGame\xrGame.vcxproj
# (тот же GUID), исходники моста — в src\xrBridgeGame. Правка рендеров одна: снимок кадра в память (patches\0001).
# Ресурсы: шейдеры и конфиги OpenXRay (res\gamedata) поверх конфигов 1.6.02; текстуры, модели и уровни — из
# runtime\cop-1.6\gamedata (ссылками, без второй копии): сначала нужен собранный экспонат cop-1.6.

$OxrTree    = Join-Path $Museum 'openxray'
$OxrSrc     = Join-Path $OxrTree 'src'
$OxrRuntime = Join-Path $Root 'runtime\openxray'
$OxrHost    = Join-Path $Root 'hosts\openxray'
$CopGd      = Join-Path $Root 'runtime\cop-1.6\gamedata'

function Oxr-Junction($link, $target) {
    if (-not (Test-Path $target)) { Fail "нет $target" }
    if (Test-Path $link) {
        $item = Get-Item $link -Force
        if ($item.LinkType -eq 'Junction') { return }
        Fail "$link уже есть и это не ссылка — убери его"
    }
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}

# ------------------------------------------------------------------------------------------------
Step 'OpenXRay: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/openxray'))) -ne 0) { Fail 'git submodule update museum/openxray не удался' }
Reset-Submodule $OxrTree
# подмодули самого OpenXRay (Externals): LuaJIT, luabind, imgui, GameSpy, AGS_SDK, gli…
$b = @('-C', $OxrTree, 'submodule', 'update', '--init', '--recursive', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $b += '--no-fetch' }
if ((Run 'git' $b) -ne 0) { Fail 'git submodule update в museum\openxray (Externals) не удался' }
Run 'git' @('-C', $OxrTree, 'submodule', 'foreach', '--recursive', 'git reset -q --hard; git clean -q -f -d') | Out-Null

foreach ($p in Get-ChildItem (Join-Path $OxrHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $OxrTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# пакеты NuGet (packages.config): nuget.exe — в deps\ (один раз)
$nuget = Join-Path $Root 'deps\nuget.exe'
if (-not (Test-Path $nuget)) {
    Info 'скачиваю nuget.exe (dist.nuget.org)'
    New-Item -ItemType Directory -Force (Split-Path $nuget) | Out-Null
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -UseBasicParsing -Uri 'https://dist.nuget.org/win-x86-commandline/latest/nuget.exe' -OutFile $nuget
    } catch { Fail "не удалось скачать nuget.exe: $($_.Exception.Message)" }
}
if ((Run $nuget @('restore', (Join-Path $OxrSrc 'engine.sln'), '-NonInteractive', '-Verbosity', 'quiet')) -ne 0) { Fail 'nuget restore engine.sln не удался' }
Ok 'пакеты NuGet: src\packages'

# мост вместо игры
$oxrBridge = Join-Path $OxrSrc 'xrBridgeGame'
New-Item -ItemType Directory -Force (Join-Path $oxrBridge 'common') | Out-Null
Get-ChildItem (Join-Path $OxrHost 'xrBridgeGame') -File | Where-Object { $_.Name -ne 'xrGame.vcxproj' } |
    Copy-Item -Destination $oxrBridge -Force
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $oxrBridge 'common')
Copy-Item (Join-Path $OxrHost 'xrBridgeGame\xrGame.vcxproj') (Join-Path $OxrSrc 'xrGame\xrGame.vcxproj') -Force
Remove-Item (Join-Path $OxrSrc 'xrGame\xrGame.vcxproj.filters') -Force -ErrorAction SilentlyContinue
Ok "мост: $oxrBridge (проект src\xrGame\xrGame.vcxproj)"

# ------------------------------------------------------------------------------------------------
Step "OpenXRay: сборка ($Config|x64)"

$oxrLogs = Join-Path $OxrTree 'build\logs'          # build\ в .gitignore дерева — clean не трогает
New-Item -ItemType Directory -Force $oxrLogs | Out-Null
$oxrLog = Join-Path $oxrLogs "build_$Config.log"
Info "xrEngine.exe, рендеры R4/GL, мост; лог: $oxrLog"
# через решение, цель XR_3DA: зависимости уровня решения (LuaJIT <- BuildVm/minilua: генерация lj_ffdef.h и др.)
# в ссылках проектов не записаны, а сборка одного .vcxproj их не видит и собирает общие библиотеки с разными
# свойствами параллельно (xrCDB: LNK1257)
if ($Rebuild) { $tgt = 'XR_3DA:Rebuild' } else { $tgt = 'XR_3DA' }
$oxrArgs = @((Join-Path $OxrSrc 'engine.sln'), "/t:$tgt", "/p:Configuration=$Config", '/p:Platform=x64',
             "/p:PlatformToolset=$Toolset", '/m', '/nologo', '/v:minimal',
             "/flp:LogFile=$oxrLog;Verbosity=normal")
if ((Run $msbuild $oxrArgs) -ne 0) { Fail "сборка OpenXRay не удалась. Пришли $oxrLog" }

# ------------------------------------------------------------------------------------------------
Step 'OpenXRay: раскладка runtime'

$oxrBinOut = Join-Path $OxrTree "bin\x64\$Config"
foreach ($f in @('xrEngine.exe', 'xrGame.dll', 'xrRender_R4.dll', 'xrRender_GL.dll')) {
    if (-not (Test-Path (Join-Path $oxrBinOut $f))) { Fail "после сборки нет $oxrBinOut\$f" }
}
$oxrBin = Join-Path $OxrRuntime 'bin'
New-Item -ItemType Directory -Force $oxrBin | Out-Null
Get-ChildItem $oxrBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' } | Copy-Item -Destination $oxrBin -Force
Ok "bin: $oxrBin"

# gamedata: тяжёлые данные игры — ссылками на runtime\cop-1.6\gamedata (там же пишет аддон: текстуры сцены,
# подставка xrb_scene); шейдеры и конфиги — OpenXRay поверх оригинальных 1.6.02
if (-not (Test-Path (Join-Path $CopGd 'shaders.xr'))) {
    Fail "нет $CopGd — сначала собери ЗП: build.bat -Exhibit cop-1.6 -CopGame ""<каталог Call of Pripyat>"""
}
$oxrGd = Join-Path $OxrRuntime 'gamedata'
New-Item -ItemType Directory -Force $oxrGd | Out-Null
foreach ($d in @('textures', 'meshes', 'levels', 'anims', 'sounds', 'ai', 'spawns')) {
    New-Item -ItemType Directory -Force (Join-Path $CopGd $d) | Out-Null
    Oxr-Junction (Join-Path $oxrGd $d) (Join-Path $CopGd $d)
}
Get-ChildItem $CopGd -File -Filter '*.xr' | Copy-Item -Destination $oxrGd -Force
foreach ($d in @('configs', 'scripts')) {
    $dst = Join-Path $oxrGd $d
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Recurse (Join-Path $CopGd $d) $dst
    $over = Join-Path $OxrTree "res\gamedata\$d"
    if (Test-Path $over) { Copy-Item -Recurse -Force (Join-Path $over '*') $dst }
}
# шейдеры: OpenXRay несёт полный набор только для OpenGL (gl), для r1/r2/r3 — лишь правки поверх шейдеров игры
# (R4 ищет accum_sun_near.ps и прочее в оригинальном r3) — значит, оригинальные 1.6.02, поверх — res\gamedata\shaders
$dst = Join-Path $oxrGd 'shaders'
if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
Copy-Item -Recurse (Join-Path $CopGd 'shaders') $dst
Copy-Item -Recurse -Force (Join-Path $OxrTree 'res\gamedata\shaders\*') $dst
Ok 'gamedata: данные ЗП (ссылки на runtime\cop-1.6), шейдеры и конфиги 1.6.02 + правки OpenXRay'
New-Item -ItemType Directory -Force (Join-Path $OxrRuntime 'appdata') | Out-Null

$oxrFs = @'
$app_data_root$         = true|  false| $fs_root$|            appdata\
$game_data$             = false| true|  $fs_root$|            gamedata\
$game_ai$               = true|  false| $game_data$|          ai\
$game_spawn$            = true|  false| $game_data$|          spawns\
$game_levels$           = true|  false| $game_data$|          levels\
$game_meshes$           = true|  true|  $game_data$|          meshes\|       *.ogf;*.omf|   Game Object files
$game_anims$            = true|  true|  $game_data$|          anims\|        *.anm;*.anms|  Animation files
$game_dm$               = true|  true|  $game_data$|          meshes\|       *.dm|          Detail Model files
$game_shaders$          = true|  true|  $game_data$|          shaders\
$game_sounds$           = true|  true|  $game_data$|          sounds\
$game_textures$         = true|  true|  $game_data$|          textures\
$game_config$           = true|  false| $game_data$|          configs\
$game_weathers$         = true|  false| $game_config$|        environment\weathers
$game_weather_effects$  = true|  false| $game_config$|        environment\weather_effects
$textures$              = true|  true|  $game_data$|          textures\
$level$                 = false| false| $game_levels$
$game_scripts$          = true|  false| $game_data$|          scripts\|      *.script|      Game script files
$logs$                  = true|  false| $app_data_root$|      logs\
$screenshots$           = true|  false| $app_data_root$|      screenshots\
$game_saves$            = true|  false| $app_data_root$|      savedgames\
$downloads$             = false| false| $app_data_root$
'@
[IO.File]::WriteAllText((Join-Path $OxrRuntime 'fsgame.ltx'), ($oxrFs -replace "`r?`n", "`r`n"), $Cp1251)
Ok "runtime: $OxrRuntime"
