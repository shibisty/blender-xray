# Экспонат lost-alpha: движок S.T.A.L.K.E.R.: Lost Alpha (2014, на базе X-Ray 1.0 с рендерами ЧН/ЗП),
# рендеры xrRender_R1 (R1), xrRender_R2 (R2a, R2), xrRender_R3 (R3, DX10). Подключается из корневого build.ps1
# (dot-source, только явно: -Exhibit lost-alpha): там уже проверены git и Visual Studio, заданы $Root, $Museum,
# $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath, $Cp1251, $LaGame и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\lost-alpha\engine = LVutner/LostAlpha_Engine @ 950d413 (проекты VS2013 v120_xp,
# своё SDK: DirectX SDK June 2010, Xiph, OpenAL, EAX, luabind). Файлы проектов и код не меняем: настройки нового MSVC —
# hosts\lost-alpha\compat\xrb.override.props (ForceImportAfterCppTargets), заголовки совместимости — compat\include.
# Дерево кладёт выходы на уровень выше своего корня: museum\lost-alpha\{binaries_release, libraries_release,
# intermediate} (поэтому подмодуль — во вложенной папке engine\).
# Ресурсы: архивы установленной игры (gamedata.db*) — жёсткими ссылками в runtime\lost-alpha (база путей архива —
# его каталог), распакованная gamedata игры — ссылками на папки; уровень-подставка и текстуры Blender — свои.

$LaDir     = Join-Path $Museum 'lost-alpha'
$LaTree    = Join-Path $LaDir 'engine'
$LaSrc     = Join-Path $LaTree 'xray-svn-trunk'
$La3da     = Join-Path $LaSrc 'xr_3da'
$LaRuntime = Join-Path $Root 'runtime\lost-alpha'
$LaHost    = Join-Path $Root 'hosts\lost-alpha'

function La-Junction($link, $target) {
    if (Test-Path $link) {
        $item = Get-Item $link -Force
        if ($item.LinkType -eq 'Junction') { return }
        Fail "$link уже есть и это не ссылка — убери его"
    }
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}

# ------------------------------------------------------------------------------------------------
Step 'Lost Alpha: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/lost-alpha/engine'))) -ne 0) { Fail 'git submodule update museum/lost-alpha/engine не удался' }
Reset-Submodule $LaTree

foreach ($p in Get-ChildItem (Join-Path $LaHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $LaTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# afxres.h (MFC) для .rc — как у ТЧ/ЧН
$mfc = Get-ChildItem -Path (Join-Path $vsPath 'VC\Tools\MSVC') -Recurse -Filter 'afxres.h' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $mfc) {
    Get-ChildItem -Path $LaSrc -Recurse -Filter '*.rc' |
        Where-Object { Select-String -Path $_.FullName -Pattern 'afxres\.h' -Quiet } |
        ForEach-Object { Copy-Item (Join-Path $LaHost 'compat\afxres.h') (Join-Path $_.DirectoryName 'afxres.h') -Force }
}

$laBridge = Join-Path $La3da 'xrBridgeGame'
New-Item -ItemType Directory -Force (Join-Path $laBridge 'common') | Out-Null
Copy-Item -Recurse -Force (Join-Path (Join-Path $LaHost 'xrBridgeGame') '*') $laBridge
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $laBridge 'common')
Ok "мост: $laBridge"

# ------------------------------------------------------------------------------------------------
Step "Lost Alpha: сборка ($Config|Win32)"

$laLogs = Join-Path $LaDir 'intermediate\logs'
New-Item -ItemType Directory -Force $laLogs | Out-Null
$laSln = Join-Path $La3da 'XR_3DA.sln'
$laOverride = Join-Path $LaHost 'compat\xrb.override.props'
$laCommon = @("/p:Configuration=$Config", '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$laOverride", '/m', '/nologo', '/v:minimal')

$laLog1 = Join-Path $laLogs "build_engine_$Config.log"
Info "движок и рендеры, лог: $laLog1"
$t = @('XR_3DA', 'xrCPU_Pipe', 'xrRender_R1', 'xrRender_R2', 'xrRender_R3') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
if ((Run $msbuild (@($laSln, "/t:$($t -join ';')") + $laCommon + @("/flp:LogFile=$laLog1;Verbosity=normal"))) -ne 0) {
    Fail "сборка движка Lost Alpha не удалась. Пришли $laLog1"
}
$laLog2 = Join-Path $laLogs "build_bridge_$Config.log"
Info "мост, лог: $laLog2"
if ($Rebuild) { $bt = 'Rebuild' } else { $bt = 'Build' }
if ((Run $msbuild (@((Join-Path $laBridge 'xrBridgeGame.vcxproj'), "/t:$bt", "/p:SolutionDir=$La3da\") + $laCommon + @("/flp:LogFile=$laLog2;Verbosity=normal"))) -ne 0) {
    Fail "сборка моста Lost Alpha не удалась. Пришли $laLog2"
}

# ------------------------------------------------------------------------------------------------
Step 'Lost Alpha: раскладка runtime'

if ($Config -eq 'Release') { $laBinOut = Join-Path $LaDir 'binaries_release' } else { $laBinOut = Join-Path $LaDir 'binaries' }
$laBin = Join-Path $LaRuntime 'bin'
New-Item -ItemType Directory -Force $laBin | Out-Null
foreach ($f in @('XR_3DA.exe', 'xrCPU_Pipe.dll', 'xrRender_R1.dll', 'xrRender_R2.dll', 'xrRender_R3.dll')) {
    if (-not (Test-Path (Join-Path $laBinOut $f))) { Fail "после сборки нет $laBinOut\$f" }
}
Get-ChildItem $laBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
    Copy-Item -Destination $laBin -Force
Get-ChildItem (Join-Path $LaDir "bridge\$Config") -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
    Copy-Item -Destination $laBin -Force
if (-not (Test-Path (Join-Path $laBin 'xrGame.dll'))) { Fail 'нет моста xrGame.dll' }
Ok "bin: $laBin"

# D3DX9_43, D3DX10_43, D3DCompiler_43 (SDK дерева — June 2010): в Windows их нет без DirectX End-User Runtime
$need = @('d3dx9_43.dll', 'd3dx10_43.dll', 'D3DCompiler_43.dll') | Where-Object {
    -not (Test-Path (Join-Path (Join-Path $env:WINDIR 'SysWOW64') $_)) -and -not (Test-Path (Join-Path $laBin $_)) }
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
        if ($f) { Copy-Item $f.FullName $laBin -Force; Ok "$n — в bin" } else { Warn "нет ${n}: поставь DirectX End-User Runtime (June 2010) или положи DLL в bin" }
    }
}

# игра: каталог установленной Lost Alpha (fsgame.ltx, gamedata.db*, bins\)
$laGamePathFile = Join-Path $LaRuntime 'game_path.txt'
if (-not $LaGame -and (Test-Path $laGamePathFile)) { $LaGame = (Get-Content $laGamePathFile -Raw).Trim() }
$laArch = @()
if ($LaGame) { $laArch = @(Get-ChildItem $LaGame -File -Filter 'gamedata.db*' -ErrorAction SilentlyContinue) }
if (-not $LaGame -or -not $laArch) {
    Warn 'Движок и мост собраны, но runtime без игры не готов: нужна установленная Lost Alpha (2014, не Developer''s Cut —'
    Warn 'у DC свой, другой движок) с архивами gamedata.db*: build.bat -Exhibit lost-alpha -LaGame "<каталог Lost Alpha>"'
    Warn '(путь запомнится)'
    return
}
New-Item -ItemType Directory -Force $LaRuntime | Out-Null
Set-Content -Path $laGamePathFile -Value $LaGame -Encoding UTF8

# DLL рядом с игрой, которых нет в дереве: eax.dll (xrSound импортирует EAX.DLL), wrap_oal.dll (OpenAL)
foreach ($n in @('eax.dll', 'wrap_oal.dll')) {
    if (Test-Path (Join-Path $laBin $n)) { continue }
    $found = @(Join-Path $LaGame "bins\$n"; Join-Path $LaGame "bin\$n"; Join-Path $Museum "cs-1.5\cs\sdk\binaries\$n") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($found) { Copy-Item $found $laBin -Force } elseif ($n -eq 'eax.dll') { Warn 'нет eax.dll (в bins игры): без неё xrSound.dll не загрузится' }
}

# архивы: база путей архива — его собственный каталог (CLocatorAPI::ProcessArchive: <каталог>\gamedata\...),
# поэтому файлы gamedata.db* должны лежать в runtime\lost-alpha — жёсткие ссылки (тот же диск), иначе символические
foreach ($f in $laArch) {
    $link = Join-Path $LaRuntime $f.Name
    if (Test-Path $link) { continue }
    try { New-Item -ItemType HardLink -Path $link -Target $f.FullName -ErrorAction Stop | Out-Null }
    catch {
        try { New-Item -ItemType SymbolicLink -Path $link -Target $f.FullName -ErrorAction Stop | Out-Null }
        catch { Fail "не удалось сослаться на $($f.FullName): игра на другом диске, а символические ссылки недоступны (нужен режим разработчика Windows или запуск от администратора)" }
    }
}
Ok "архивы: $($laArch.Count) ($LaGame)"

# fsgame.ltx игры (или шаблон установщика из дерева), $app_data_root$ — свой: appdata\ в runtime
$fsSrc = Join-Path $LaGame 'fsgame.ltx'
if (-not (Test-Path $fsSrc)) { $fsSrc = Join-Path $LaTree 'installer\fsgame_template.ltx' }
$out = New-Object System.Collections.Generic.List[string]
foreach ($l in [IO.File]::ReadAllLines($fsSrc, $Cp1251)) {
    if ($l -match '^\s*\$app_data_root') { $out.Add('$app_data_root$         = false|  false| $fs_root$|            appdata\'); continue }
    $out.Add($l)
}
[IO.File]::WriteAllLines((Join-Path $LaRuntime 'fsgame.ltx'), $out, $Cp1251)

# распакованная gamedata игры — ссылками на её папки; levels и textures — свои папки (туда пишет аддон),
# с вложенными ссылками на подпапки игры
$laGd = Join-Path $LaRuntime 'gamedata'
New-Item -ItemType Directory -Force $laGd | Out-Null
$gameGd = Join-Path $LaGame 'gamedata'
foreach ($d in @('levels', 'textures', 'meshes')) { New-Item -ItemType Directory -Force (Join-Path $laGd $d) | Out-Null }
if (Test-Path $gameGd) {
    foreach ($d in Get-ChildItem $gameGd -Directory) {
        if ($d.Name -in 'levels', 'textures', 'meshes') {
            foreach ($s in Get-ChildItem $d.FullName -Directory) { La-Junction (Join-Path (Join-Path $laGd $d.Name) $s.Name) $s.FullName }
        } else { La-Junction (Join-Path $laGd $d.Name) $d.FullName }
    }
    Ok "gamedata игры (распакованная): ссылками из $laGd"
}
New-Item -ItemType Directory -Force (Join-Path $LaRuntime 'appdata') | Out-Null
Ok "runtime: $LaRuntime"
