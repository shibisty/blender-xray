# Экспонат lost-alpha-dc: движок S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (1.4007, 2018), рендеры xrRender_R1 (R1),
# xrRender_R2 (R2a, R2), xrRender_R3 (R3, DX10), xrRender_R4 (R4, DX11). Подключается из корневого build.ps1
# (dot-source, только явно: -Exhibit lost-alpha-dc): там уже проверены git и Visual Studio, заданы $Root, $Museum,
# $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath, $Cp1251, $LadcGame и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\lost-alpha-dc\engine = xrLil-Batya/lost-alpha-dc-sources-master @ fbb61af (выкладка
# исходников DC; по cvar'ам рендера близки к 1.4007, но чуть старше). Устройство дерева — как у lost-alpha (2014):
# проекты VS2013, своё SDK, выходы на уровень выше корня — museum\lost-alpha-dc\{binaries_release, libraries_release,
# intermediate}. Файлы проектов и код не меняем: compat\xrb.override.props, compat\include, patches\ (только компиляция).
# Ресурсы DC: архивы лежат и в корне игры (gamedata.db*), и внутри gamedata (anims.db0, textures.db0,
# levels\<уровень>.db0 ...). База путей архива — его каталог, $game_data$ сканируется рекурсивно: корневые архивы —
# жёсткими ссылками в runtime\lost-alpha-dc, в gamedata — ссылки на папки игры и жёсткие ссылки на её файлы.

$LdDir     = Join-Path $Museum 'lost-alpha-dc'
$LdTree    = Join-Path $LdDir 'engine'
$LdSrc     = Join-Path $LdTree 'xray-svn-trunk'
$Ld3da     = Join-Path $LdSrc 'xr_3da'
$LdRuntime = Join-Path $Root 'runtime\lost-alpha-dc'
$LdHost    = Join-Path $Root 'hosts\lost-alpha-dc'

function Ld-Junction($link, $target) {
    if (Test-Path $link) {
        $item = Get-Item $link -Force
        if ($item.LinkType -eq 'Junction') { return }
        Fail "$link уже есть и это не ссылка — убери его"
    }
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}

# ------------------------------------------------------------------------------------------------
Step 'Lost Alpha DC: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/lost-alpha-dc/engine'))) -ne 0) { Fail 'git submodule update museum/lost-alpha-dc/engine не удался' }
Reset-Submodule $LdTree

foreach ($p in Get-ChildItem (Join-Path $LdHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $LdTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# afxres.h (MFC) для .rc — как у ТЧ/ЧН
$mfc = Get-ChildItem -Path (Join-Path $vsPath 'VC\Tools\MSVC') -Recurse -Filter 'afxres.h' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $mfc) {
    Get-ChildItem -Path $LdSrc -Recurse -Filter '*.rc' |
        Where-Object { Select-String -Path $_.FullName -Pattern 'afxres\.h' -Quiet } |
        ForEach-Object { Copy-Item (Join-Path $LdHost 'compat\afxres.h') (Join-Path $_.DirectoryName 'afxres.h') -Force }
}

$ldBridge = Join-Path $Ld3da 'xrBridgeGame'
New-Item -ItemType Directory -Force (Join-Path $ldBridge 'common') | Out-Null
Copy-Item -Recurse -Force (Join-Path (Join-Path $LdHost 'xrBridgeGame') '*') $ldBridge
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $ldBridge 'common')
Ok "мост: $ldBridge"

# ------------------------------------------------------------------------------------------------
Step "Lost Alpha DC: сборка ($Config|Win32)"

$ldLogs = Join-Path $LdDir 'intermediate\logs'
New-Item -ItemType Directory -Force $ldLogs | Out-Null
$ldSln = Join-Path $Ld3da 'XR_3DA.sln'
$ldOverride = Join-Path $LdHost 'compat\xrb.override.props'
$ldCommon = @("/p:Configuration=$Config", '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$ldOverride", '/m', '/nologo', '/v:minimal')

$ldLog1 = Join-Path $ldLogs "build_engine_$Config.log"
Info "движок и рендеры, лог: $ldLog1"
$t = @('XR_3DA', 'xrCPU_Pipe', 'xrRender_R1', 'xrRender_R2', 'xrRender_R3', 'xrRender_R4') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
if ((Run $msbuild (@($ldSln, "/t:$($t -join ';')") + $ldCommon + @("/flp:LogFile=$ldLog1;Verbosity=normal"))) -ne 0) {
    Fail "сборка движка Lost Alpha DC не удалась. Пришли $ldLog1"
}
$ldLog2 = Join-Path $ldLogs "build_bridge_$Config.log"
Info "мост, лог: $ldLog2"
if ($Rebuild) { $bt = 'Rebuild' } else { $bt = 'Build' }
if ((Run $msbuild (@((Join-Path $ldBridge 'xrBridgeGame.vcxproj'), "/t:$bt", "/p:SolutionDir=$Ld3da\") + $ldCommon + @("/flp:LogFile=$ldLog2;Verbosity=normal"))) -ne 0) {
    Fail "сборка моста Lost Alpha DC не удалась. Пришли $ldLog2"
}

# ------------------------------------------------------------------------------------------------
Step 'Lost Alpha DC: раскладка runtime'

if ($Config -eq 'Release') { $ldBinOut = Join-Path $LdDir 'binaries_release' } else { $ldBinOut = Join-Path $LdDir 'binaries' }
$ldBin = Join-Path $LdRuntime 'bin'
New-Item -ItemType Directory -Force $ldBin | Out-Null
foreach ($f in @('XR_3DA.exe', 'xrCPU_Pipe.dll', 'xrRender_R1.dll', 'xrRender_R2.dll', 'xrRender_R3.dll', 'xrRender_R4.dll')) {
    if (-not (Test-Path (Join-Path $ldBinOut $f))) { Fail "после сборки нет $ldBinOut\$f" }
}
Get-ChildItem $ldBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
    Copy-Item -Destination $ldBin -Force
Get-ChildItem (Join-Path $LdDir "bridge\$Config") -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
    Copy-Item -Destination $ldBin -Force
if (-not (Test-Path (Join-Path $ldBin 'xrGame.dll'))) { Fail 'нет моста xrGame.dll' }
Ok "bin: $ldBin"

# D3DX9_43, D3DX10_43, D3DCompiler_43 (SDK дерева — June 2010): в Windows их нет без DirectX End-User Runtime
$need = @('d3dx9_43.dll', 'd3dx10_43.dll', 'd3dx11_43.dll', 'D3DCompiler_43.dll') | Where-Object {
    -not (Test-Path (Join-Path (Join-Path $env:WINDIR 'SysWOW64') $_)) -and -not (Test-Path (Join-Path $ldBin $_)) }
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
        if ($f) { Copy-Item $f.FullName $ldBin -Force; Ok "$n — в bin" } else { Warn "нет ${n}: поставь DirectX End-User Runtime (June 2010) или положи DLL в bin" }
    }
}

# игра: каталог установленной Lost Alpha DC (fsgame.ltx, gamedata.db*, bins\)
$ldGamePathFile = Join-Path $LdRuntime 'game_path.txt'
if (-not $LadcGame -and (Test-Path $ldGamePathFile)) { $LadcGame = (Get-Content $ldGamePathFile -Raw).Trim() }
$ldArch = @()
if ($LadcGame) { $ldArch = @(Get-ChildItem $LadcGame -File -Filter 'gamedata.db*' -ErrorAction SilentlyContinue) }
if (-not $LadcGame -or -not $ldArch) {
    Warn 'Движок и мост собраны, но runtime без игры не готов: нужна установленная Lost Alpha Developer''s Cut (1.4007)'
    Warn 'с архивами gamedata.db*: build.bat -Exhibit lost-alpha-dc -LadcGame "<каталог Lost Alpha DC>" (путь запомнится)'
    return
}
New-Item -ItemType Directory -Force $LdRuntime | Out-Null
Set-Content -Path $ldGamePathFile -Value $LadcGame -Encoding UTF8

# DLL рядом с игрой, которых нет в дереве: eax.dll (xrSound импортирует EAX.DLL), wrap_oal.dll (OpenAL)
foreach ($n in @('eax.dll', 'wrap_oal.dll')) {
    if (Test-Path (Join-Path $ldBin $n)) { continue }
    $found = @(Join-Path $LadcGame "bins\$n"; Join-Path $LadcGame "bin\$n"; Join-Path $Museum "cs-1.5\cs\sdk\binaries\$n") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($found) { Copy-Item $found $ldBin -Force } elseif ($n -eq 'eax.dll') { Warn 'нет eax.dll (в bins игры): без неё xrSound.dll не загрузится' }
}

# архивы: база путей архива — его собственный каталог (CLocatorAPI::ProcessArchive: <каталог>\gamedata\...),
# поэтому файлы gamedata.db* должны лежать в runtime\lost-alpha — жёсткие ссылки (тот же диск), иначе символические
foreach ($f in $ldArch) {
    $link = Join-Path $LdRuntime $f.Name
    if (Test-Path $link) { continue }
    try { New-Item -ItemType HardLink -Path $link -Target $f.FullName -ErrorAction Stop | Out-Null }
    catch {
        try { New-Item -ItemType SymbolicLink -Path $link -Target $f.FullName -ErrorAction Stop | Out-Null }
        catch { Fail "не удалось сослаться на $($f.FullName): игра на другом диске, а символические ссылки недоступны (нужен режим разработчика Windows или запуск от администратора)" }
    }
}
Ok "архивы: $($ldArch.Count) ($LadcGame)"

# fsgame.ltx игры (или шаблон установщика из дерева), $app_data_root$ — свой: appdata\ в runtime
$fsSrc = Join-Path $LadcGame 'fsgame.ltx'
if (-not (Test-Path $fsSrc)) { $fsSrc = Join-Path $LdTree 'installer\fsgame_template.ltx' }
$out = New-Object System.Collections.Generic.List[string]
foreach ($l in [IO.File]::ReadAllLines($fsSrc, $Cp1251)) {
    if ($l -match '^\s*\$app_data_root') { $out.Add('$app_data_root$         = false|  false| $fs_root$|            appdata\'); continue }
    $out.Add($l)
}
[IO.File]::WriteAllLines((Join-Path $LdRuntime 'fsgame.ltx'), $out, $Cp1251)

# gamedata игры: папки — ссылками, файлы (архивы anims.db0, textures.db0 ...) — жёсткими ссылками. В levels, textures,
# meshes — свои папки (туда пишет аддон: уровень-подставка, текстуры Blender), внутри — ссылки на подпапки и файлы игры
# (levels\<уровень>.db0 — архивы уровней)
function Ld-FileLink($link, $target) {
    if (Test-Path $link) { return }
    try { New-Item -ItemType HardLink -Path $link -Target $target -ErrorAction Stop | Out-Null }
    catch {
        try { New-Item -ItemType SymbolicLink -Path $link -Target $target -ErrorAction Stop | Out-Null }
        catch { Fail "не удалось сослаться на ${target}: игра на другом диске, а символические ссылки недоступны" }
    }
}
$ldGd = Join-Path $LdRuntime 'gamedata'
New-Item -ItemType Directory -Force $ldGd | Out-Null
$gameGd = Join-Path $LadcGame 'gamedata'
foreach ($d in @('levels', 'textures', 'meshes')) { New-Item -ItemType Directory -Force (Join-Path $ldGd $d) | Out-Null }
if (Test-Path $gameGd) {
    foreach ($d in Get-ChildItem $gameGd -Directory) {
        if ($d.Name -in 'levels', 'textures', 'meshes') {
            foreach ($sd in Get-ChildItem $d.FullName -Directory) { Ld-Junction (Join-Path (Join-Path $ldGd $d.Name) $sd.Name) $sd.FullName }
            foreach ($f in Get-ChildItem $d.FullName -File) { Ld-FileLink (Join-Path (Join-Path $ldGd $d.Name) $f.Name) $f.FullName }
        } else { Ld-Junction (Join-Path $ldGd $d.Name) $d.FullName }
    }
    foreach ($f in Get-ChildItem $gameGd -File) { Ld-FileLink (Join-Path $ldGd $f.Name) $f.FullName }
    Ok "gamedata игры: ссылками из $ldGd"
}
New-Item -ItemType Directory -Force (Join-Path $LdRuntime 'appdata') | Out-Null
Ok "runtime: $LdRuntime"
