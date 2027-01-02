<#
.SYNOPSIS
  Сборка хостов музея X-Ray одной командой на Visual Studio 2022+: ТЧ 1.0 (R1/R2) и ЧН 1.5 (R1/R2/R2.5/R3).

.DESCRIPTION
  1. Проверяет git и Visual Studio 2022 (или новее) с C++ (MSBuild; набор v143, а без него — самый новый: VS2026 — v145).
  2. Исходники — подмодули git (коммиты закреплены в этом репозитории):
       museum\soc-1.0       — xrmodder/x-ray: исходники GSC 1.0007rc1, переведённые на VS2022 (v143, Win32),
                              со своими зависимостями (DirectX SDK Aug2007 + Jun2010, boost, Xiph, OpenAL...)
                              в Sources\Externals. Код рендеров совпадает с GSC (сверка — doc\soc-1.0.md).
       museum\soc-1.0-gsc   — OpenXRay/xray, коммит GSC ff6e880: шейдеры и конфиги (trunk\resources),
                              оригинал для сверки и xrLC для запекания.
     Каждый запуск: submodule update + сброс правок (reset --hard, clean), Output\ не трогается.
  3. Накладывает свои правки (hosts\soc-1.0\patches) и кладёт мост xrBridgeGame в дерево.
  4. Собирает xrEngine.exe, xrRender_R1.dll, xrRender_R2.dll (+ зависимости) и мост (xrGame.dll).
  5. Раскладывает runtime\soc-1.0: bin\, gamedata\, fsgame.ltx, appdata\.
     С -Game <каталог игры ТЧ> копирует из её распакованной gamedata то, что нужно рендеру (shaders.xr,
     gamemtl.xr, частицы, текстуры, уровни, модели, конфиги); игра не меняется. Шейдеры HLSL — всегда из GSC
     (под этот движок). Без игры — только шейдеры и конфиги GSC.

  ЗП 1.6.02 (-Exhibit cop-1.6): hosts\cop-1.6\build.ps1 — museum\cop-1.6 (OpenXRay/xray-16 @ 8030188), ресурсы —
  оригинальные шейдеры/конфиги (museum\cop-1.6-res @ 0d00ac8) + текстуры и уровни игры (-CopGame).
  ЧН 1.5 (-Exhibit cs-1.5): hosts\cs-1.5\build.ps1 — подмодуль museum\cs-1.5 (OpenXRay/xray-15 @ 1d76182),
  ресурсы — из архивов установленной игры (-CsGame).
  OpenXRay (-Exhibit openxray, только явно, в «all» не входит): hosts\openxray\build.ps1 — museum\openxray
  (OpenXRay/xray-16 dev @ e973013, x64, R4/GL), данные — из runtime\cop-1.6 (сначала соберите cop-1.6).
  Lost Alpha (-Exhibit lost-alpha, только явно): hosts\lost-alpha\build.ps1 — museum\lost-alpha\engine
  (LVutner/LostAlpha_Engine @ 950d413, R1/R2/R3), ресурсы — архивы установленной игры (-LaGame).
  Lost Alpha DC (-Exhibit lost-alpha-dc, только явно): hosts\lost-alpha-dc\build.ps1 — museum\lost-alpha-dc\engine
  (xrLil-Batya/lost-alpha-dc-sources-master @ fbb61af, R1/R2/R3/R4), ресурсы — установленная DC 1.4007 (-LadcGame).
  IX-Ray (-Exhibit ixray-1.6, только явно): hosts\ixray-1.6\build.ps1 — museum\ixray-1.6 (ixray-team/ixray-1.6-stcop
  @ r1.3.5, x64, CMake, R1/R2/R4), ресурсы — gamedata IX-Ray поверх распакованной gamedata ЗП (-CopGame).
  OGSR (-Exhibit ogsr-soc / ogsr-cop, только явно): hosts\ogsr\build.ps1 — museum\ogsr-soc (OGSR/OGSR-Engine main
  @ 68fbac8, данные ТЧ: -Game) и museum\ogsr-cop (main_cop_cs @ e5c1798, данные ЗП: -CopGame), x64, R4; внешние
  компоненты закреплены в hosts\ogsr\components.txt (deps\ogsr, около 1,5 ГБ).
  X-Ray Monolith (-Exhibit monolith, только явно): hosts\monolith\build.ps1 — museum\monolith (themrdemonized/xray-monolith
  master @ 028ccf5, движок Anomaly 1.5.3, x64, R4), ресурсы — установленная Anomaly 1.5.3 (-AnomalyGame).
  funnystalker (-Exhibit funnystalker, только явно): hosts\funnystalker\build.ps1 — museum\funnystalker (shibisty/funnystalker
  mm @ 1da6d33, xray-1.7, x64, RendererNG с трассировкой пути, DX12; нужны Python 3 и видеокарта с DXR), ресурсы —
  распакованная gamedata ЗП (-CopGame).
  OLR (-Exhibit olr-3.0, только явно): hosts\olr-3.0\build.ps1 — museum\olr-3.0 (OLR-xray/OLR-3.0 @ 2905fbd,
  R1/R2), ресурсы — установленная Oblivion Lost Remake (-OlrGame).
  Билды разработки 2002 года (-Exhibit build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632; только явно): hosts\build-dev\build.ps1 — движок
  из архива VSS (тег с тем же именем), Win32, DirectX 8; нужны Python 3 и 7-Zip; ресурсы — из архива билда (-DevArchives
  <папка с .7z>), у неофициальных — из соседнего: no-1102 из 1097, no-1105 и no-1125 из 1114.
  X-Ray 2.0 (-Exhibit xray-2.0, только явно): hosts\xray-2.0\build.ps1 — museum\xray-2.0 (tsnest/xray-2-2011 @ 1795aa3,
  x64, DX11; нужны Python 3 и 7-Zip), ресурсы — из архива прототипа S.T.A.L.K.E.R. 2 от 7.12.2011 (-Xr2Archive).

.EXAMPLE
  build.bat
  build.bat -Exhibit cs-1.5 -CsGame "C:\games\stalker\Clear Sky"
  build.bat -Exhibit openxray
  build.bat -Exhibit lost-alpha -LaGame "C:\games\Lost Alpha"
  build.bat -Exhibit lost-alpha-dc -LadcGame "C:\games\Lost Alpha DC"
  build.bat -Exhibit ixray-1.6 -CopGame "C:\games\stalker\Call of Pripyat"
  build.bat -Exhibit ogsr-soc,ogsr-cop
  build.bat -Exhibit monolith -AnomalyGame "C:\games\Anomaly"
  build.bat -Exhibit funnystalker -CopGame "C:\games\stalker\Call of Pripyat"
  build.bat -Exhibit olr-3.0 -OlrGame "C:\games\OLR"
  build.bat -Exhibit build-1097,build-1098,no-1102,no-1105,no-1125,build-1114,build-1096,no-1109,no-1121,no-1139,build-1154,no-1189,no-1212,build-1230,build-1233,build-1254,build-1265,no-1277,no-1476,no-1485,build-1465,no-1488,no-1468-apr,no-1479,no-1490-apr,build-1469,build-1472,no-1490-may,no-1468-jul,build-1475,no-1482,build-1510,build-1512,build-1537,build-1558,build-1569,build-1580,no-1595,build-1610,build-1616,build-1623,build-1629,build-1632,no-1640,no-1834,no-1844,build-1851,build-1828,build-1829,build-1834,build-1835,build-1844,build-1849,no-1849,no-1828,no-1840,no-1853,build-1833,build-1834-may,no-1835,build-1842,build-1850,no-1841,build-1865,build-1893,build-1902,build-1911,build-1917,build-1925,build-1935,build-1936,build-1964,build-1971,build-1994,build-2008,build-2212,build-2218,no-2194,no-2205-feb,no-2205-mar,build-2205,build-2215,build-2217,build-2232,no-2246,no-2265,build-2307,no-2365,no-2566,no-2562,build-2571,build-2559,build-2588,build-2590 -DevArchives "D:\stalker builds"
  build.bat -Exhibit xray-2.0 -Xr2Archive "D:\S.T.A.L.K.E.R. 2 (Dec 7, 2011 prototype).7z"
  build.bat -Config Mixed
#>
[CmdletBinding()]
param(
    [ValidateSet('Release', 'Mixed', 'Debug')] [string] $Config = 'Release',
    [switch] $NoFetch,
    [switch] $Rebuild,
    # каталог установленной игры ТЧ (где gamedata\shaders.xr); запоминается в runtime\soc-1.0\game_path.txt
    [string] $Game = '',
    # каталог установленной игры ЧН (fsgame.ltx, resources\*.db); запоминается в runtime\cs-1.5\game_path.txt
    [string] $CsGame = '',
    # каталог игры ЗП с распакованной gamedata; запоминается в runtime\cop-1.6\game_path.txt
    [string] $CopGame = '',
    # каталог установленной Lost Alpha (gamedata.db*, fsgame.ltx); запоминается в runtime\lost-alpha\game_path.txt
    [string] $LaGame = '',
    # каталог установленной Lost Alpha DC (gamedata.db*, fsgame.ltx); запоминается в runtime\lost-alpha-dc\game_path.txt
    [string] $LadcGame = '',
    # каталог установленной Anomaly 1.5.3 (bin\, db\, fsgame.ltx); запоминается в runtime\monolith\game_path.txt
    [string] $AnomalyGame = '',
    # каталог установленной Oblivion Lost Remake (fsgame.ltx); запоминается в runtime\olr-3.0\game_path.txt
    [string] $OlrGame = '',
    # архив прототипа «S.T.A.L.K.E.R. 2 (Dec 7, 2011 prototype).7z»; запоминается в runtime\xray-2.0\archive_path.txt
    [string] $Xr2Archive = '',
    # папка с архивами билдов разработки (XRay_Engine_build_1098_*.7z); запоминается в runtime\dev_archives_path.txt
    [string] $DevArchives = '',
    # архив VSS с исходниками билдов: своя копия вместо github.com/shibisty/xray-vss-archive
    [string] $VssArchive = '',
    # какие экспонаты собирать (openxray, lost-alpha, lost-alpha-dc, ixray-1.6, ogsr-soc, ogsr-cop, monolith, funnystalker, olr-3.0 и xray-2.0 — только явно: свои зависимости, несколько ГБ)
    [string[]] $Exhibit = @('all')
)

# build.bat запускает скрипт через -File: список через запятую приходит одной строкой, поэтому имена проверяются здесь
$ExhibitNames = @('all', 'soc-1.0', 'cs-1.5', 'cop-1.6', 'openxray', 'lost-alpha', 'lost-alpha-dc', 'ixray-1.6', 'ogsr-soc', 'ogsr-cop', 'monolith', 'funnystalker', 'olr-3.0', 'build-1097', 'build-1098', 'no-1102', 'no-1105', 'no-1125', 'build-1114', 'build-1096', 'no-1109', 'no-1121', 'no-1139', 'build-1154', 'no-1189', 'no-1212', 'build-1230', 'build-1233', 'build-1254', 'build-1265', 'no-1277', 'no-1476', 'no-1485', 'build-1465', 'no-1488', 'no-1468-apr', 'no-1479', 'no-1490-apr', 'build-1469', 'build-1472', 'no-1490-may', 'no-1468-jul', 'build-1475', 'no-1482', 'build-1510', 'build-1512', 'build-1537', 'build-1558', 'build-1569', 'build-1580', 'no-1595', 'build-1610', 'build-1616', 'build-1623', 'build-1629', 'build-1632', 'no-1640', 'no-1834', 'no-1844', 'build-1851', 'build-1828', 'build-1829', 'build-1834', 'build-1835', 'build-1844', 'build-1849', 'no-1849', 'no-1828', 'no-1840', 'no-1853', 'build-1833', 'build-1834-may', 'no-1835', 'build-1842', 'build-1850', 'no-1841', 'build-1865', 'build-1893', 'build-1902', 'build-1911', 'build-1917', 'build-1925', 'build-1935', 'build-1936', 'build-1964', 'build-1971', 'build-1994', 'build-2008', 'build-2212', 'build-2218', 'no-2194', 'no-2205-feb', 'no-2205-mar', 'build-2205', 'build-2215', 'build-2217', 'build-2232', 'no-2246', 'no-2265', 'build-2307', 'no-2365', 'no-2566', 'no-2562', 'build-2571', 'build-2559', 'build-2588', 'build-2590', 'xray-2.0')
$Exhibit = @($Exhibit | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
foreach ($e in $Exhibit) {
    if ($ExhibitNames -notcontains $e) { Write-Host "Нет такого экспоната: $e. Есть: $($ExhibitNames -join ', ')" -ForegroundColor Red; exit 1 }
}

$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent $MyInvocation.MyCommand.Path
$Museum  = Join-Path $Root 'museum'
$Tree    = Join-Path $Museum 'soc-1.0'
$Gsc     = Join-Path $Museum 'soc-1.0-gsc'
$Runtime = Join-Path $Root 'runtime\soc-1.0'
$Cp1251  = [Text.Encoding]::GetEncoding(1251)
$BuildSoc = ($Exhibit -contains 'all') -or ($Exhibit -contains 'soc-1.0')
$BuildCs  = ($Exhibit -contains 'all') -or ($Exhibit -contains 'cs-1.5')
$BuildCop = ($Exhibit -contains 'all') -or ($Exhibit -contains 'cop-1.6')
$BuildOxr = ($Exhibit -contains 'openxray')
$BuildLa  = ($Exhibit -contains 'lost-alpha')
$BuildLadc = ($Exhibit -contains 'lost-alpha-dc')
$BuildIxr = ($Exhibit -contains 'ixray-1.6')
$BuildOgsrSoc = ($Exhibit -contains 'ogsr-soc')
$BuildOgsrCop = ($Exhibit -contains 'ogsr-cop')
$BuildMono = ($Exhibit -contains 'monolith')
$BuildFs = ($Exhibit -contains 'funnystalker')
$BuildOlr = ($Exhibit -contains 'olr-3.0')
$DevTags = @($Exhibit | Where-Object { $_ -match '^(build|no)-\d+(-[a-z]+)?$' })
$BuildXr2 = ($Exhibit -contains 'xray-2.0')

function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "   $text" -ForegroundColor Green }
function Info($text) { Write-Host "   $text" }
function Warn($text) { Write-Host "   $text" -ForegroundColor Yellow }
# exit в функции из подключённого (dot-source) hosts\*\build.ps1 завершает только тот файл, и корневой шёл дальше с
# кодом 0 — завершаем весь процесс
function Fail($text) { Write-Host ''; Write-Host "ОШИБКА: $text" -ForegroundColor Red; [Environment]::Exit(1) }

function Run($exe, [string[]] $argv) {
    # PowerShell 5.1: stderr утилит при Stop превращается в исключение — здесь важен только код возврата
    $ErrorActionPreference = 'Continue'
    # строки stderr (git пишет туда и обычный ход работы) печатаем как текст, а не как красные ErrorRecord
    & $exe @argv 2>&1 | ForEach-Object { if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.Exception.Message } else { $_ } } | Out-Host
    return $LASTEXITCODE
}

function Ensure-Junction($link, $target) {
    # ссылка-папка (junction) $link -> $target; устаревшая (на другой путь, например после переноса репозитория) пересоздаётся,
    # настоящая папка не трогается
    if (-not (Test-Path $target)) { Fail "нет $target" }
    $item = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
    if ($item) {
        if (-not $item.LinkType) { return }
        $want = (Resolve-Path $target).Path.TrimEnd('\')
        if ((@($item.Target)[0] -replace '^\\\?\\', '').TrimEnd('\') -ieq $want) { return }
        cmd /c rmdir "$link" | Out-Null
        Warn "ссылка $link вела не туда — пересоздаю"
    }
    New-Item -ItemType Directory -Force (Split-Path $link) | Out-Null
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}

function Reset-Submodule($dir) {
    # подмодуль на закреплённом коммите и без наших правок прошлого запуска (Output\ в .gitignore — остаётся)
    if ((Run 'git' @('-C', $dir, 'reset', '-q', '--hard')) -ne 0) { Fail "git reset в $dir" }
    Run 'git' @('-C', $dir, 'clean', '-q', '-f', '-d') | Out-Null
    Ok "$(Split-Path $dir -Leaf): $(git -C $dir log -1 --format='%h %ad %s' --date=short)"
}

# ------------------------------------------------------------------------------------------------
Step 'Проверка окружения'

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail 'нет git в PATH (https://git-scm.com)' }
Ok "git: $((git --version) -join ' ')"
# «dubious ownership»: владелец папок подмодулей может отличаться от текущего пользователя (например, Администраторы)
# — доверяем только своему репозиторию и подмодулям, только для git внутри этого скрипта
$safe = @($Root, (Join-Path $Root 'museum\soc-1.0'), (Join-Path $Root 'museum\soc-1.0-gsc'), (Join-Path $Root 'museum\cs-1.5'), (Join-Path $Root 'museum\cop-1.6'), (Join-Path $Root 'museum\cop-1.6-res'), (Join-Path $Root 'museum\openxray'), (Join-Path $Root 'museum\lost-alpha\engine'), (Join-Path $Root 'museum\lost-alpha-dc\engine'), (Join-Path $Root 'museum\ixray-1.6'), (Join-Path $Root 'museum\ogsr-soc'), (Join-Path $Root 'museum\ogsr-cop'), (Join-Path $Root 'museum\monolith'), (Join-Path $Root 'museum\funnystalker'), (Join-Path $Root 'museum\olr-3.0'), (Join-Path $Root 'museum\xray-2.0')) | ForEach-Object { $_ -replace '\\', '/' }
$env:GIT_CONFIG_COUNT = "$($safe.Count)"
for ($i = 0; $i -lt $safe.Count; $i++) {
    Set-Item "env:GIT_CONFIG_KEY_$i" 'safe.directory'
    Set-Item "env:GIT_CONFIG_VALUE_$i" $safe[$i]
}

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path $vswhere)) { Fail 'не найден vswhere.exe — установи Visual Studio 2022 с «Разработка классических приложений на C++»' }
$vsPath = & $vswhere -latest -products * -version '[17.0,' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vsPath) { Fail 'нет Visual Studio 2022+ с компонентом C++ (MSVC x86/x64)' }
$msbuild = & $vswhere -latest -products * -version '[17.0,' -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | Select-Object -First 1
if (-not $msbuild) { Fail "нет MSBuild в $vsPath" }
$vsName = & $vswhere -latest -products * -version '[17.0,' -property displayName
Ok "$vsName : $vsPath"
# набор инструментов: v143 (VS2022), если стоит; иначе самый новый из установленных (VS2026 — v145).
# Проекты дерева записаны с v143 — другой подставляем свойством MSBuild /p:PlatformToolset, файлы не меняем.
$toolsets = Get-ChildItem -Path (Join-Path $vsPath 'MSBuild\Microsoft\VC') -Recurse -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match '\\Platforms\\Win32\\PlatformToolsets\\v(\d{3})$' -and [int]$matches[1] -ge 143 } |
    ForEach-Object { $_.Name } | Sort-Object -Unique
if (-not $toolsets) { Fail 'нет набора инструментов MSVC для Win32 (v143 или новее): в Visual Studio Installer — «Разработка классических приложений на C++»' }
if ($toolsets -contains 'v143') { $Toolset = 'v143' } else { $Toolset = ($toolsets | Sort-Object { [int]$_.Substring(1) } | Select-Object -Last 1) }
Ok "набор инструментов: $Toolset (Win32)$(if ($Toolset -ne 'v143') { ' — вместо v143 из проектов' })"

if (-not (Test-Path (Join-Path $Root '.git'))) { Fail "$Root — не репозиторий git: нужен git clone (подмодули), а не архив" }

if ($BuildSoc) {
    # ------------------------------------------------------------------------------------------------
    Step 'Исходники'

    if (-not (Test-Path (Join-Path $Root '.git'))) { Fail "$Root — не репозиторий git: нужен git clone (подмодули), а не архив" }
    foreach ($d in @($Tree, $Gsc)) {
        # клон 3-й стороны без нашей правки sparse — подмодуль целиком
        if ((Test-Path (Join-Path $d '.git')) -and ((git -C $d config core.sparseCheckout) -eq 'true')) {
            Run 'git' @('-C', $d, 'sparse-checkout', 'disable') | Out-Null
        }
    }
    $a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force')
    if ($NoFetch) { $a += '--no-fetch' }
    if ((Run 'git' ($a + @('--', 'museum/soc-1.0', 'museum/soc-1.0-gsc'))) -ne 0) { Fail 'git submodule update не удался' }
    Reset-Submodule $Tree
    Reset-Submodule $Gsc

    # ------------------------------------------------------------------------------------------------
    Step 'Правки и мост'

    foreach ($p in Get-ChildItem (Join-Path $Root 'hosts\soc-1.0\patches') -Filter '*.patch' | Sort-Object Name) {
        if ((Run 'git' @('-C', $Tree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
        Ok "правка: $($p.Name)"
    }
    # afxres.h — заголовок MFC, его ждут .rc дерева; без компонента MFC в студии — своя замена рядом с .rc
    $mfc = Get-ChildItem -Path (Join-Path $vsPath 'VC\Tools\MSVC') -Recurse -Filter 'afxres.h' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $mfc) {
        $shim = Join-Path $Root 'hosts\soc-1.0\compat\afxres.h'
        Get-ChildItem -Path (Join-Path $Tree 'Sources') -Recurse -Filter '*.rc' |
            Where-Object { Select-String -Path $_.FullName -Pattern 'afxres\.h' -Quiet } |
            ForEach-Object { Copy-Item $shim (Join-Path $_.DirectoryName 'afxres.h') -Force }
        Ok 'MFC не установлен — afxres.h заменён на winres.h рядом с .rc'
    }
    $bridge = Join-Path $Tree 'Sources\xrEngine\xrBridgeGame'
    # содержимое — в существующую папку: Copy-Item папки в уже существующую кладёт её внутрь (xrBridgeGame\xrBridgeGame)
    New-Item -ItemType Directory -Force (Join-Path $bridge 'common') | Out-Null
    Copy-Item -Recurse -Force (Join-Path (Join-Path $Root 'hosts\soc-1.0\xrBridgeGame') '*') $bridge
    Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common\*') (Join-Path $bridge 'common')
    Ok "мост: $bridge"

    # ------------------------------------------------------------------------------------------------
    Step "Сборка ($Config|Win32)"

    $logDir = Join-Path $Tree 'Output'
    New-Item -ItemType Directory -Force $logDir | Out-Null
    $sln = Join-Path $Tree 'X-Ray.sln'
    $override = Join-Path $Root 'hosts\soc-1.0\compat\xrb.override.props'
    $common = @("/p:Configuration=$Config", '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:ForceImportAfterCppTargets=$override", '/m', '/nologo', '/v:minimal')
    if ($Rebuild) { $target = 'Rebuild' } else { $target = 'Build' }

    $log1 = Join-Path $logDir "build_engine_$Config.log"
    Info "движок и рендеры, лог: $log1"
    # xrCPU_Pipe.dll движок грузит сам (LoadLibrary в CEngine::Initialize) — зависимостью в решении он не связан
    $t = @('xrEngine', 'xrCPU_Pipe', 'xrRender_R1', 'xrRender_R2') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
    if ((Run $msbuild (@($sln, "/t:$($t -join ';')") + $common + @("/flp:LogFile=$log1;Verbosity=normal"))) -ne 0) {
        Fail "сборка движка не удалась. Пришли $log1"
    }
    $log2 = Join-Path $logDir "build_bridge_$Config.log"
    Info "мост, лог: $log2"
    $proj = Join-Path $bridge 'xrBridgeGame.vcxproj'
    if ((Run $msbuild (@($proj, "/t:$target", "/p:SolutionDir=$Tree\") + $common + @("/flp:LogFile=$log2;Verbosity=normal"))) -ne 0) {
        Fail "сборка моста не удалась. Пришли $log2"
    }
    $binOut = Join-Path $Tree 'Output\Binaries'
    foreach ($f in @("$binOut\xrEngine.exe", "$binOut\xrCPU_Pipe.dll", "$binOut\xrRender_R1.dll", "$binOut\xrRender_R2.dll", "$Tree\Output\Bridge\xrGame.dll")) {
        if (-not (Test-Path $f)) { Fail "после сборки нет $f" }
    }
    Ok 'xrEngine.exe, xrCPU_Pipe.dll, xrRender_R1.dll, xrRender_R2.dll, xrGame.dll (мост)'

    # ------------------------------------------------------------------------------------------------
    Step 'Раскладка runtime'

    $bin = Join-Path $Runtime 'bin'
    New-Item -ItemType Directory -Force $bin | Out-Null
    Get-ChildItem $binOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
        Copy-Item -Destination $bin -Force
    Get-ChildItem (Join-Path $Tree 'Output\Bridge') -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
        Copy-Item -Destination $bin -Force
    $eax = Join-Path $Tree 'Game\binaries\EAX.dll'
    if (Test-Path $eax) { Copy-Item $eax $bin -Force }

    # D3DX9_43 (рендеры слинкованы с d3dx9.lib из DirectX SDK June 2010). В Windows его нет без DirectX End-User Runtime.
    $sys = Join-Path $env:WINDIR 'SysWOW64'
    if (-not (Test-Path (Join-Path $sys 'd3dx9_43.dll')) -and -not (Test-Path (Join-Path $bin 'd3dx9_43.dll'))) {
        $deps = Join-Path $Root 'deps'
        $pkg = Join-Path $deps 'microsoft.dxsdk.d3dx'
        if (-not (Test-Path $pkg)) {
            Info 'd3dx9_43.dll нет в системе — беру из пакета NuGet Microsoft.DXSDK.D3DX (Microsoft)'
            New-Item -ItemType Directory -Force $deps | Out-Null
            $zip = Join-Path $deps 'microsoft.dxsdk.d3dx.zip'
            try {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                Invoke-WebRequest -UseBasicParsing -Uri 'https://www.nuget.org/api/v2/package/Microsoft.DXSDK.D3DX' -OutFile $zip
                Expand-Archive -Force $zip $pkg
            } catch { Warn "не удалось скачать: $($_.Exception.Message)" }
        }
        $found = Get-ChildItem $pkg -Recurse -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -in 'd3dx9_43.dll', 'D3DCompiler_43.dll' -and $_.FullName -match '\\x86\\' }
        if ($found) { $found | Copy-Item -Destination $bin -Force; Ok 'd3dx9_43.dll и D3DCompiler_43.dll — в bin' }
        else { Warn 'нет d3dx9_43.dll: поставь DirectX End-User Runtime (June 2010) или положи DLL в bin' }
    }

    # gamedata: из игры (если указана) + шейдеры GSC поверх
    $gd = Join-Path $Runtime 'gamedata'
    New-Item -ItemType Directory -Force $gd | Out-Null
    $gamePathFile = Join-Path $Runtime 'game_path.txt'
    if (-not $Game -and (Test-Path $gamePathFile)) { $Game = (Get-Content $gamePathFile -Raw).Trim() }
    $gameData = $null
    if ($Game) {
        $gameData = Join-Path $Game 'gamedata'
        if (-not (Test-Path (Join-Path $gameData 'shaders.xr'))) {
            Fail "в $gameData нет shaders.xr — нужен каталог игры ТЧ с распакованной gamedata (-Game <каталог>)"
        }
        Set-Content -Path $gamePathFile -Value $Game -Encoding UTF8
    }

    function Copy-Tree($src, $dst) {
        # robocopy: только новое/изменённое, без удаления; код < 8 — успех
        $ErrorActionPreference = 'Continue'
        & robocopy $src $dst /E /XO /MT:16 /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Fail "robocopy $src -> $dst (код $LASTEXITCODE)" }
    }

    if ($gameData) {
        Info "данные игры: $gameData (копия; игра не меняется)"
        foreach ($f in @('shaders.xr', 'shaders_xrlc.xr', 'gamemtl.xr', 'lanims.xr', 'particles.xr', 'senvironment.xr')) {
            $p = Join-Path $gameData $f
            if (Test-Path $p) { Copy-Item $p $gd -Force }
        }
        foreach ($d in @('config', 'textures', 'levels', 'meshes', 'anims', 'shaders')) {
            $p = Join-Path $gameData $d
            if (Test-Path $p) { Info "  $d…"; Copy-Tree $p (Join-Path $gd $d) }
        }
    } else {
        $dst = Join-Path $gd 'config'
        if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
        Copy-Item -Recurse (Join-Path $Gsc 'trunk\resources\config') $dst
    }
    # правки копии конфигов 1.0006 под движок 1.0007rc1 (игра не меняется):
    # CGameFont::Initialize читает [string_table] font_prefix — в System.ltx 1.0006 ключа нет (fatal «Can't find variable»)
    $sysLtx = Join-Path $gd 'config\system.ltx'
    if (Test-Path $sysLtx) {
        $t = [IO.File]::ReadAllText($sysLtx, $Cp1251)
        $m = [regex]::Match($t, '(?m)^\[string_table\][^\r\n]*\r?\n')
        if ($m.Success) {
            $rest = $t.Substring($m.Index + $m.Length)
            $next = [regex]::Match($rest, '(?m)^\[')
            $block = if ($next.Success) { $rest.Substring(0, $next.Index) } else { $rest }
            if ($block -notmatch '(?m)^\s*font_prefix\s*=') {
                $t = $t.Insert($m.Index + $m.Length, "font_prefix`t`t= ; xrb: ключ движка 1.0007rc1, в конфиге 1.0006 его нет`r`n")
                [IO.File]::WriteAllText($sysLtx, $t, $Cp1251)
                Ok 'config\system.ltx: добавлен [string_table] font_prefix'
            }
        }
        # CRender::texture_load читает секцию [reduce_lod_texture_list] (1.0007rc1) — в 1.0006 её нет
        if ($t -notmatch '(?m)^\[reduce_lod_texture_list\]') {
            $t = $t.TrimEnd("`r", "`n") + "`r`n`r`n[reduce_lod_texture_list]`t; xrb: секция движка 1.0007rc1, в конфиге 1.0006 её нет`r`n"
            [IO.File]::WriteAllText($sysLtx, $t, $Cp1251)
            Ok 'config\system.ltx: добавлена пустая [reduce_lod_texture_list]'
        }
    }
    # шейдеры HLSL и *.s — под этот движок (GSC 1.0007rc1), поверх шейдеров игры
    New-Item -ItemType Directory -Force (Join-Path $gd 'shaders') | Out-Null
    Copy-Item -Recurse -Force (Join-Path $Gsc 'trunk\resources\shaders\*') (Join-Path $gd 'shaders')
    foreach ($d in @('levels', 'meshes', 'textures', 'anims', 'sounds', 'scripts', 'ai', 'spawns')) { New-Item -ItemType Directory -Force (Join-Path $gd $d) | Out-Null }
    New-Item -ItemType Directory -Force (Join-Path $Runtime 'appdata') | Out-Null

    $fsgame = @'
$app_data_root$ = true|  false| $fs_root$| appdata\
$downloads$     = false| false| $app_data_root$| downloads\
$game_saves$    = true|  false| $app_data_root$| savedgames\
$logs$          = true|  false| $app_data_root$| logs\
$screenshots$   = true|  false| $app_data_root$| screenshots\
$game_data$     = false| true|  $fs_root$| gamedata\
$game_ai$       = true|  false| $game_data$| ai\
$game_anims$    = true|  true|  $game_data$| anims\
$game_config$   = true|  false| $game_data$| config\
$game_levels$   = true|  false| $game_data$| levels\
$level$         = false| false| $game_levels$
$game_meshes$   = true|  true|  $game_data$| meshes\
$game_dm$       = true|  true|  $game_data$| meshes\
$game_scripts$  = true|  false| $game_data$| scripts\
$game_shaders$  = true|  true|  $game_data$| shaders\
$game_spawn$    = true|  false| $game_data$| spawns\
$game_sounds$   = true|  true|  $game_data$| sounds\
$game_textures$ = true|  true|  $game_data$| textures\
'@
    [IO.File]::WriteAllText((Join-Path $Runtime 'fsgame.ltx'), ($fsgame -replace "`r?`n", "`r`n"), $Cp1251)
    Ok "runtime: $Runtime"
}

if ($BuildCs) { . (Join-Path $Root 'hosts\cs-1.5\build.ps1') }
if ($BuildCop) { . (Join-Path $Root 'hosts\cop-1.6\build.ps1') }
if ($BuildOxr) { . (Join-Path $Root 'hosts\openxray\build.ps1') }
if ($BuildLa) { . (Join-Path $Root 'hosts\lost-alpha\build.ps1') }
if ($BuildLadc) { . (Join-Path $Root 'hosts\lost-alpha-dc\build.ps1') }
if ($BuildIxr) { . (Join-Path $Root 'hosts\ixray-1.6\build.ps1') }
if ($BuildOgsrSoc) { $OgsrName = 'ogsr-soc'; . (Join-Path $Root 'hosts\ogsr\build.ps1') }
if ($BuildOgsrCop) { $OgsrName = 'ogsr-cop'; . (Join-Path $Root 'hosts\ogsr\build.ps1') }
if ($BuildMono) { . (Join-Path $Root 'hosts\monolith\build.ps1') }
if ($BuildFs) { . (Join-Path $Root 'hosts\funnystalker\build.ps1') }
if ($BuildOlr) { . (Join-Path $Root 'hosts\olr-3.0\build.ps1') }
foreach ($DevTag in $DevTags) { . (Join-Path $Root 'hosts\build-dev\build.ps1') }
if ($BuildXr2) { . (Join-Path $Root 'hosts\xray-2.0\build.ps1') }

# аддон Blender — zip для Edit > Preferences > Get Extensions > Install from Disk
$addonZip = Join-Path (Split-Path $Runtime) 'xray_bridge.zip'
# по очереди: сборки разных экспонатов можно запускать одновременно, а Compress-Archive открывает файлы монопольно
$zipLock = New-Object System.Threading.Mutex($false, 'xray_bridge_zip')
try { [void]$zipLock.WaitOne() } catch [System.Threading.AbandonedMutexException] { }
try {
    if (Test-Path $addonZip) { Remove-Item $addonZip }
    Get-ChildItem (Join-Path $Root 'addon\xray_bridge') | Where-Object { $_.Name -ne '__pycache__' } |
        Compress-Archive -DestinationPath $addonZip
} finally { $zipLock.ReleaseMutex() }
Ok "аддон: $addonZip"

if ($BuildSoc) {
    # ------------------------------------------------------------------------------------------------
    Step 'Итог'
    Info "Хост:   $bin\xrEngine.exe"
    if ($gameData) { Info "Данные: $gd (игра: $Game; шейдеры — GSC)" } else { Info "Данные: $gd (шейдеры и конфиги GSC)" }
    if (-not (Test-Path (Join-Path $gd 'shaders.xr'))) {
        Write-Host ''
        Warn 'Без игры запуск ещё не готов: нет shaders.xr, текстур движка и уровня-подставки (следующий шаг — xrb_kit).'
        Warn 'Укажи игру: build.bat -Game "<каталог ТЧ>" (запомнится).'
    }
    Info 'Blender: настройки аддона X-Ray Bridge -> «Хост ТЧ 1.0» = путь выше; уровень — например l01_escape.'
}
if ($BuildCs) {
    Info "Хост ЧН: $(Join-Path $Root 'runtime\cs-1.5\bin\xrEngine.exe') (игра: $CsGame)"
}
if ($BuildCop) {
    Info "Хост ЗП: $(Join-Path $Root 'runtime\cop-1.6\bin\xrEngine.exe') (игра: $CopGame)"
}
if ($BuildOxr) {
    Info "Хост OpenXRay: $(Join-Path $Root 'runtime\openxray\bin\xrEngine.exe') (данные — runtime\cop-1.6)"
}
if ($BuildLa) {
    Info "Хост Lost Alpha: $(Join-Path $Root 'runtime\lost-alpha\bin\XR_3DA.exe') (игра: $LaGame)"
}
if ($BuildLadc) {
    Info "Хост Lost Alpha DC: $(Join-Path $Root 'runtime\lost-alpha-dc\bin\XR_3DA.exe') (игра: $LadcGame)"
}
if ($BuildIxr) {
    Info "Хост IX-Ray: $(Join-Path $Root 'runtime\ixray-1.6\bin\xrEngine.exe') (ресурсы ЗП: $CopGame)"
}
if ($BuildOgsrSoc) {
    Info "Хост OGSR (ТЧ): $(Join-Path $Root 'runtime\ogsr-soc\bin\xrEngine.exe') (игра: $Game)"
}
if ($BuildOgsrCop) {
    Info "Хост OGSR (ЗП): $(Join-Path $Root 'runtime\ogsr-cop\bin\xrEngine.exe') (игра: $CopGame)"
}
if ($BuildMono) {
    Info "Хост X-Ray Monolith: $(Join-Path $Root 'runtime\monolith\bin\AnomalyDX11.exe') (игра: $AnomalyGame)"
}
if ($BuildFs) {
    Info "Хост funnystalker: $(Join-Path $Root 'runtime\funnystalker\bin\xrBridge.exe') (ресурсы ЗП: $CopGame)"
}
if ($BuildOlr) {
    Info "Хост OLR: $(Join-Path $Root 'runtime\olr-3.0\bin\XR_3DA.exe') (игра: $OlrGame)"
}
foreach ($b in $DevTags) {
    Info "Хост ${b}: $(Join-Path $Root "runtime\$b\bin\XR_3DA.exe") (ресурсы: runtime\$b\game)"
}
if ($BuildXr2) {
    Info "Хост X-Ray 2.0: $(Join-Path $Root 'runtime\xray-2.0\xr2-dsgn\build\x64\xrb-xray2.exe') (архив: $Xr2Archive)"
}
