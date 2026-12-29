# Экспонаты build-<N>: билды разработки S.T.A.L.K.E.R. 2002-2003 годов (сейчас — 1098 от 3.02.2002), Win32, DirectX 8.
# Подключается из корневого build.ps1 (dot-source, $DevBuild = номер билда): там уже проверены git, Visual Studio,
# набор инструментов, заданы $Root, $Config, $Rebuild, $msbuild, $Toolset и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: тег build-<N> архива VSS (shibisty/xray-vss-archive; -VssArchive — своя копия), только каталоги движка.
# <N>\0001-*.patch — правки под современный компилятор и файлы, которых в архиве на эту дату нет (заглушки);
# <N>\skip.txt — исходники проекта, которых в архиве нет. Проекты VC6 (.dsp) переводит dsp2vcxproj.py (Python 3).
# DirectX 8.1 SDK (октябрь 2001) — archive.org/details/dx81sdk_full (173 МБ, сверка sha256), только заголовки и .lib.
# Мост: своя xrGame.dll (<N>\xrBridgeGame); рендер внутри XR_3DA.exe не меняется.
# Ресурсы: из архива билда (-DevArchives — папка с архивами *build_<N>*.7z); его exe и dll не распаковываются.

$DevHost    = Join-Path $Root 'hosts\build-dev'
$DevOwn     = Join-Path $DevHost $DevBuild
$DevWork    = Join-Path $Root "deps\build-dev\$DevBuild"
$DevSrc     = Join-Path $DevWork 'src'
$DevOut     = Join-Path $DevWork 'out'
$DevRuntime = Join-Path $Root "runtime\build-$DevBuild"
$DevGame    = Join-Path $DevRuntime 'game'
$DevTag     = "build-$DevBuild"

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
    if ((Run 'git' @('-C', $DevSrc, 'sparse-checkout', 'set', 'xr_3da', 'xrLC', 'Editor/Edit')) -ne 0) { Fail "git sparse-checkout в $DevSrc" }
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

# ------------------------------------------------------------------------------------------------
Step "Билд ${DevBuild}: сборка (Release|Win32)"

New-Item -ItemType Directory -Force $DevOut | Out-Null
$common = @('/p:Configuration=Release', '/p:Platform=Win32', "/p:PlatformToolset=$Toolset", "/p:XrbDx8Sdk=$dx8", "/p:OutDir=$DevOut\", '/m', '/nologo', '/v:minimal')
if ($Rebuild) { $target = '/t:Rebuild' } else { $target = '/t:Build' }
$skipArgs = @()
foreach ($l in Get-Content (Join-Path $DevOwn 'skip.txt')) { if ($l.Trim() -and -not $l.StartsWith('#')) { $skipArgs += @('--skip', $l.Trim()) } }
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
Build-Dev 'XR_3DA' (Convert-Dsp 'XR_3DA' 'xr_3da\XR_3DA.dsp' $skipArgs) @()
Build-Dev 'xrCPU_Pipe' (Convert-Dsp 'xrCPU_Pipe' 'xr_3da\xrCPU_Pipe\xrCPU_Pipe.dsp' @()) @("/p:XrbEngineLib=$DevOut\XR_3DA.lib")
Build-Dev 'xrGame' (Join-Path $DevOwn 'xrBridgeGame\xrBridgeGame.vcxproj') @("/p:XrbSrc=$DevSrc\xr_3da", '/p:TargetName=xrGame')

# ------------------------------------------------------------------------------------------------
Step "Билд ${DevBuild}: ресурсы"

$pathFile = Join-Path $Root 'runtime\dev_archives_path.txt'
if (-not $DevArchives -and (Test-Path $pathFile)) { $DevArchives = (Get-Content $pathFile -Raw).Trim() }
if (-not (Test-Path (Join-Path $DevGame 'system.ltx'))) {
    $arc = $null
    if ($DevArchives -and (Test-Path $DevArchives)) {
        $arc = Get-ChildItem $DevArchives -File -Filter "*build_${DevBuild}_*.7z" | Select-Object -First 1
    }
    if (-not $arc) { Fail "нужен архив билда: build.bat -Exhibit $DevTag -DevArchives `"<папка с XRay_Engine_build_${DevBuild}_*.7z>`" (запомнится)" }
    New-Item -ItemType Directory -Force $DevGame | Out-Null
    Set-Content -Path $pathFile -Value $DevArchives -Encoding UTF8
    Info "распаковка $($arc.FullName)…"
    if ((Run $sevenZip @('x', '-y', $arc.FullName, "-o$DevGame", '-x!*.exe', '-x!*.dll', '-bso0', '-bsp0')) -ne 0) { Fail "не распаковался $($arc.FullName)" }
    # user.ltx пишет аддон при каждом запуске; настройки разработчиков остаются рядом
    if (Test-Path (Join-Path $DevGame 'user.ltx')) { Move-Item (Join-Path $DevGame 'user.ltx') (Join-Path $DevGame 'user_original.ltx') -Force }
}
if (-not (Test-Path (Join-Path $DevGame 'system.ltx'))) { Fail "в $DevGame нет system.ltx: не тот архив?" }
Ok "ресурсы: $DevGame"

$DevBin = Join-Path $DevRuntime 'bin'
New-Item -ItemType Directory -Force $DevBin, (Join-Path $DevGame 'appdata') | Out-Null
foreach ($f in @('XR_3DA.exe', 'XR_3DA.pdb', 'xrCPU_Pipe.dll', 'xrGame.dll', 'xrGame.pdb')) {
    $p = Join-Path $DevOut $f
    if (Test-Path $p) { Copy-Item $p $DevBin -Force } elseif ($f -notlike '*.pdb') { Fail "после сборки нет $p" }
}
Ok "хост: $DevBin\XR_3DA.exe"
