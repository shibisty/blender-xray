# Билды разработки S.T.A.L.K.E.R. 2002–2003 годов, Win32, DirectX 8 (с 2003 — 9): официальные build-<N> и неофициальные чекпоинты рендера no-<N>.
# Подключается из корневого build.ps1 (dot-source, $DevTag = имя экспоната и тега): там уже проверены git, Visual Studio,
# набор инструментов, заданы $Root, $Config, $Rebuild, $msbuild, $Toolset и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: тег <build|no>-<N> архива VSS (shibisty/xray-vss-archive; -VssArchive — своя копия), только каталоги движка.
# <каталог правок>\0001-*.patch — правки под современный компилятор и файлы, которых в архиве на эту дату нет;
# <каталог правок>\skip.txt — исходники проекта, которых в архиве нет. Проекты VC6 (.dsp) переводит dsp2vcxproj.py (Python 3).
# DirectX 8.1 SDK (октябрь 2001) — archive.org/details/dx81sdk_full (173 МБ, сверка sha256), только заголовки и .lib.
# Билдам 2003 года (Dx9) нужен ещё D3DX9 — пакет NuGet Microsoft.DXSDK.D3DX; общая часть движка у них в отдельной xrCore.dll.
# Мост: своя xrGame.dll (xrBridgeGame, одна на все билды); рендер (в XR_3DA.exe, с марта 2003 — в xrRender_R1.dll) не меняется.
# Ресурсы: из архива билда (-DevArchives — папка с архивами *build_<N>*.7z); его exe и dll не распаковываются.

# Own — каталог правок (у 1097 и 1098 разница в один день, правки одни); Res — чей архив даёт ресурсы;
# Sub — каталог игры внутри архива
$DevTable = @{
    'build-1097' = @{ Own = '1098'; Res = 'build-1097'; Sub = 'game' }
    'build-1098' = @{ Own = '1098'; Res = 'build-1098'; Sub = '' }
    'no-1102'    = @{ Own = '1102'; Res = 'build-1097' }
    'no-1105'    = @{ Own = '1105'; Res = 'build-1114' }
    'no-1125'    = @{ Own = '1125'; Res = 'build-1114' }
    'build-1114' = @{ Own = '1114'; Res = 'build-1114'; Sub = '' }
    'build-1096' = @{ Own = '1096'; Res = 'build-1096'; Sub = '' }
    'no-1109'    = @{ Own = '1109'; Res = 'build-1096' }
    'no-1121'    = @{ Own = '1121'; Res = 'build-1154' }
    # Vc7: с августа 2002 автор ведёт только проект VC7, список исходников — из него
    'no-1139'    = @{ Own = '1139'; Res = 'build-1154'; Vc7 = $true }
    'build-1154' = @{ Own = '1154'; Res = 'build-1154'; Sub = ''; Vc7 = $true }
    'no-1189'    = @{ Own = '1189'; Res = 'build-1154'; Vc7 = $true }
    'no-1212'    = @{ Own = '1212'; Res = 'build-1230'; Vc7 = $true }       # gamedata.xrp билда 1230 — от 25 октября
    'build-1230' = @{ Own = '1230'; Res = 'build-1230'; Sub = ''; Vc7 = $true }
    'build-1233' = @{ Own = '1233'; Res = 'build-1233'; Sub = ''; Vc7 = $true }
    'build-1254' = @{ Own = '1254'; Res = 'build-1265'; Vc7 = $true }       # архив 1254 не сохранился
    'build-1265' = @{ Own = '1265'; Res = 'build-1265'; Sub = ''; Vc7 = $true }
    'no-1277'    = @{ Own = '1277'; Res = 'build-1265'; Vc7 = $true }
    'no-1476'    = @{ Own = '1476'; Res = 'build-1265'; Vc7 = $true }
    # Dx9: проектов VC6 больше нет, рендер — на DirectX 9
    'no-1485'    = @{ Own = '1485'; Res = 'build-1465'; Dx9 = $true }
    'build-1465' = @{ Own = '1465'; Res = 'build-1465'; Sub = ''; Dx9 = $true }
    # рендер — отдельная xrRender_R1.dll, звук — xrSound.dll, с апреля частицы — ParticleDLL.dll; пути ресурсов — в fs.ltx
    'no-1488'     = @{ Own = '1488';     Res = 'build-1465'; Dx9 = $true }
    'no-1468-apr' = @{ Own = '1468-apr'; Res = 'build-1465'; Dx9 = $true }
    'no-1479'     = @{ Own = '1479';     Res = 'build-1465'; Dx9 = $true }
    'no-1490-apr' = @{ Own = '1490-apr'; Res = 'build-1465'; Dx9 = $true }
    # Arc — какой архив брать: у 1469 это .rar с .7z внутри, у 1472 их три, полный — второй
    'build-1469'  = @{ Own = '1469'; Res = 'build-1469'; Sub = ''; Dx9 = $true; Arc = '*build_1469_*.rar' }
    'build-1472'  = @{ Own = '1472'; Res = 'build-1472'; Sub = ''; Dx9 = $true; Arc = '*build_1472_*_2.7z' }
    'no-1490-may' = @{ Own = '1490-may'; Res = 'build-1472'; Dx9 = $true }      # уровни 1475 уже версии 10, майские — ещё 9
    # с июля 2003 столкновения уровня — отдельным файлом; ресурсы 1475 лежат папками, без архива
    'no-1468-jul' = @{ Own = '1468-jul'; Res = 'build-1475'; Dx9 = $true }
    'build-1475'  = @{ Own = '1475'; Res = 'build-1475'; Sub = ''; Dx9 = $true }
    'no-1482'     = @{ Own = '1482'; Res = 'build-1475'; Dx9 = $true }
    'build-1510'  = @{ Own = '1510'; Res = 'build-1510'; Sub = ''; Dx9 = $true; Arc = '*build_1510_*.rar' }
    'build-1512'  = @{ Own = '1512'; Res = 'build-1512'; Sub = ''; Dx9 = $true }
    'build-1537'  = @{ Own = '1537'; Res = 'build-1537'; Sub = ''; Dx9 = $true }
    'build-1558'  = @{ Own = '1558'; Res = 'build-1558'; Sub = ''; Dx9 = $true }
    'build-1569'  = @{ Own = '1569'; Res = 'build-1569'; Sub = ''; Dx9 = $true }
    'build-1580'  = @{ Own = '1580'; Res = 'build-1580'; Sub = ''; Dx9 = $true }
    'no-1595'     = @{ Own = '1595'; Res = 'build-1610'; Dx9 = $true }
    'build-1610'  = @{ Own = '1610'; Res = 'build-1610'; Sub = ''; Dx9 = $true; Lua = $true }       # шейдеры — ещё и сценарии Lua, движок собирается с xrLUA.dll
    'build-1616'  = @{ Own = '1616'; Res = 'build-1616'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1623'  = @{ Own = '1623'; Res = 'build-1623'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1629'  = @{ Own = '1629'; Res = 'build-1629'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1632'  = @{ Own = '1632'; Res = 'build-1632'; Sub = ''; Dx9 = $true; Lua = $true; Arc = '*build_1632_*_2.7z' }       # архивов четыре; во втором все ресурсы — в gamedata.xp0
    'no-1640'     = @{ Own = '1640'; Res = 'build-1851'; Dx9 = $true; Lua = $true; LuaRoot = $true }     # сценарии шейдеров у 1851 уже в shaders\xr1, а срез ищет их в shaders
    'no-1834'     = @{ Own = '1834'; Res = 'build-1851'; Dx9 = $true; Lua = $true; LuaRoot = $true }
    'no-1844'     = @{ Own = '1844-jan'; Res = 'build-1851'; Dx9 = $true; Lua = $true }
    'build-1851'  = @{ Own = '1851'; Res = 'build-1851'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1828'  = @{ Own = '1828'; Res = 'build-1828'; Sub = ''; Dx9 = $true; Lua = $true; Skip = 'gamedata.dogs', 'gamedata\*' }       # всё есть в gamedata.xrp; второй набор, с собаками, рендеру не нужен
    'build-1829'  = @{ Own = '1829'; Res = 'build-1829'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1834'  = @{ Own = '1834-feb'; Res = 'build-1834'; Arc = '*build_1834_*Feb*2.7z'; Sub = ''; Dx9 = $true; Lua = $true; Skip = 'gamedata.old' }     # второй архив: ресурсы в gamedata.xp0; gamedata.old — прежний набор
    'build-1835'  = @{ Own = '1835'; Res = 'build-1835'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1844'  = @{ Own = '1844'; Res = 'build-1844'; Arc = '*build_1844_*.rar'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1849'  = @{ Own = '1849'; Res = 'build-1849'; Arc = '*build_1849_*3.7z'; Sub = ''; Dx9 = $true; Lua = $true }
    'no-1849'     = @{ Own = '1849-mar'; Res = 'build-1849'; Dx9 = $true; Lua = $true }     # ближе по дате билд 1833, но в его архиве нет шейдеров R1
    'no-1828'     = @{ Own = '1828-apr'; Res = 'build-1849'; Dx9 = $true; Lua = $true }
    'no-1840'     = @{ Own = '1840'; Res = 'build-1849'; Dx9 = $true; Lua = $true }
    'no-1853'     = @{ Own = '1853'; Res = 'build-1849'; Dx9 = $true; Lua = $true }
    'build-1833'  = @{ Own = '1833'; Res = 'build-1834-may'; Dx9 = $true; Lua = $true }     # в его архиве нет шейдеров R1
    'build-1834-may' = @{ Own = '1834-may'; Res = 'build-1834-may'; Arc = '*build_1834_*May*.rar'; Sub = ''; Dx9 = $true; Lua = $true }
    'no-1835'     = @{ Own = '1835-jun'; Res = 'build-1842'; Dx9 = $true; Lua = $true }
    'build-1842'  = @{ Own = '1842'; Res = 'build-1842'; Arc = '*build_1842_*1.7z'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1850'  = @{ Own = '1850'; Res = 'build-1850'; Arc = '*build_1850_*.rar'; Sub = 'xray_first\Stalker'; Dx9 = $true; Lua = $true }     # рядом в архиве исходники ресурсов
    'no-1841'     = @{ Own = '1841'; Res = 'build-1865'; Dx9 = $true; Lua = $true }
    'build-1865'  = @{ Own = '1865'; Res = 'build-1865'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1893'  = @{ Own = '1893'; Res = 'build-1893'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1902'  = @{ Own = '1902'; Res = 'build-1902'; Arc = '*build_1902_*1.7z'; Sub = ''; Dx9 = $true; Lua = $true }     # архивов два, ресурсы в них одни
    'build-1911'  = @{ Own = '1911'; Res = 'build-1911'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1917'  = @{ Own = '1917'; Res = 'build-1911'; Dx9 = $true; Lua = $true }     # его архив — показ R2: шейдеров R1 в нём нет
    'build-1925'  = @{ Own = '1925'; Res = 'build-1911'; Dx9 = $true; Lua = $true }     # то же самое
    'build-1935'  = @{ Own = '1935'; Res = 'build-1935'; Sub = ''; Skip = @('gamedata', '*!!!'); Dx9 = $true; Lua = $true }     # gamedata рядом с архивом — мод 2008–2009 годов
    'build-1936'  = @{ Own = '1936'; Res = 'build-1935'; Dx9 = $true; Lua = $true }     # архив билда 1936 повреждён: gamedata.xp0 не распаковывается
    'build-1964'  = @{ Own = '1964'; Res = 'build-1964'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1971'  = @{ Own = '1971'; Res = 'build-1971'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-1994'  = @{ Own = '1994'; Res = 'build-1994'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-2008'  = @{ Own = '2008'; Res = 'build-2008'; Arc = '*build_2008_*.rar'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-2212'  = @{ Own = '2212'; Res = 'build-2212'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-2218'  = @{ Own = '2218'; Res = 'build-2218'; Arc = '*build_2218_*.rar'; Sub = ''; Dx9 = $true; Lua = $true }
    'no-2194'     = @{ Own = '2194'; Res = 'build-2218'; Dx9 = $true; Lua = $true }
    'no-2205-feb' = @{ Own = '2205-feb'; Res = 'build-2205'; Dx9 = $true; Lua = $true }
    'no-2205-mar' = @{ Own = '2205-mar'; Res = 'build-2205'; Dx9 = $true; Lua = $true }
    'build-2205'  = @{ Own = '2205'; Res = 'build-2205'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-2215'  = @{ Own = '2215'; Res = 'build-2215'; Arc = '*build_2215_*.rar'; Sub = 'MODDED.XRAY.ENGINE.BUILD.2215.APR.25.2005'; Dx9 = $true; Lua = $true }
    'build-2217'  = @{ Own = '2217'; Res = 'build-2217'; Sub = ''; Dx9 = $true; Lua = $true }
    'build-2232'  = @{ Own = '2232'; Res = 'build-2232'; Arc = '*build_2232_*.rar'; Sub = ''; Dx9 = $true; Lua = $true; Skip = 'gamedata\sounds' }
    'no-2246'     = @{ Own = '2246'; Res = 'build-2232'; Dx9 = $true; Lua = $true }
    'no-2265'     = @{ Own = '2265'; Res = 'build-2232'; Dx9 = $true; Lua = $true }
    'build-2307'  = @{ Own = '2307'; Res = 'build-2232'; Dx9 = $true; Lua = $true }     # в архиве 2307 нет шрифтов и описания текстур
    'no-2365'     = @{ Own = '2365'; Res = 'build-2571'; Dx9 = $true; Lua = $true }
    'no-2566'     = @{ Own = '2566'; Res = 'build-2571'; Dx9 = $true; Lua = $true }
    'no-2562'     = @{ Own = '2562'; Res = 'build-2571'; Dx9 = $true; Lua = $true }
    'build-2571'  = @{ Own = '2571'; Res = 'build-2571'; Sub = '2006_03_15'; Dx9 = $true; Lua = $true; Skip = '2006_03_15\gamedata.db1' }     # в .db1 только уровни
    'build-2559'  = @{ Own = '2559'; Res = 'build-2559'; Sub = ''; Dx9 = $true; Lua = $true; Skip = 'gamedata\sounds', 'gamedata\levels', 'gamedata\spawns', 'bin' }     # ресурсы папками
    'build-2588'  = @{ Own = '2588'; Res = 'build-2588'; Sub = ''; Dx9 = $true; Lua = $true; Skip = 'Gamedata', 'bin' }     # папка рядом с архивами — только тексты
    'build-2590'  = @{ Own = '2590'; Res = 'build-2588'; Dx9 = $true; Lua = $true }
}
$DevInfo    = $DevTable[$DevTag]
if (-not $DevInfo) { Fail "неизвестный билд разработки: $DevTag" }
$DevBuild   = $DevTag -replace '^\w+-', ''
if ($DevInfo.Own -like "$DevBuild-*") { $DevBuild = $DevInfo.Own }      # номер есть и у билда, и у чекпоинта: различает месяц
$DevHost    = Join-Path $Root 'hosts\build-dev'
$DevOwn     = Join-Path $DevHost $DevInfo.Own
$DevWork    = Join-Path $Root "deps\build-dev\$DevBuild"
$DevSrc     = Join-Path $DevWork 'src'
$DevOut     = Join-Path $DevWork 'out'
$DevRuntime = Join-Path $Root "runtime\$DevTag"
$DevGame    = Join-Path $DevRuntime 'game'

if ($Config -ne 'Release') { Warn "Билд $DevBuild собирается только как Release|Win32 (задано $Config)" }
$py = Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue | Select-Object -First 1 }
if (-not $py) { Fail "для билда $DevBuild нужен Python 3 в PATH (конвертер проектов VC6)" }
$sevenZip = Get-Command 7z -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $sevenZip) { $sevenZip = Join-Path $env:ProgramFiles '7-Zip\7z.exe' }
if (-not (Test-Path $sevenZip)) { Fail "для билда $DevBuild нужен 7-Zip (https://www.7-zip.org): DirectX SDK и архив билда" }

# ------------------------------------------------------------------------------------------------
Step "Билд ${DevBuild}: исходники"

if (-not $VssArchive) { $VssArchive = 'https://github.com/shibisty/xray-vss-archive' }
if (-not (Test-Path (Join-Path $DevSrc '.git'))) {
    New-Item -ItemType Directory -Force $DevWork | Out-Null
    $a = @('-c', 'advice.detachedHead=false', 'clone', '--depth', '1', '--filter=blob:none', '--sparse', '--branch', $DevTag, '-c', 'core.autocrlf=false', $VssArchive, $DevSrc)
    if ((Run 'git' $a) -ne 0) { Fail "не скачались исходники: $VssArchive, тег $DevTag" }
    $dirs = @('xr_3da', 'xrLC', 'Editor/Edit')
    if ($DevInfo.Dx9) { $dirs = @('xr_3da', 'xrCore', 'xrLUA', 'NvTriStrip', 'xrParticles') }
    if ((Run 'git' (@('-C', $DevSrc, 'sparse-checkout', 'set') + $dirs)) -ne 0) { Fail "git sparse-checkout в $DevSrc" }
}
# сброс на исходники тега и правки — только когда правки изменились: иначе движок собирался бы заново каждый раз
$patches = @(Get-ChildItem $DevOwn -Filter '*.patch' | Sort-Object Name)
$stamp = ($patches | ForEach-Object { "$($_.Name) $((Get-FileHash -Algorithm SHA256 $_.FullName).Hash)" }) -join "`n"
$stampFile = Join-Path $DevWork 'patches.txt'
if ($Rebuild -or -not (Test-Path $stampFile) -or ((Get-Content $stampFile -Raw).Trim() -ne $stamp)) {
    if (Test-Path $stampFile) { Remove-Item $stampFile }
    if ((Run 'git' @('-C', $DevSrc, 'reset', '-q', '--hard')) -ne 0) { Fail "git reset в $DevSrc" }
    Run 'git' @('-C', $DevSrc, 'clean', '-q', '-f', '-d') | Out-Null
    foreach ($p in $patches) {
        if ((Run 'git' @('-C', $DevSrc, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
        Ok "правка: $($p.Name)"
    }
    [IO.File]::WriteAllText($stampFile, $stamp)
}
Ok "исходники: $DevSrc"

# ------------------------------------------------------------------------------------------------
Step "Билд ${DevBuild}: DirectX 8.1 SDK"

$dx8 = Join-Path $Root 'deps\dx81sdk'
if (-not (Test-Path (Join-Path $dx8 'include\d3dx8.h')) -or -not (Test-Path (Join-Path $dx8 'lib\d3dx8.lib'))) {
    $dl = Join-Path $Root 'deps\dx81sdk_dl'
    $exe = Join-Path $dl 'dx81sdk_full.exe'
    New-Item -ItemType Directory -Force $dl | Out-Null
    if (-not (Test-Path $exe)) {
        Info 'DirectX 8.1 SDK: скачиваю dx81sdk_full.exe (173 МБ, archive.org)…'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://archive.org/download/dx81sdk_full/dx81sdk_full.exe' -OutFile $exe
    }
    $hash = (Get-FileHash -Algorithm SHA256 $exe).Hash
    if ($hash -ne '73F6791E0AE7F8A1D74F71D8EBE517A79C0CBF03FD344424696FD7A3816D2D02') { Remove-Item $exe; Fail "dx81sdk_full.exe: не тот sha256 ($hash)" }
    # только заголовки и библиотеки — SDK не устанавливается
    if ((Run $sevenZip @('x', '-y', $exe, "-o$dl", 'DXF\DXSDK\include\*', 'DXF\DXSDK\lib\*', '-bso0', '-bsp0')) -ne 0) { Fail 'не распаковался dx81sdk_full.exe' }
    New-Item -ItemType Directory -Force $dx8 | Out-Null
    foreach ($d in @('include', 'lib')) { Move-Item (Join-Path $dl "DXF\DXSDK\$d") $dx8 -Force }
    Remove-Item -Recurse -Force $dl
}
Ok "DirectX 8.1 SDK: $dx8"

$dx9 = $null
if ($DevInfo.Dx9) {
    # d3d9 — в Windows SDK, D3DX9 — в пакете NuGet: свой уже скачанный (кэш NuGet, deps) или с nuget.org
    $pkg = Join-Path $Root 'deps\microsoft.dxsdk.d3dx'
    $dx9 = @((Join-Path $env:USERPROFILE '.nuget\packages\microsoft.dxsdk.d3dx\*\build\native'), (Join-Path $pkg 'build\native')) |
        ForEach-Object { Get-Item $_ -ErrorAction SilentlyContinue } | Where-Object { Test-Path (Join-Path $_.FullName 'include\d3dx9.h') } |
        Select-Object -First 1 -ExpandProperty FullName
    if (-not $dx9) {
        Info 'D3DX9: скачиваю пакет NuGet Microsoft.DXSDK.D3DX (Microsoft)…'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        New-Item -ItemType Directory -Force (Join-Path $Root 'deps') | Out-Null
        Invoke-WebRequest -UseBasicParsing -Uri 'https://www.nuget.org/api/v2/package/Microsoft.DXSDK.D3DX' -OutFile "$pkg.zip"
        Expand-Archive -Force "$pkg.zip" $pkg
        Remove-Item "$pkg.zip"
        $dx9 = Join-Path $pkg 'build\native'
        if (-not (Test-Path (Join-Path $dx9 'include\d3dx9.h'))) { Fail "в пакете Microsoft.DXSDK.D3DX нет d3dx9.h: $pkg" }
    }
    Ok "D3DX9: $dx9"
}

# ------------------------------------------------------------------------------------------------
Step "Билд ${DevBuild}: сборка (Release|Win32)"

New-Item -ItemType Directory -Force $DevOut | Out-Null
$common = @('/p:Configuration=Release', '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:XrbDx8Sdk=$dx8", "/p:OutDir=$DevOut\", '/m', '/nologo', '/v:minimal')
if ($dx9) { $common += "/p:XrbDx9Sdk=$dx9" }
if ($Rebuild) { $target = '/t:Rebuild' } else { $target = '/t:Build' }
$skipArgs = @()
foreach ($l in Get-Content (Join-Path $DevOwn 'skip.txt')) { if ($l.Trim() -and -not $l.StartsWith('#')) { $skipArgs += @('--skip', $l.Trim()) } }
$pipeArgs = @()
if ($DevInfo.Vc7) { $pipeArgs += @('--vc7', (Join-Path $DevSrc 'xr_3da\xrCPU_Pipe\xrCPU_Pipe.vcproj')) }
$luaSkip = $skipArgs        # с ноября 2004 luabind собирается внутри xrLUA
if ($DevInfo.Vc7) { $skipArgs += @('--vc7', (Join-Path $DevSrc 'xr_3da\XR_3DA.vcproj')) }
$props = Join-Path $DevHost 'compat\xrb.dev.props'

function Build-Dev($name, $proj, [string[]] $extra) {
    Info $name
    $log = Join-Path $DevWork "$name.log"
    if ((Run $msbuild (@($proj, $target) + $common + @("/p:IntDir=$DevWork\obj\$name\", "/flp:LogFile=$log;Verbosity=normal;Encoding=UTF-8") + $extra)) -ne 0) {
        Fail "не собрался $name. Пришли $log"
    }
}
function Convert-Dsp($name, $dsp, [string[]] $extra) {
    $proj = Join-Path $DevWork "$name.vcxproj"
    if ((Run $py.Source (@((Join-Path $DevHost 'dsp2vcxproj.py'), (Join-Path $DevSrc $dsp), $proj, '--name', $name, '--props', $props) + $extra)) -ne 0) {
        Fail "не сработал конвертер проектов: $dsp"
    }
    return $proj
}
# с 2003 года есть только проекты VC7, и все модули собираются с xrCore.dll (память, математика, отладка)
if ($DevInfo.Dx9) { $ext = 'vcproj' } else { $ext = 'dsp' }
$libs = @()
if (Test-Path (Join-Path $DevSrc 'xrCore\xrCore.vcproj')) {
    $libs += "/p:XrbSharedInc=$DevSrc\xrCore"
    Build-Dev 'xrCore' (Convert-Dsp 'xrCore' 'xrCore\xrCore.vcproj' @()) $libs
    $libs += "/p:XrbCoreLib=$DevOut\xrCore.lib"
}
# столкновения — отдельная xrCDB.dll с июня 2002 (движок ссылается на неё, поэтому она первая)
if (Test-Path (Join-Path $DevSrc "xr_3da\xrCDB\xrCDB.$ext")) {
    Build-Dev 'xrCDB' (Convert-Dsp 'xrCDB' "xr_3da\xrCDB\xrCDB.$ext" @()) $libs
    $libs += "/p:XrbCdbLib=$DevOut\xrCDB.lib"
}
if (Test-Path (Join-Path $DevSrc 'xr_3da\xrSound\xrSound.vcproj')) {
    Build-Dev 'xrSound' (Convert-Dsp 'xrSound' 'xr_3da\xrSound\xrSound.vcproj' @()) $libs
    $libs += "/p:XrbSoundLib=$DevOut\xrSound.lib"
}
foreach ($l in 'ParticleDLL', 'xrParticles') {       # с апреля 2004 (no-1853) библиотека переписана и зовётся xrParticles
    if (Test-Path (Join-Path $DevSrc "xrParticles\$l.vcproj")) {
        Build-Dev $l (Convert-Dsp $l "xrParticles\$l.vcproj" @()) ($libs | Where-Object { $_ -like '*xrCore*' })
        $libs += "/p:XrbParticlesLib=$DevOut\$l.lib"
    }
}
# Lua — отдельная dll; движок ссылается на неё, когда из неё берёт luabind (список skip.txt)
if ($DevInfo.Lua) {
    Build-Dev 'xrLUA' (Convert-Dsp 'xrLUA' 'xrLUA\xrLUA.vcproj' $luaSkip) ($libs | Where-Object { $_ -like '*xrCore*' })
    $libs += "/p:XrbLuaLib=$DevOut\xrLUA.lib"
}
Build-Dev 'XR_3DA' (Convert-Dsp 'XR_3DA' "xr_3da\XR_3DA.$ext" $skipArgs) $libs
# рендер — своя dll с марта 2003; методы, которые зовёт мост, перечислены в xrRender.def
$renderLib = @()
$DevDll = Test-Path (Join-Path $DevSrc 'xr_3da\xrRender_R1\xrRender_R1.vcproj')
if ($DevDll) {
    Build-Dev 'xrRender_R1' (Convert-Dsp 'xrRender_R1' 'xr_3da\xrRender_R1\xrRender_R1.vcproj' @()) (@("/p:XrbEngineLib=$DevOut\XR_3DA.lib", "/p:XrbRenderDef=$DevOwn\xrRender.def") + $libs)
    $renderLib += "/p:XrbRenderLib=$DevOut\xrRender_R1.lib"
}
Build-Dev 'xrCPU_Pipe' (Convert-Dsp 'xrCPU_Pipe' "xr_3da\xrCPU_Pipe\xrCPU_Pipe.$ext" $pipeArgs) (@("/p:XrbEngineLib=$DevOut\XR_3DA.lib") + ($libs | Where-Object { $_ -like '*xrCore*' }))
Build-Dev 'xrGame' (Join-Path $DevHost 'xrBridgeGame\xrBridgeGame.vcxproj') (@("/p:XrbSrc=$DevSrc\xr_3da", "/p:XrbBuild=$DevBuild", "/p:XrbExhibit=$DevTag", '/p:TargetName=xrGame') + $libs + $renderLib)

# компилятор света (запечённые тени сцены Blender): x64, один на все билды разработки
$lcDir = Join-Path $Root 'tools\xrb_lc'
$lcOut = Join-Path $Root 'runtime\tools'
$lcExe = Join-Path $lcOut 'xrb_lc.exe'
if ($Rebuild -or -not (Test-Path $lcExe) -or (Get-Item $lcExe).LastWriteTime -lt (Get-Item (Join-Path $lcDir 'xrb_lc.cpp')).LastWriteTime) {
    Info 'xrb_lc'
    # инструмент общий: одновременные сборки собирают его каждая у себя, готовый кладут на место
    $lcTmp = Join-Path $DevWork 'obj\xrb_lc'
    New-Item -ItemType Directory -Force $lcOut, $lcTmp | Out-Null
    if ((Run (Join-Path $lcDir 'build.bat') @($lcTmp, (Join-Path $vsPath 'VC\Auxiliary\Build\vcvars64.bat'))) -ne 0) { Fail 'не собрался xrb_lc' }
    for ($i = 1; ; $i++) {
        try { Copy-Item (Join-Path $lcTmp 'xrb_lc.exe') $lcExe -Force; break }
        catch { if ($i -ge 10) { Fail "не записался $lcExe" }; Start-Sleep -Milliseconds 500 }
    }
}
Ok "xrb_lc: $lcExe"

# ------------------------------------------------------------------------------------------------
Step "Билд ${DevBuild}: ресурсы"

$pathFile = Join-Path $Root 'runtime\dev_archives_path.txt'
if (-not $DevArchives -and (Test-Path $pathFile)) { $DevArchives = (Get-Content $pathFile -Raw).Trim() }
# с марта 2003 архивы ресурсов — .xp0, .xp1…, с декабря 2005 — .db0, .db1…; сборка переносит их в packed
function Get-DevPacks($dir) { Get-ChildItem $dir -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^gamedata\.(xp|db).$' } | Sort-Object Name }
function Test-DevPacked($game) { [bool](@(Get-DevPacks $game) + @(Get-DevPacks (Join-Path $game 'packed'))) }
# где у билда настройки и данные: с октября 2002 всё внутри gamedata, раньше system.ltx лежал рядом с data, с ноября 2004 — в gamedata\config
function Get-DevData($game) {
    if (Test-DevPacked $game) { return 'gamedata' }
    foreach ($d in 'gamedata', 'data') { if (Test-Path (Join-Path $game $d)) { return $d } }
    return 'data'
}
function Get-DevLtx($game) {
    foreach ($f in 'gamedata\system.ltx', 'gamedata\config\system.ltx', 'system.ltx') { if (Test-Path (Join-Path $game $f)) { return (Join-Path $game $f) } }
}
# с декабря 2002 настройки могут быть только внутри gamedata.xrp
function Test-DevGame($game) { (Get-DevLtx $game) -or (Test-Path (Join-Path $game 'gamedata.xrp')) -or (Test-DevPacked $game) }
# ресурсы билда $tag из его архива -> runtime\<tag>\game
function Expand-DevGame($tag) {
    $game = Join-Path $Root "runtime\$tag\game"
    if (Test-DevGame $game) { return $game }
    $n = $tag -replace '^\w+-', ''
    $sub = $DevTable[$tag].Sub
    $arc = $null
    if ($DevArchives -and (Test-Path $DevArchives)) {
        $mask = $DevTable[$tag].Arc; if (-not $mask) { $mask = "*build_${n}_*.7z" }
        $arc = Get-ChildItem $DevArchives -File -Filter $mask | Select-Object -First 1
    }
    if (-not $arc) { Fail "нужен архив билда ${n}: build.bat -Exhibit $DevTag -DevArchives `"<папка с XRay_Engine_build_${n}_*.7z>`" (запомнится)" }
    New-Item -ItemType Directory -Force $game | Out-Null
    # общий файл: одновременные сборки не должны писать его все сразу
    if (-not (Test-Path $pathFile) -or "$(Get-Content $pathFile -Raw)".Trim() -ne $DevArchives) { Set-Content -Path $pathFile -Value $DevArchives -Encoding UTF8 }
    Info "распаковка $($arc.FullName)…"
    if ($sub) { $to = Join-Path $Root "runtime\$tag\unpack" } else { $to = $game }
    $nested = $null
    if ($arc.Extension -eq '.rar') {
        $nested = Join-Path $Root "runtime\$tag\nested"
        if ((Run $sevenZip @('e', '-y', $arc.FullName, "-o$nested", '*.7z', '-r', '-bso0', '-bsp0')) -ne 0) { Fail "не распаковался $($arc.FullName)" }
        $in = Get-ChildItem $nested -File -Filter '*.7z' -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 1      # у 1469 рядом лежит маленькая заплатка
        if ($in) { $arc = $in } else { $nested = $null }      # у 2215 файлы лежат прямо в .rar
    }
    $a = @('x', '-y', $arc.FullName, "-o$to", '-xr!*.exe', '-xr!*.dll', '-xr!*.mdmp', '-bso0', '-bsp0')
    if ($sub) { $a += "$sub\*" }
    foreach ($x in $DevTable[$tag].Skip) { if ($x) { $a += "-x!$x" } }
    if ((Run $sevenZip $a) -ne 0) { Fail "не распаковался $($arc.FullName)" }
    if ($nested) { Remove-Item -Recurse -Force $nested }
    if ($sub) {
        Get-ChildItem (Join-Path $to $sub) -Force | Move-Item -Destination $game -Force
        Remove-Item -Recurse -Force $to
    }
    # user.ltx пишет аддон при каждом запуске; настройки разработчиков остаются рядом
    if (Test-Path (Join-Path $game 'user.ltx')) { Move-Item (Join-Path $game 'user.ltx') (Join-Path $game 'user_original.ltx') -Force }
    if (-not (Test-DevGame $game)) { Fail "в $game нет system.ltx: не тот архив?" }
    $ltx = Get-DevLtx $game
    if ($ltx) {
        # system.ltx билда 1233 в архиве дополнен нулями: с ними разбор настроек выходит за конец файла
        $bytes = [IO.File]::ReadAllBytes($ltx); $n = $bytes.Length
        while ($n -and $bytes[$n - 1] -eq 0) { $n-- }
        if ($n -lt $bytes.Length) { [Array]::Resize([ref]$bytes, $n); [IO.File]::WriteAllBytes($ltx, $bytes) }
    }
    New-Item -ItemType Directory -Force (Join-Path $game (Get-DevData $game)) | Out-Null      # всё может быть в data.xrp; сюда аддон пишет текстуры
    return $game
}
$res = Expand-DevGame $DevInfo.Res
if ($DevInfo.Res -ne $DevTag -and (Test-DevPacked $res)) {
    # соседний билд целиком в архивах .xp?: вторые ссылки на те же файлы
    $packed = Join-Path $DevGame 'packed'
    New-Item -ItemType Directory -Force $packed | Out-Null
    foreach ($xp in @(Get-DevPacks (Join-Path $res 'packed')) + @(Get-DevPacks $res)) {
        if (-not (Test-Path (Join-Path $packed $xp.Name))) { New-Item -ItemType HardLink -Path (Join-Path $packed $xp.Name) -Target $xp.FullName | Out-Null }
    }
} elseif ($DevInfo.Res -ne $DevTag -and $DevDll -and -not (Test-Path (Join-Path $res 'gamedata.xrp'))) {
    # соседний билд лежит папками: они — ссылками, а в textures аддон пишет текстуры сцены, поэтому сама она своя
    $from = Join-Path $res 'gamedata'; $to = Join-Path $DevGame 'gamedata'
    New-Item -ItemType Directory -Force (Join-Path $to 'textures') | Out-Null
    foreach ($d in Get-ChildItem $from -Directory) { if ($d.Name -ne 'textures') { Ensure-Junction (Join-Path $to $d.Name) $d.FullName } }
    foreach ($d in Get-ChildItem (Join-Path $from 'textures') -Directory) { if ($d.Name -ne 'xrb') { Ensure-Junction (Join-Path $to "textures\$($d.Name)") $d.FullName } }
    foreach ($s in '', 'textures\') { Get-ChildItem (Join-Path $from $s) -File | Copy-Item -Destination (Join-Path $to $s) -Force }
} elseif ($DevInfo.Res -ne $DevTag) {
    # чекпоинт без своего архива: data — ссылкой на ресурсы соседнего билда, библиотека шейдеров — в формате этой даты
    New-Item -ItemType Directory -Force $DevGame | Out-Null
    $data = Get-DevData $res
    if ($data -eq 'gamedata') {
        # настройки и библиотеки — внутри gamedata, остальное — в gamedata.xrp
        $from = Join-Path $res $data; $to = Join-Path $DevGame $data
        New-Item -ItemType Directory -Force $to | Out-Null
        # чего нет рядом, то движок возьмёт из gamedata.xrp сам
        foreach ($f in @('system.ltx', 'particles.xr')) { if (Test-Path (Join-Path $from $f)) { Copy-Item (Join-Path $from $f) $to -Force } }
    } else {
        $from = $res; $to = $DevGame
        foreach ($f in @('system.ltx', 'startup.ltx', 'particles.xr')) { Copy-Item (Join-Path $from $f) $to -Force }
        # билд целиком в data.xrp: папка data пустая, и у чекпоинта своя — иначе хосты писали бы текстуры сцены в одну
        if (Get-ChildItem (Join-Path $res 'data') | Where-Object { $_.Name -ne 'textures' }) { Ensure-Junction (Join-Path $DevGame 'data') (Join-Path $res 'data') }
        else { New-Item -ItemType Directory -Force (Join-Path $DevGame 'data') | Out-Null }
    }
    $xrp = Join-Path $res "$data.xrp"                     # с июня 2002 ресурсы в архиве: вторая ссылка на тот же файл
    if ((Test-Path $xrp) -and -not (Test-Path (Join-Path $DevGame "$data.xrp"))) { New-Item -ItemType HardLink -Path (Join-Path $DevGame "$data.xrp") -Target $xrp | Out-Null }
    # библиотека шейдеров, а с 2003 года и программы .vs (их D3DX читает с диска, мимо архива) — внутри gamedata.xrp
    if (-not (Test-Path (Join-Path $from 'shaders.xr'))) {
        $from = Join-Path $DevWork 'res'
        if ((Run $py.Source @((Join-Path $DevHost 'xrp.py'), $xrp, $from, 'shaders.xr', 'shaders')) -ne 0) { Fail "не распаковались шейдеры из $xrp" }
    }
    if ($DevInfo.Dx9 -and (Test-Path (Join-Path $from 'shaders'))) {
        New-Item -ItemType Directory -Force (Join-Path $to 'shaders') | Out-Null
        Copy-Item (Join-Path $from 'shaders\*.vs') (Join-Path $to 'shaders') -Force
        # с апреля 2003 у программ R1 приставка r1_, а матрицы зовутся m_W и m_VP; сами программы те же
        if (Test-Path (Join-Path $DevSrc 'xr_3da\xrRender_R1\Blender_tree.cpp')) {
            foreach ($f in Get-ChildItem (Join-Path $from 'shaders') -Filter '*.vs') {
                $vs = [IO.File]::ReadAllText($f.FullName) -creplace '\bm_m2w\b', 'm_W' -creplace '\bm_w2v2p\b', 'm_VP'
                [IO.File]::WriteAllText((Join-Path $to "shaders\r1_$($f.Name)"), $vs)
            }
        }
    }
    $make = Join-Path $DevOwn 'make_shaders.py'
    if (-not (Test-Path $make)) { Copy-Item (Join-Path $from 'shaders.xr') $to -Force }        # формат тот же
    elseif ((Run $py.Source @($make, (Join-Path $from 'shaders.xr'), (Join-Path $to 'shaders.xr'))) -ne 0) { Fail 'не собралась библиотека шейдеров' }
}
Ok "ресурсы: $DevGame"

if ($DevDll) {
    # пути ресурсов — в fs.ltx; архив теперь .xp0 и берётся только из папки с обходом вглубь, путь к которой без точек.
    # Папку, которой нет на диске, движок не примет, даже если она есть в архиве
    $to = Join-Path $DevGame 'gamedata'
    $packed = Join-Path $DevGame 'packed'
    New-Item -ItemType Directory -Force $packed, $to | Out-Null
    $xrp = Join-Path $DevGame 'gamedata.xrp'               # чекпоинт: ссылка на архив билда 1465
    if (Test-Path $xrp) { Move-Item $xrp (Join-Path $packed 'gamedata.xp0') -Force }
    Get-DevPacks $DevGame | Move-Item -Destination $packed -Force
    Ensure-Junction (Join-Path $packed 'gamedata') $to
    # настройки и описания шрифтов движок читает только с диска
    foreach ($xp in Get-DevPacks $packed) {
        if ((Run $py.Source @((Join-Path $DevHost 'xrp.py'), $xp.FullName, $to, '*.ltx', '*.ini')) -ne 0) { Fail 'не распаковались настройки (*.ltx, *.ini)' }
    }
    # чекпоинт 1595 играет ещё .wav, а в ресурсах соседнего билда звуки уже .ogg
    $make = Join-Path $DevOwn 'make_sounds.py'
    if ((Test-Path $make) -and (Run $py.Source @($make, (Join-Path $packed 'gamedata.xp0'), $to)) -ne 0) { Fail 'не сделались звуки' }
    # в архивах 1616, 1629 и 1632 нет текстуры шума, а её требует постобработка
    $xp0 = Join-Path $packed 'gamedata.xp0'
    $packs = @(Get-DevPacks $packed | ForEach-Object { $_.FullName })
    if ($packs -and $DevInfo.Lua -and (Run $py.Source (@((Join-Path $DevHost 'make_noise.py'), $to) + $packs)) -ne 0) { Fail 'не сделались недостающие текстуры' }
    # в ресурсах соседнего билда нет файлов, которые чекпоинту уже нужны
    $make = Join-Path $DevOwn 'make_data.py'
    if ((Test-Path $make) -and (Run $py.Source @($make, $xp0, $to)) -ne 0) { Fail 'не сделались недостающие файлы' }
    if ($DevInfo.LuaRoot) {
        $tmp = Join-Path $DevWork 'res'
        if ((Run $py.Source @((Join-Path $DevHost 'xrp.py'), $xp0, $tmp, 'shaders')) -ne 0) { Fail "не распаковались шейдеры из $xp0" }
        New-Item -ItemType Directory -Force (Join-Path $to 'shaders') | Out-Null
        Copy-Item (Join-Path $tmp 'shaders\xr1\*.s') (Join-Path $to 'shaders') -Force
    }
    foreach ($d in @('ai', 'config', 'levels', 'meshes', 'shaders', 'sounds', 'textures')) { New-Item -ItemType Directory -Force (Join-Path $to $d) | Out-Null }
    # движок не запускается с пустым списком уровней (2559: они лежат папками и не распаковываются): пустышка, её никто не открывает
    if (-not $packs -and -not (Get-ChildItem (Join-Path $to 'levels'))) {
        $none = Join-Path $to 'levels\none'; New-Item -ItemType Directory -Force $none | Out-Null
        foreach ($f in @('level', 'level.ltx', 'level.cform')) { New-Item -ItemType File -Force (Join-Path $none $f) | Out-Null }
        [IO.File]::WriteAllBytes((Join-Path $none 'level.geom'), [byte[]](9,0,0,0, 4,0,0,0, 0,0,0,0, 10,0,0,0, 4,0,0,0, 0,0,0,0))      # fsL_VB и fsL_IB, в каждом ноль буферов
    }
    foreach ($d in @('logs', 'savedgames', 'screenshots')) { New-Item -ItemType Directory -Force (Join-Path $DevGame $d) | Out-Null }
    # с октября 2004 (билд 1935) движок ищет эти пути в fsgame.ltx
    $fsName = if (Select-String -Path (Join-Path $DevSrc 'xrCore\LocatorAPI.cpp') -SimpleMatch 'fsgame.ltx' -Quiet) { 'fsgame.ltx' } else { 'fs.ltx' }
    Copy-Item (Join-Path $DevHost 'fs.ltx') (Join-Path $DevGame $fsName) -Force
}

$DevBin = Join-Path $DevRuntime 'bin'
New-Item -ItemType Directory -Force $DevBin, (Join-Path $DevGame 'appdata') | Out-Null
if ($DevInfo.Dx9) { New-Item -ItemType Directory -Force (Join-Path $DevGame 'logs') | Out-Null }      # без папки журнала движок сразу выходит
$need = @('XR_3DA.exe', 'xrCPU_Pipe.dll', 'xrGame.dll')
foreach ($l in 'xrCDB', 'xrCore', 'xrSound', 'ParticleDLL', 'xrParticles', 'xrLUA', 'xrRender_R1') { if (($libs + $renderLib) -like "*\$l.lib") { $need += "$l.dll" } }
foreach ($f in $need + @('XR_3DA.pdb', 'xrCore.pdb', 'xrRender_R1.pdb', 'xrGame.pdb')) {
    $p = Join-Path $DevOut $f
    if (Test-Path $p) { Copy-Item $p $DevBin -Force } elseif ($f -in $need) { Fail "после сборки нет $p" }
}
if ($dx9 -and -not (Test-Path (Join-Path $env:WINDIR 'SysWOW64\d3dx9_43.dll'))) {
    Get-ChildItem $dx9 -Recurse -File | Where-Object { $_.Name -in 'd3dx9_43.dll', 'D3DCompiler_43.dll' -and $_.FullName -match '\\x86\\' } | Copy-Item -Destination $DevBin -Force
}
Ok "хост: $DevBin\XR_3DA.exe"
