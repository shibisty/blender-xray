# Экспонат olr-3.0: движок Oblivion Lost Remake (мод S.T.A.L.K.E.R. на X-Ray 1.0 ТЧ), рендеры xrRender_R1 (R1) и
# xrRender_R2 (R2a, R2), DX9. Подключается из корневого build.ps1 (dot-source, только явно: -Exhibit olr-3.0): там уже
# проверены git и Visual Studio, заданы $Root, $Museum, $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath,
# $Cp1251, $OlrGame и Step/Ok/Info/Warn/Fail/Run/Reset-Submodule.
#
# Исходники: подмодуль museum\olr-3.0 = OLR-xray/OLR-3.0 @ 2905fbd «stable release 25.01.2016» — движок OLR, выложенный
# командой (hi_flyer, Nummer), до их же перевода на x64/VS2015. Проекты VS2010 (v100), Win32; своё SDK в дереве
# (src\3rd party: dxsdk фев. 2007, boost, loki, Xiph, OpenAL, eax). Файлы проектов и код не меняем: настройки нового MSVC —
# hosts\olr-3.0\compat\xrb.override.props. Дерево собиралось с диска X: (subst) — библиотеки импорта переносим в
# <дерево>\libraries свойством, диск X: не нужен.
# Ресурсы: установленная игра OLR (-OlrGame): архивы *.db* — жёсткими ссылками в runtime\olr-3.0, распакованная
# gamedata — ссылками на папки; поверх — gamedata из дерева OLR (шейдеры и конфиги под этот движок).

$OlrTree    = Join-Path $Museum 'olr-3.0'
$OlrXray    = Join-Path $OlrTree 'src\xray'
$OlrRuntime = Join-Path $Root 'runtime\olr-3.0'
$OlrHost    = Join-Path $Root 'hosts\olr-3.0'

function Olr-Link($link, $target) {
    # ссылка на папку (junction) или файл (жёсткая, иначе копия)
    if (Test-Path $link) { return }
    if ((Get-Item $target -Force).PSIsContainer) { New-Item -ItemType Junction -Path $link -Target $target | Out-Null; return }
    try { New-Item -ItemType HardLink -Path $link -Target $target -ErrorAction Stop | Out-Null }
    catch { Copy-Item $target $link -Force }
}

function Olr-Merge($dst, $game, $overlay, $only = $null) {
    # $dst: своя папка; в ней — ссылки на всё из $game, кроме того, что есть в $overlay; файлы $overlay — копиями
    # ($only — имена верхнего уровня $overlay, которые берутся; остальное из $overlay пропускается)
    New-Item -ItemType Directory -Force $dst | Out-Null
    $own = @{}
    if ($overlay -and (Test-Path $overlay)) {
        foreach ($o in Get-ChildItem $overlay -Force) {
            if ($only -and ($only -notcontains $o.Name.ToLower())) { continue }
            $own[$o.Name.ToLower()] = $true
            $d = Join-Path $dst $o.Name
            if ($o.PSIsContainer) {
                $g = $null; if ($game) { $g = Join-Path $game $o.Name; if (-not (Test-Path $g)) { $g = $null } }
                Olr-Merge $d $g $o.FullName
            } else { Copy-Item $o.FullName $d -Force }
        }
    }
    if ($game -and (Test-Path $game)) {
        foreach ($g in Get-ChildItem $game -Force) {
            if ($own.ContainsKey($g.Name.ToLower())) { continue }
            Olr-Link (Join-Path $dst $g.Name) $g.FullName
        }
    }
}

# ------------------------------------------------------------------------------------------------
Step 'OLR: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/olr-3.0'))) -ne 0) { Fail 'git submodule update museum/olr-3.0 не удался' }
Reset-Submodule $OlrTree

foreach ($p in Get-ChildItem (Join-Path $OlrHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $OlrTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# DirectX SDK June 2010 — из дерева ТЧ (как у ЧН): deps\dxsdk_jun2010
$dxSrc = Join-Path $Museum 'soc-1.0\Sources\Externals\DXSDK_Jun2010'
if (-not (Test-Path (Join-Path $dxSrc 'Include\d3dx9.h'))) {
    if ((Run 'git' @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--', 'museum/soc-1.0')) -ne 0) { Fail 'нужен подмодуль museum/soc-1.0 (DirectX SDK June 2010)' }
}
$dx = Join-Path $Root 'deps\dxsdk_jun2010'
Ensure-Junction (Join-Path $dx 'Include') (Join-Path $dxSrc 'Include')
Ensure-Junction (Join-Path $dx 'Lib\x86') (Join-Path $dxSrc 'Lib')
$env:DXSDK_DIR = "$dx\"
Ok "DXSDK_DIR = $env:DXSDK_DIR"

# afxres.h (MFC) для .rc — как у ТЧ/ЧН
$mfc = Get-ChildItem -Path (Join-Path $vsPath 'VC\Tools\MSVC') -Recurse -Filter 'afxres.h' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $mfc) {
    Get-ChildItem -Path $OlrXray -Recurse -Filter '*.rc' |
        Where-Object { Select-String -Path $_.FullName -Pattern 'afxres\.h' -Quiet } |
        ForEach-Object { Copy-Item (Join-Path $OlrHost 'compat\afxres.h') (Join-Path $_.DirectoryName 'afxres.h') -Force }
}

$olrBridge = Join-Path $OlrXray 'xr_3da\xrBridgeGame'
New-Item -ItemType Directory -Force (Join-Path $olrBridge 'common') | Out-Null
Copy-Item -Recurse -Force (Join-Path (Join-Path $OlrHost 'xrBridgeGame') '*') $olrBridge
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $olrBridge 'common')
Ok "мост: $olrBridge"

# ------------------------------------------------------------------------------------------------
Step "OLR: сборка ($Config|Win32)"

$olrLogs = Join-Path $OlrTree 'intermediate\logs'
New-Item -ItemType Directory -Force $olrLogs | Out-Null
$olrSln = Join-Path $OlrXray 'XRay_OLR.sln'
$olrOverride = Join-Path $OlrHost 'compat\xrb.override.props'
$olrCommon = @("/p:Configuration=$Config", '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$olrOverride",
               "/p:XrbOlrRoot=$OlrTree\", '/m', '/nologo', '/v:minimal')

# Lua (LuaJIT -> lua5.1.dll) и luabind — DLL: собираем своим компилятором (CRT и STL у них общие с движком)
$olrLog0 = Join-Path $olrLogs "build_lua_$Config.log"
Info "lua5.1 и luabind, лог: $olrLog0"
$t = @('Lua\LuaJIT', 'Lua\Luabind') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
if ((Run $msbuild (@($olrSln, "/t:$($t -join ';')") + $olrCommon + @("/flp:LogFile=$olrLog0;Verbosity=normal"))) -ne 0) {
    Fail "сборка lua5.1/luabind OLR не удалась. Пришли $olrLog0"
}
$olrLog1 = Join-Path $olrLogs "build_engine_$Config.log"
Info "движок и рендеры, лог: $olrLog1"
$t = @('Game\XR_3DA', 'Game\xrCPU_Pipe', 'Game\xrRender_R1', 'Game\xrRender_R2') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
if ((Run $msbuild (@($olrSln, "/t:$($t -join ';')") + $olrCommon + @("/flp:LogFile=$olrLog1;Verbosity=normal"))) -ne 0) {
    Fail "сборка движка OLR не удалась. Пришли $olrLog1"
}
$olrLog2 = Join-Path $olrLogs "build_bridge_$Config.log"
Info "мост, лог: $olrLog2"
if ($Rebuild) { $bt = 'Rebuild' } else { $bt = 'Build' }
if ((Run $msbuild (@((Join-Path $olrBridge 'xrBridgeGame.vcxproj'), "/t:$bt", "/p:SolutionDir=$OlrXray\") + $olrCommon + @("/flp:LogFile=$olrLog2;Verbosity=normal"))) -ne 0) {
    Fail "сборка моста OLR не удалась. Пришли $olrLog2"
}

# ------------------------------------------------------------------------------------------------
Step 'OLR: раскладка runtime'

$olrBinOut = Join-Path $OlrTree 'binaries'
$olrBin = Join-Path $OlrRuntime 'bin'
New-Item -ItemType Directory -Force $olrBin | Out-Null
foreach ($f in @('XR_3DA.exe', 'xrCPU_Pipe.dll', 'xrRender_R1.dll', 'xrRender_R2.dll', 'lua5.1.dll', 'luabind.dll')) {
    if (-not (Test-Path (Join-Path $olrBinOut $f))) { Fail "после сборки нет $olrBinOut\$f" }
}
# binaries\ в дереве — под git (там же бинарники OLR 2016 г.): берём только свежесобранное + DLL сторонних (OpenAL32, eax)
$fresh = (Get-Item (Join-Path $olrBinOut 'XR_3DA.exe')).LastWriteTime.AddHours(-12)
Get-ChildItem $olrBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' -and
    ($_.LastWriteTime -ge $fresh -or $_.Name -in 'OpenAL32.dll', 'eax.dll', 'wrap_oal.dll') } |
    Copy-Item -Destination $olrBin -Force
Get-ChildItem (Join-Path $OlrTree "bridge\$Config") -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
    Copy-Item -Destination $olrBin -Force
if (-not (Test-Path (Join-Path $olrBin 'xrGame.dll'))) { Fail 'нет моста xrGame.dll' }
Ok "bin: $olrBin"

# D3DX9_43 (DirectX SDK June 2010): в Windows его нет без DirectX End-User Runtime
$need = @('d3dx9_43.dll', 'D3DCompiler_43.dll') | Where-Object {
    -not (Test-Path (Join-Path (Join-Path $env:WINDIR 'SysWOW64') $_)) -and -not (Test-Path (Join-Path $olrBin $_)) }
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
        if ($f) { Copy-Item $f.FullName $olrBin -Force; Ok "$n — в bin" } else { Warn "нет ${n}: поставь DirectX End-User Runtime (June 2010) или положи DLL в bin" }
    }
}

# игра: каталог установленной OLR (fsgame.ltx, архивы *.db* и/или распакованная gamedata). У OLR 2.5 (репак с fixx) вместо
# fsgame.ltx — _bin_olr_\fsolr.ltx (exe пропатчен), пути в нём — от корня игры, как в fsgame.ltx
$olrGamePathFile = Join-Path $OlrRuntime 'game_path.txt'
if (-not $OlrGame -and (Test-Path $olrGamePathFile)) { $OlrGame = (Get-Content $olrGamePathFile -Raw).Trim() }
$olrFs = $null
if ($OlrGame) {
    $olrFs = @((Join-Path $OlrGame 'fsgame.ltx'), (Join-Path $OlrGame '_bin_olr_\fsolr.ltx')) | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $olrFs) {
    Warn 'Движок и мост собраны, но runtime без игры не готов: нужна установленная Oblivion Lost Remake (каталог с fsgame.ltx):'
    Warn 'build.bat -Exhibit olr-3.0 -OlrGame "<каталог OLR>" (путь запомнится)'
    return
}
New-Item -ItemType Directory -Force $OlrRuntime | Out-Null
Set-Content -Path $olrGamePathFile -Value $OlrGame -Encoding UTF8

# архивы: база путей архива — его собственный каталог (CLocatorAPI::ProcessArchive) — ссылки рядом с нашим fsgame.ltx
$olrArch = @(Get-ChildItem $OlrGame -File -Filter '*.db*' -ErrorAction SilentlyContinue)
foreach ($f in $olrArch) {
    $link = Join-Path $OlrRuntime $f.Name
    if (Test-Path $link) { continue }
    try { New-Item -ItemType HardLink -Path $link -Target $f.FullName -ErrorAction Stop | Out-Null }
    catch {
        try { New-Item -ItemType SymbolicLink -Path $link -Target $f.FullName -ErrorAction Stop | Out-Null }
        catch { Fail "не удалось сослаться на $($f.FullName): игра на другом диске, а символические ссылки недоступны (режим разработчика Windows или запуск от администратора)" }
    }
}
Ok "архивы: $($olrArch.Count) ($OlrGame)"

# fsgame.ltx игры, $app_data_root$ — свой (appdata\ в runtime); ключи, которых у игры нет, а у движка дерева есть
# (у OLR 2.5 — $mod_dir$), — из fsgame.ltx дерева
$out = New-Object System.Collections.Generic.List[string]
$keys = @{}
foreach ($l in [IO.File]::ReadAllLines($olrFs, $Cp1251)) {
    if ($l -match '^\s*(\$[^$]+\$)') { $keys[$Matches[1].ToLower()] = $true }
    if ($l -match '^\s*\$app_data_root\$') { $out.Add('$app_data_root$         = false|  false| $fs_root$|            appdata\'); continue }
    $out.Add($l)
}
foreach ($l in [IO.File]::ReadAllLines((Join-Path $OlrTree 'fsgame.ltx'), $Cp1251)) {
    if ($l -match '^\s*(\$[^$]+\$)' -and -not $keys.ContainsKey($Matches[1].ToLower())) { $out.Add($l); Info "fsgame.ltx: + $($Matches[1]) (из дерева)" }
}
[IO.File]::WriteAllLines((Join-Path $OlrRuntime 'fsgame.ltx'), $out, $Cp1251)

# gamedata: игра (ссылками) + из gamedata дерева OLR поверх (копиями) только то, что нужно рендеру: shaders и textures.
# Остальное в дереве (config, scripts, meshes, gamemtl.xr) — игровой контент OLR 3.0 в работе: с конфигами игры он
# расходится (OLR 2.5: «Duplicate section 'wpn_aks74_hud'» — секция в w_ak74.ltx дерева и в другом файле игры).
# levels и textures — свои папки (туда пишет аддон)
$olrGd = Join-Path $OlrRuntime 'gamedata'
$gameGd = Join-Path $OlrGame 'gamedata'
if (-not (Test-Path $gameGd)) { $gameGd = $null }
$olrOverlay = @('shaders', 'textures')
foreach ($o in Get-ChildItem (Join-Path $OlrTree 'gamedata') -Force) {
    # копии прошлых раскладок, которых теперь нет в наложении: снять (rmdir /s не идёт внутрь ссылок на игру)
    $p = Join-Path $olrGd $o.Name
    if (($olrOverlay -contains $o.Name.ToLower()) -or -not (Test-Path $p)) { continue }
    $it = Get-Item $p -Force
    if ($it.LinkType) { $it.Delete() } elseif ($it.PSIsContainer) { cmd /c rmdir /s /q "$p" | Out-Null } else { Remove-Item $p -Force }
}
Olr-Merge $olrGd $gameGd (Join-Path $OlrTree 'gamedata') $olrOverlay
foreach ($d in @('levels', 'textures')) {
    $p = Join-Path $olrGd $d
    if ((Test-Path $p) -and (Get-Item $p -Force).LinkType -eq 'Junction') {
        $target = (Get-Item $p -Force).Target | Select-Object -First 1
        (Get-Item $p -Force).Delete()
        Olr-Merge $p $target $null
    }
    New-Item -ItemType Directory -Force $p | Out-Null
}
New-Item -ItemType Directory -Force (Join-Path $OlrRuntime 'appdata') | Out-Null
Ok "runtime: $OlrRuntime"
