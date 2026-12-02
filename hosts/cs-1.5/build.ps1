# Экспонат cs-1.5: X-Ray 1.5 (S.T.A.L.K.E.R.: Чистое небо), рендеры R1, R2a, R2, R2.5, R3 (DX10).
# Подключается из корневого build.ps1 (dot-source): там уже проверены git, Visual Studio, набор инструментов,
# заданы $Root, $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath и функции Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\cs-1.5 = OpenXRay/xray-15 @ 1d76182 «Initial commit (without editors)» —
# дерево GSC 1.5.10 до правок OpenXRay (проекты VS2013 v120). Правки совместимости — hosts\cs-1.5\patches.
# Ресурсы: из архивов установленной игры (resources\, patches\, levels\ — оригинальные файлы 1.5.10);
# распакованная gamedata игры не используется (в ней могут быть свои правки шейдеров).

$CsTree    = Join-Path $Museum 'cs-1.5'
$CsSrc     = Join-Path $CsTree 'cs'
$CsRuntime = Join-Path $Root 'runtime\cs-1.5'
$CsHost    = Join-Path $Root 'hosts\cs-1.5'

# ------------------------------------------------------------------------------------------------
Step 'ЧН 1.5: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/cs-1.5'))) -ne 0) { Fail 'git submodule update museum/cs-1.5 не удался' }
Reset-Submodule $CsTree

foreach ($p in Get-ChildItem (Join-Path $CsHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $CsTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# DirectX SDK June 2010: проекты ждут $(DXSDK_DIR)Include и $(DXSDK_DIR)Lib\x86 — берём его из дерева ТЧ
# (xrmodder: Sources\Externals\DXSDK_Jun2010, библиотеки x86 лежат прямо в Lib) через ссылки каталогов в deps\
$dxSrc = Join-Path $Museum 'soc-1.0\Sources\Externals\DXSDK_Jun2010'
if (-not (Test-Path (Join-Path $dxSrc 'Include\d3dx10.h'))) {
    if ((Run 'git' @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--', 'museum/soc-1.0')) -ne 0) { Fail 'нужен подмодуль museum/soc-1.0 (DirectX SDK June 2010)' }
}
$dx = Join-Path $Root 'deps\dxsdk_jun2010'
New-Item -ItemType Directory -Force (Join-Path $dx 'Lib') | Out-Null
if (-not (Test-Path (Join-Path $dx 'Include'))) { New-Item -ItemType Junction -Path (Join-Path $dx 'Include') -Target (Join-Path $dxSrc 'Include') | Out-Null }
if (-not (Test-Path (Join-Path $dx 'Lib\x86'))) { New-Item -ItemType Junction -Path (Join-Path $dx 'Lib\x86') -Target (Join-Path $dxSrc 'Lib') | Out-Null }
$env:DXSDK_DIR = "$dx\"
Ok "DXSDK_DIR = $env:DXSDK_DIR"

# afxres.h (MFC) для .rc — как у ТЧ
$mfc = Get-ChildItem -Path (Join-Path $vsPath 'VC\Tools\MSVC') -Recurse -Filter 'afxres.h' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $mfc) {
    Get-ChildItem -Path $CsSrc -Recurse -Filter '*.rc' |
        Where-Object { Select-String -Path $_.FullName -Pattern 'afxres\.h' -Quiet } |
        ForEach-Object { Copy-Item (Join-Path $CsHost 'compat\afxres.h') (Join-Path $_.DirectoryName 'afxres.h') -Force }
}

$csBridge = Join-Path $CsSrc 'engine\xrEngine\xrBridgeGame'
# содержимое — в существующую папку: Copy-Item папки в уже существующую кладёт её внутрь (xrBridgeGame\xrBridgeGame)
New-Item -ItemType Directory -Force (Join-Path $csBridge 'common') | Out-Null
Copy-Item -Recurse -Force (Join-Path (Join-Path $CsHost 'xrBridgeGame') '*') $csBridge
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $csBridge 'common')
Ok "мост: $csBridge"

# ------------------------------------------------------------------------------------------------
Step "ЧН 1.5: сборка ($Config|Win32)"

$csLogs = Join-Path $CsSrc 'intermediate\logs'     # intermediate\ в .gitignore дерева — clean не трогает
New-Item -ItemType Directory -Force $csLogs | Out-Null
$csSln = Join-Path $CsSrc 'engine.sln'
$csOverride = Join-Path $CsHost 'compat\xrb.override.props'
$csCommon = @("/p:Configuration=$Config", '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$csOverride", '/m', '/nologo', '/v:minimal')

$csLog1 = Join-Path $csLogs "build_engine_$Config.log"
Info "движок и рендеры, лог: $csLog1"
$t = @('xrEngine', 'xrCPU_Pipe', 'xrRender_R1', 'xrRender_R2', 'xrRender_R3') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
if ((Run $msbuild (@($csSln, "/t:$($t -join ';')") + $csCommon + @("/flp:LogFile=$csLog1;Verbosity=normal"))) -ne 0) {
    Fail "сборка движка ЧН не удалась. Пришли $csLog1"
}
$csLog2 = Join-Path $csLogs "build_bridge_$Config.log"
Info "мост, лог: $csLog2"
if ($Rebuild) { $bt = 'Rebuild' } else { $bt = 'Build' }
if ((Run $msbuild (@((Join-Path $csBridge 'xrBridgeGame.vcxproj'), "/t:$bt", "/p:SolutionDir=$CsSrc\") + $csCommon + @("/flp:LogFile=$csLog2;Verbosity=normal"))) -ne 0) {
    Fail "сборка моста ЧН не удалась. Пришли $csLog2"
}

# ------------------------------------------------------------------------------------------------
Step 'ЧН 1.5: раскладка runtime'

$csBin = Join-Path $CsRuntime 'bin'
New-Item -ItemType Directory -Force $csBin | Out-Null
$csBinOut = Join-Path $CsSrc 'binaries'
foreach ($f in @('xrEngine.exe', 'xrCPU_Pipe.dll', 'xrRender_R1.dll', 'xrRender_R2.dll', 'xrRender_R3.dll')) {
    if (-not (Test-Path (Join-Path $csBinOut $f))) { Fail "после сборки нет $csBinOut\$f" }
}
Get-ChildItem $csBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
    Copy-Item -Destination $csBin -Force
Get-ChildItem (Join-Path $CsSrc "binaries\bridge\$Config") -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
    Copy-Item -Destination $csBin -Force
# DLL сторонних проектов, собранные не в binaries\ (lua.JIT, luabind, BugTrap, OpenAL32), и eax.dll из sdk
foreach ($n in @('lua.JIT.1.1.4.dll', 'luabind.beta7-devel.rc4.dll', 'BugTrap.dll', 'OpenAL32.dll')) {
    if (-not (Test-Path (Join-Path $csBin $n))) {
        $found = Get-ChildItem -Path $CsSrc -Recurse -File -Filter $n -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($found) { Copy-Item $found.FullName $csBin -Force } else { Warn "нет $n" }
    }
}
Copy-Item (Join-Path $CsSrc 'sdk\binaries\eax.dll') $csBin -Force -ErrorAction SilentlyContinue
if (-not (Test-Path (Join-Path $csBin 'xrGame.dll'))) { Fail 'нет моста xrGame.dll' }
Ok "bin: $csBin"

# D3DX9_43, D3DX10_43, D3DCompiler_43 (DirectX SDK June 2010): в Windows их нет без DirectX End-User Runtime
$need = @('d3dx9_43.dll', 'd3dx10_43.dll', 'D3DCompiler_43.dll') | Where-Object {
    -not (Test-Path (Join-Path (Join-Path $env:WINDIR 'SysWOW64') $_)) -and -not (Test-Path (Join-Path $csBin $_)) }
if ($need) {
    $pkg = Join-Path $Root 'deps\microsoft.dxsdk.d3dx'
    if (-not (Test-Path $pkg)) {
        Info 'DLL D3DX нет в системе — беру из пакета NuGet Microsoft.DXSDK.D3DX (Microsoft)'
        New-Item -ItemType Directory -Force (Split-Path $pkg) | Out-Null
        $zip = "$pkg.zip"
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri 'https://www.nuget.org/api/v2/package/Microsoft.DXSDK.D3DX' -OutFile $zip
            Expand-Archive -Force $zip $pkg
        } catch { Warn "не удалось скачать: $($_.Exception.Message)" }
    }
    foreach ($n in $need) {
        $f = Get-ChildItem $pkg -Recurse -File -Filter $n -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\x86\\' } | Select-Object -First 1
        if ($f) { Copy-Item $f.FullName $csBin -Force; Ok "$n — в bin" } else { Warn "нет ${n}: поставь DirectX End-User Runtime (June 2010) или положи DLL в bin" }
    }
}

# игра: каталог установленной ЧН (fsgame.ltx, resources\*.db, levels\*.db, patches\*.db)
$csGamePathFile = Join-Path $CsRuntime 'game_path.txt'
if (-not $CsGame -and (Test-Path $csGamePathFile)) { $CsGame = (Get-Content $csGamePathFile -Raw).Trim() }
if (-not $CsGame -and $Game) {
    $guess = Join-Path (Split-Path $Game) 'Clear Sky'
    if (Test-Path (Join-Path $guess 'resources')) { $CsGame = $guess }
}
if (-not $CsGame -or -not (Test-Path (Join-Path $CsGame 'fsgame.ltx'))) {
    Fail 'нужен каталог установленной игры ЧН: build.bat -CsGame "<каталог Clear Sky>" (запомнится)'
}
if (-not (Get-ChildItem (Join-Path $CsGame 'resources') -Filter '*.db*' -ErrorAction SilentlyContinue)) {
    Fail "в $CsGame\resources нет архивов *.db — нужна установленная игра ЧН"
}
New-Item -ItemType Directory -Force $CsRuntime | Out-Null
Set-Content -Path $csGamePathFile -Value $CsGame -Encoding UTF8

# fsgame.ltx из игры: архивы ($arch_dir*$, $game_arch_mp$) — из каталога игры, остальное — свой runtime
# ($game_data$ = runtime\cs-1.5\gamedata: только наши текстуры и уровень-подставка; распакованная gamedata игры
# не подключается — ресурсы берутся из оригинальных архивов)
$gameRoot = (Resolve-Path $CsGame).Path.TrimEnd('\') + '\'
$lines = [IO.File]::ReadAllLines((Join-Path $CsGame 'fsgame.ltx'), $Cp1251)
$out = New-Object System.Collections.Generic.List[string]
foreach ($l in $lines) {
    if ($l -match '^\s*\$app_data_root\$') { $out.Add('$app_data_root$         = true|  false| $fs_root$|            appdata\'); continue }
    if ($l -match '^\s*\$(arch_dir_[^$]+|game_arch_mp)\$\s*=') { $out.Add(($l -replace '\$fs_root\$', $gameRoot)); continue }
    $out.Add($l)
}
[IO.File]::WriteAllLines((Join-Path $CsRuntime 'fsgame.ltx'), $out, $Cp1251)
$csGd = Join-Path $CsRuntime 'gamedata'
foreach ($d in @('levels', 'textures', 'meshes')) { New-Item -ItemType Directory -Force (Join-Path $csGd $d) | Out-Null }
New-Item -ItemType Directory -Force (Join-Path $CsRuntime 'appdata') | Out-Null
Ok "runtime: $CsRuntime (архивы игры: $gameRoot)"
