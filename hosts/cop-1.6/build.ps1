# Экспонат cop-1.6: X-Ray 1.6.02 (S.T.A.L.K.E.R.: Зов Припяти), рендеры R1, R2a, R2, R2.5, R3 (DX10), R4 (DX11).
# Подключается из корневого build.ps1 (dot-source): там уже проверены git, Visual Studio, набор инструментов,
# заданы $Root, $Museum, $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath, $Cp1251 и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\cop-1.6 = OpenXRay/xray-16 @ 8030188 — утёкшее дерево 1.6.02 (ce3c373 «Restore original
# sources state») + перевод OpenXRay на VS2013 (b5fa8cd: проекты .vcxproj, без STLport) + пути (8030188). Код рендеров
# от оригинала отличается в 4 файлах на +3/−30 строк (doc\cop-1.6.md). Своих сторонних библиотек дерево не несёт
# (переменная XRAY_16X_LIBS): собираем их каталог из того, что уже есть в музее — Xiph и BugTrap из дерева ТЧ
# (xrmodder, VS2022), OpenAutomate и NVAPI из sdk ЧН (xray-15).
# Ресурсы: museum\cop-1.6-res = тот же репозиторий @ 0d00ac8 «Add reference configs, scripts and shaders» (оригинальные
# шейдеры и конфиги 1.6.02) поверх текстур, моделей и уровней установленной игры (-CopGame, распакованная gamedata).

$CopTree    = Join-Path $Museum 'cop-1.6'
$CopSrc     = Join-Path $CopTree 'src'
$CopRes     = Join-Path $Museum 'cop-1.6-res'
$CopRuntime = Join-Path $Root 'runtime\cop-1.6'
$CopHost    = Join-Path $Root 'hosts\cop-1.6'
$SocTree    = Join-Path $Museum 'soc-1.0'
$SocExt     = Join-Path $SocTree 'Sources\Externals'
$CsTreeDir  = Join-Path $Museum 'cs-1.5'

function Ensure-Junction($link, $target) {
    if (-not (Test-Path $target)) { Fail "нет $target" }
    if (Test-Path $link) { return }
    New-Item -ItemType Directory -Force (Split-Path $link) | Out-Null
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}

# ------------------------------------------------------------------------------------------------
Step 'ЗП 1.6: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/cop-1.6', 'museum/cop-1.6-res'))) -ne 0) { Fail 'git submodule update museum/cop-1.6 не удался' }
Reset-Submodule $CopTree
Reset-Submodule $CopRes
# зависимости из других экспонатов: дерево ТЧ (Externals) и sdk ЧН
foreach ($m in @('museum/soc-1.0', 'museum/cs-1.5')) {
    if (-not (Test-Path (Join-Path $Root "$m\.git"))) {
        if ((Run 'git' @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--depth', '1', '--', $m)) -ne 0) { Fail "нужен подмодуль $m" }
    }
}

foreach ($p in Get-ChildItem (Join-Path $CopHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $CopTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# DirectX SDK June 2010 (D3DX9/10/11): как у ЧН — из дерева ТЧ
$dxSrc = Join-Path $SocExt 'DXSDK_Jun2010'
$dx = Join-Path $Root 'deps\dxsdk_jun2010'
Ensure-Junction (Join-Path $dx 'Include') (Join-Path $dxSrc 'Include')
Ensure-Junction (Join-Path $dx 'Lib\x86') (Join-Path $dxSrc 'Lib')
$env:DXSDK_DIR = "$dx\"
Ok "DXSDK_DIR = $env:DXSDK_DIR"

# ------------------------------------------------------------------------------------------------
Step 'ЗП 1.6: сторонние библиотеки (XRAY_16X_LIBS)'

$socOverride = Join-Path $Root 'hosts\soc-1.0\compat\xrb.override.props'
$depCommon = @('/p:Configuration=Release', '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$socOverride", '/m', '/nologo', '/v:minimal')
# Xiph (ogg 1.3.5, theora 1.1.1, vorbis 1.3.7) — проекты VS2022 из дерева ТЧ; собираются вместе с ТЧ, иначе — здесь
$xiph = Join-Path $SocExt 'Xiph'
foreach ($x in @(@('ogg', 'ogg_static'), @('theora', 'theora_static'), @('vorbis', 'vorbis_static'), @('vorbis', 'vorbisfile_static'))) {
    if (-not (Test-Path (Join-Path $xiph "Libraries\$($x[1]).lib"))) {
        $proj = Join-Path $xiph "Sources\$($x[0])\$($x[1]).vcxproj"
        Info "сборка $($x[1])…"
        if ((Run $msbuild (@($proj, '/t:Build', "/p:SolutionDir=$SocTree\") + $depCommon)) -ne 0) { Fail "не собралась $($x[1])" }
    }
}
# BugTrap — проект VS2022 из дерева ТЧ (Output\Libraries\BugTrap.lib, Output\Binaries\BugTrap.dll)
$btLib = Join-Path $SocTree 'Output\Libraries\BugTrap.lib'
if (-not (Test-Path $btLib)) {
    Info 'сборка BugTrap…'
    if ((Run $msbuild (@((Join-Path $SocExt 'BugTrap\BugTrap.vcxproj'), '/t:Build', "/p:SolutionDir=$SocTree\") + $depCommon)) -ne 0) { Fail 'не собрался BugTrap' }
}
$csSdk = Join-Path $CsTreeDir 'cs\sdk'
if (-not (Test-Path (Join-Path $csSdk 'libraries\oalibmt.lib'))) { Fail "нет $csSdk (подмодуль museum/cs-1.5)" }

$libs = Join-Path $Root 'deps\xray16x_libs'
foreach ($x in @(@('libogg-1.1.4', 'ogg', @('ogg_static')), @('libtheora-1.1.1', 'theora', @('theora_static')),
                 @('libvorbis-1.2.3', 'vorbis', @('vorbis_static', 'vorbisfile_static')))) {
    Ensure-Junction (Join-Path $libs "$($x[0])\include") (Join-Path $xiph "Sources\$($x[1])\include")
    foreach ($cfg in @('Release', 'Debug')) {
        $d = Join-Path $libs "$($x[0])\win32\lib\Win32\$cfg"
        New-Item -ItemType Directory -Force $d | Out-Null
        foreach ($n in $x[2]) { Copy-Item (Join-Path $xiph "Libraries\$n.lib") (Join-Path $d "lib$n.lib") -Force }
    }
}
Ensure-Junction (Join-Path $libs 'BugTrap\source') (Join-Path $SocExt 'BugTrap')
New-Item -ItemType Directory -Force (Join-Path $libs 'BugTrap\Bin') | Out-Null
Copy-Item $btLib (Join-Path $libs 'BugTrap\Bin') -Force
Copy-Item (Join-Path $SocTree 'Output\Binaries\BugTrap.dll') (Join-Path $libs 'BugTrap\Bin') -Force -ErrorAction SilentlyContinue
Ensure-Junction (Join-Path $libs 'OpenAutomate\inc') (Join-Path $csSdk 'include\OpenAutomate')
New-Item -ItemType Directory -Force (Join-Path $libs 'OpenAutomate\libraries') | Out-Null
Copy-Item (Join-Path $csSdk 'libraries\oalibmt.lib') (Join-Path $libs 'OpenAutomate\libraries\oalib.lib') -Force
New-Item -ItemType Directory -Force (Join-Path $libs 'nvapi\x86') | Out-Null
Copy-Item (Join-Path $csSdk 'include\NVAPI\*') (Join-Path $libs 'nvapi') -Force
Copy-Item (Join-Path $csSdk 'libraries\nvapi.lib') (Join-Path $libs 'nvapi\x86') -Force
$env:XRAY_16X_LIBS = "$libs\"
Ok "XRAY_16X_LIBS = $env:XRAY_16X_LIBS (Xiph, BugTrap — дерево ТЧ; OpenAutomate, NVAPI — sdk ЧН)"

$mfc = Get-ChildItem -Path (Join-Path $vsPath 'VC\Tools\MSVC') -Recurse -Filter 'afxres.h' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $mfc) {
    Get-ChildItem -Path $CopSrc -Recurse -Filter '*.rc' |
        Where-Object { Select-String -Path $_.FullName -Pattern 'afxres\.h' -Quiet } |
        ForEach-Object { Copy-Item (Join-Path $CopHost 'compat\afxres.h') (Join-Path $_.DirectoryName 'afxres.h') -Force }
}
$copBridge = Join-Path $CopSrc 'xrEngine\xrBridgeGame'
# содержимое — в существующую папку: Copy-Item папки в уже существующую кладёт её внутрь (xrBridgeGame\xrBridgeGame)
New-Item -ItemType Directory -Force (Join-Path $copBridge 'common') | Out-Null
Copy-Item -Recurse -Force (Join-Path (Join-Path $CopHost 'xrBridgeGame') '*') $copBridge
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $copBridge 'common')
Ok "мост: $copBridge"

# ------------------------------------------------------------------------------------------------
Step "ЗП 1.6: сборка ($Config|Win32)"

$copLogs = Join-Path $CopTree 'intermediate\logs'      # intermediate\ в .gitignore дерева — clean не трогает
New-Item -ItemType Directory -Force $copLogs | Out-Null
$copSln = Join-Path $CopSrc 'engine.sln'
$copOverride = Join-Path $CopHost 'compat\xrb.override.props'
$copCommon = @("/p:Configuration=$Config", '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$copOverride", '/m', '/nologo', '/v:minimal')
$copLog1 = Join-Path $copLogs "build_engine_$Config.log"
Info "движок и рендеры, лог: $copLog1"
$t = @('xrEngine', 'xrCPU_Pipe', 'xrRender_R1', 'xrRender_R2', 'xrRender_R3', 'xrRender_R4') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
if ((Run $msbuild (@($copSln, "/t:$($t -join ';')") + $copCommon + @("/flp:LogFile=$copLog1;Verbosity=normal"))) -ne 0) {
    Fail "сборка движка ЗП не удалась. Пришли $copLog1"
}
$copLog2 = Join-Path $copLogs "build_bridge_$Config.log"
Info "мост, лог: $copLog2"
if ($Rebuild) { $bt = 'Rebuild' } else { $bt = 'Build' }
if ((Run $msbuild (@((Join-Path $copBridge 'xrBridgeGame.vcxproj'), "/t:$bt", "/p:SolutionDir=$CopSrc\") + $copCommon + @("/flp:LogFile=$copLog2;Verbosity=normal"))) -ne 0) {
    Fail "сборка моста ЗП не удалась. Пришли $copLog2"
}

# ------------------------------------------------------------------------------------------------
Step 'ЗП 1.6: раскладка runtime'

$copBin = Join-Path $CopRuntime 'bin'
New-Item -ItemType Directory -Force $copBin | Out-Null
$copBinOut = Join-Path $CopTree "bin\$Config"
foreach ($f in @('xrEngine.exe', 'xrCPU_Pipe.dll', 'xrRender_R1.dll', 'xrRender_R2.dll', 'xrRender_R3.dll', 'xrRender_R4.dll')) {
    if (-not (Test-Path (Join-Path $copBinOut $f))) { Fail "после сборки нет $copBinOut\$f" }
}
Get-ChildItem $copBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
    Copy-Item -Destination $copBin -Force
Get-ChildItem (Join-Path $CopTree "bin\bridge\$Config") -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
    Copy-Item -Destination $copBin -Force
Copy-Item (Join-Path $libs 'BugTrap\Bin\BugTrap.dll') $copBin -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $CopTree 'sdk\binaries\eax.dll') $copBin -Force -ErrorAction SilentlyContinue
foreach ($n in @('lua.JIT.1.1.4.dll', 'luabind.beta7-devel.rc4.dll', 'OpenAL32.dll')) {
    if (-not (Test-Path (Join-Path $copBin $n))) {
        $found = Get-ChildItem -Path $CopTree -Recurse -File -Filter $n -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($found) { Copy-Item $found.FullName $copBin -Force }
    }
}
if (-not (Test-Path (Join-Path $copBin 'xrGame.dll'))) { Fail 'нет моста xrGame.dll' }
$need = @('d3dx9_43.dll', 'd3dx10_43.dll', 'd3dx11_43.dll', 'D3DCompiler_43.dll') | Where-Object {
    -not (Test-Path (Join-Path (Join-Path $env:WINDIR 'SysWOW64') $_)) -and -not (Test-Path (Join-Path $copBin $_)) }
if ($need) {
    $pkg = Join-Path $Root 'deps\microsoft.dxsdk.d3dx'
    if (-not (Test-Path $pkg)) {
        Info 'DLL D3DX нет в системе — беру из пакета NuGet Microsoft.DXSDK.D3DX (Microsoft)'
        New-Item -ItemType Directory -Force (Split-Path $pkg) | Out-Null
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri 'https://www.nuget.org/api/v2/package/Microsoft.DXSDK.D3DX' -OutFile "$pkg.zip"
            Expand-Archive -Force "$pkg.zip" $pkg
        } catch { Warn "не удалось скачать: $($_.Exception.Message)" }
    }
    foreach ($n in $need) {
        $f = Get-ChildItem $pkg -Recurse -File -Filter $n -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\x86\\' } | Select-Object -First 1
        if ($f) { Copy-Item $f.FullName $copBin -Force; Ok "$n — в bin" } else { Warn "нет ${n}: поставь DirectX End-User Runtime (June 2010) или положи DLL в bin" }
    }
}
Ok "bin: $copBin"

# gamedata: текстуры, модели, уровни, анимации и *.xr — из установленной игры (копия, игра не меняется);
# шейдеры, конфиги, скрипты — оригинальные 1.6.02 из museum\cop-1.6-res (поверх)
$copGamePathFile = Join-Path $CopRuntime 'game_path.txt'
if (-not $CopGame -and (Test-Path $copGamePathFile)) { $CopGame = (Get-Content $copGamePathFile -Raw).Trim() }
if (-not $CopGame -and $Game) {
    $guess = Join-Path (Split-Path $Game) 'Call of Pripyat'
    if (Test-Path (Join-Path $guess 'gamedata\textures')) { $CopGame = $guess }
}
if (-not $CopGame -or -not (Test-Path (Join-Path $CopGame 'gamedata\textures'))) {
    Fail 'нужен каталог игры ЗП с распакованной gamedata: build.bat -CopGame "<каталог Call of Pripyat>" (запомнится)'
}
New-Item -ItemType Directory -Force $CopRuntime | Out-Null
Set-Content -Path $copGamePathFile -Value $CopGame -Encoding UTF8
$copGd = Join-Path $CopRuntime 'gamedata'
New-Item -ItemType Directory -Force $copGd | Out-Null
$src = Join-Path $CopGame 'gamedata'
Info "данные игры: $src (копия; игра не меняется)"
foreach ($f in @('gamemtl.xr', 'lanims.xr', 'particles.xr', 'senvironment.xr', 'shaders.xr', 'shaders_xrlc.xr')) {
    $p = Join-Path $src $f
    if (Test-Path $p) { Copy-Item $p $copGd -Force }
}
foreach ($d in @('textures', 'meshes', 'levels', 'anims')) {
    $p = Join-Path $src $d
    if (Test-Path $p) {
        Info "  $d…"
        $ErrorActionPreference = 'Continue'
        & robocopy $p (Join-Path $copGd $d) /E /XO /MT:16 /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Fail "robocopy $p (код $LASTEXITCODE)" }
        $ErrorActionPreference = 'Stop'
    }
}
foreach ($d in @('shaders', 'configs', 'scripts')) {
    $dst = Join-Path $copGd $d
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Recurse (Join-Path $CopRes "res\gamedata\$d") $dst
}
Ok 'шейдеры, конфиги, скрипты — оригинальные 1.6.02 (museum\cop-1.6-res)'
New-Item -ItemType Directory -Force (Join-Path $CopRuntime 'appdata') | Out-Null

$copFs = @'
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
[IO.File]::WriteAllText((Join-Path $CopRuntime 'fsgame.ltx'), ($copFs -replace "`r?`n", "`r`n"), $Cp1251)
foreach ($d in @('sounds', 'ai', 'spawns')) { New-Item -ItemType Directory -Force (Join-Path $copGd $d) | Out-Null }
Ok "runtime: $CopRuntime"
