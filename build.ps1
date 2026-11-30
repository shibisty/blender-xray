<#
.SYNOPSIS
  Сборка хоста X-Ray 1.0 (ТЧ, рендеры R1/R2) одной командой: проверка окружения, исходники, сборка, раскладка.

.DESCRIPTION
  1. Проверяет git, Visual Studio 2005 (или 2008), DirectX SDK с нужными заголовками.
  2. Берёт исходники X-Ray 1.0 (OpenXRay/xray, коммит GSC "Patch 1.0007rc1") в museum\soc-1.0 и каждый раз
     возвращает дерево к чистому состоянию (git checkout -f + clean).
  3. Без диска X: — пути вывода в проектах (x:\binaries, x:\libraries, x:\intermediate) заменяются на
     build\soc-1.0\... Меняются только файлы проектов (.vcproj/.sln), код движка и рендеров — нет.
  4. Собирает только нужное: xr_3da.exe, xrRender_R1/R2, их зависимости и мост xrBridgeGame (xrGame.dll).
  5. Раскладывает runtime\soc-1.0: bin\ (движок + мост), gamedata\ (шейдеры и конфиги из исходников),
     fsgame.ltx, appdata\. Ресурсы игры не нужны.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File build.ps1
  powershell -ExecutionPolicy Bypass -File build.ps1 -Config Mixed -DxSdk "C:\DXSDK"
#>
[CmdletBinding()]
param(
    [ValidateSet('Release', 'Mixed', 'Debug')] [string] $Config = 'Release',
    [ValidateSet('auto', 'vs2005', 'vs2008')] [string] $Toolchain = 'auto',
    [string] $DxSdk = '',
    [switch] $NoFetch,
    [switch] $Clean
)

$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent $MyInvocation.MyCommand.Path
$Tree    = Join-Path $Root 'museum\soc-1.0'
$Trunk   = Join-Path $Tree 'trunk'
$Build   = Join-Path $Root 'build\soc-1.0'          # вместо X:
$Runtime = Join-Path $Root 'runtime\soc-1.0'
$Commit  = 'ff6e880'                               # GSC "Patch 1.0007rc1", без правок сообщества
$Repo    = 'https://github.com/OpenXRay/xray'
$Cp1251  = [Text.Encoding]::GetEncoding(1251)
$Utf8Bom = New-Object Text.UTF8Encoding($true)

# проекты, которые нужны хосту (замыкание зависимостей XR_3DA + xrRender_R1 + xrRender_R2 в XR_3DA.sln)
$Needed = @('XR_3DA', 'xrCore', 'xrCDB', 'xrSound', 'xrLUA', 'xrCPU_Pipe', 'xrParticles', 'xrRender_R1', 'xrRender_R2',
            'BugTrap', 'openal32', 'zlib', 'minizip')
$BridgeGuid = '{6B0A9E27-5C1E-4C61-9D7B-0B1E2A5F7C31}'
$Xr3daGuid  = '{2578C6D8-660D-48AE-9322-7422F8664F06}'

function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "   $text" -ForegroundColor Green }
function Info($text) { Write-Host "   $text" }
function Fail($text) { Write-Host ''; Write-Host "ОШИБКА: $text" -ForegroundColor Red; exit 1 }

function Run($exe, [string[]] $argv, $log) {
    # PowerShell 5.1: stderr утилит при 2>&1 и Stop превращается в исключение — здесь только код возврата
    $ErrorActionPreference = 'Continue'
    if ($log) { & $exe @argv 2>&1 | Tee-Object -FilePath $log -Append | Out-Host }
    else      { & $exe @argv 2>&1 | Out-Host }
    return $LASTEXITCODE
}

# ------------------------------------------------------------------------------------------------
Step 'Проверка окружения'

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail 'нет git в PATH (https://git-scm.com)' }
Ok "git: $((git --version) -join ' ')"

function Find-VS($ver) {
    # $ver: '8.0' (VS2005) | '9.0' (VS2008); полная студия или Express
    $envName = @{ '8.0' = 'VS80COMNTOOLS'; '9.0' = 'VS90COMNTOOLS' }[$ver]
    $dirs = @()
    $t = [Environment]::GetEnvironmentVariable($envName)
    if ($t) { $dirs += (Resolve-Path (Join-Path $t '..\..') -ErrorAction SilentlyContinue).Path }
    foreach ($key in @("HKLM:\SOFTWARE\WOW6432Node\Microsoft\VisualStudio\$ver\Setup\VS",
                       "HKLM:\SOFTWARE\WOW6432Node\Microsoft\VCExpress\$ver\Setup\VS",
                       "HKLM:\SOFTWARE\Microsoft\VisualStudio\$ver\Setup\VS",
                       "HKLM:\SOFTWARE\Microsoft\VCExpress\$ver\Setup\VS")) {
        $p = (Get-ItemProperty $key -ErrorAction SilentlyContinue).ProductDir
        if ($p) { $dirs += $p }
    }
    foreach ($d in $dirs) {
        $vcbuild = Join-Path $d 'VC\vcpackages\vcbuild.exe'
        $vsvars  = Join-Path $d 'Common7\Tools\vsvars32.bat'
        if ((Test-Path $vcbuild) -and (Test-Path $vsvars)) {
            return @{ Dir = $d; VcBuild = $vcbuild; VsVars = $vsvars; Ver = $ver }
        }
    }
    return $null
}

$vs = $null
if ($Toolchain -in @('auto', 'vs2005')) { $vs = Find-VS '8.0' }
if (-not $vs -and $Toolchain -in @('auto', 'vs2008')) { $vs = Find-VS '9.0' }
if (-not $vs) {
    Fail ("не найдена Visual Studio 2005 (или 2008) с vcbuild.exe.`n" +
          "   Исходники ТЧ — проекты VS2005 (vcproj 8.00), STLport 5.1, x86. Нужна VS2005 SP1 (подойдёт и" +
          " Visual C++ 2005 Express + Windows Platform SDK) или VS2008. Современная VS (2017+) не собирает" +
          " этот код без правок исходников.")
}
$vsName = @{ '8.0' = 'Visual Studio 2005'; '9.0' = 'Visual Studio 2008' }[$vs.Ver]
Ok "$vsName : $($vs.Dir)"

# окружение компилятора из vsvars32.bat
$envDump = cmd /c "call `"$($vs.VsVars)`" >nul 2>&1 && set"
foreach ($line in $envDump) {
    if ($line -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') }
}
function Find-Header($name) {
    foreach ($d in ($env:INCLUDE -split ';')) { if ($d -and (Test-Path (Join-Path $d $name))) { return (Join-Path $d $name) } }
    return $null
}
if (-not (Find-Header 'windows.h')) {
    Fail 'компилятор не видит windows.h: для Visual C++ Express нужен Windows Platform SDK (Server 2003 R2 / Windows SDK 6.x) в VC++ Directories'
}
Ok 'Platform SDK: windows.h найден'

# DirectX SDK: d3dx9 + dinput + dsound + dplay8 (DirectPlay есть только в старых выпусках SDK)
$dxNeed = @('Include\d3d9.h', 'Include\d3dx9.h', 'Include\dinput.h', 'Include\dsound.h', 'Include\dplay8.h')
$dxCands = @()
if ($DxSdk) { $dxCands += $DxSdk }
if ($env:DXSDK_DIR) { $dxCands += $env:DXSDK_DIR }
foreach ($pf in @(${env:ProgramFiles(x86)}, $env:ProgramFiles, 'C:\')) {
    if ($pf) { $dxCands += (Get-ChildItem -Path $pf -Directory -Filter 'Microsoft DirectX SDK*' -ErrorAction SilentlyContinue | ForEach-Object FullName) }
}
$dx = $null; $dxReport = @()
foreach ($c in ($dxCands | Select-Object -Unique)) {
    $missing = @($dxNeed | Where-Object { -not (Test-Path (Join-Path $c $_)) })
    $lib = if (Test-Path (Join-Path $c 'Lib\x86\d3dx9.lib')) { Join-Path $c 'Lib\x86' } elseif (Test-Path (Join-Path $c 'Lib\d3dx9.lib')) { Join-Path $c 'Lib' } else { $null }
    if (-not $lib) { $missing += 'Lib\x86\d3dx9.lib' }
    if ($missing.Count -eq 0) { $dx = @{ Dir = $c.TrimEnd('\'); Lib = $lib }; break }
    $dxReport += "   $c — нет: $($missing -join ', ')"
}
if (-not $dx) {
    $msg = "не найден DirectX SDK со всеми заголовками ($($dxNeed -join ', ')). Укажи -DxSdk <путь>."
    if ($dxReport) { $msg += "`n   Проверено:`n" + ($dxReport -join "`n") }
    $msg += "`n   dplay8.h (DirectPlay) есть только в старых выпусках DirectX SDK — нужен выпуск времени ТЧ."
    Fail $msg
}
Ok "DirectX SDK: $($dx.Dir)"

# ------------------------------------------------------------------------------------------------
Step 'Исходники X-Ray 1.0'

if (-not (Test-Path (Join-Path $Tree '.git'))) {
    if ($NoFetch) { Fail "нет $Tree (запусти без -NoFetch)" }
    New-Item -ItemType Directory -Force (Split-Path $Tree) | Out-Null
    if ((Run 'git' @('clone', $Repo, $Tree)) -ne 0) { Fail 'git clone не удался' }
}
if ((Run 'git' @('-C', $Tree, 'checkout', '-q', '-f', $Commit)) -ne 0) {
    if ($NoFetch) { Fail "в $Tree нет коммита $Commit" }
    Run 'git' @('-C', $Tree, 'fetch', '-q', 'origin') | Out-Null
    if ((Run 'git' @('-C', $Tree, 'checkout', '-q', '-f', $Commit)) -ne 0) { Fail "не удалось взять коммит $Commit" }
}
Run 'git' @('-C', $Tree, 'clean', '-q', '-f', '-d') | Out-Null     # убрать прошлые xrBridgeGame и решения
Ok "дерево чистое: $(git -C $Tree log -1 --format='%h %ad %s' --date=short)"

# ------------------------------------------------------------------------------------------------
Step 'Подготовка проектов (без диска X:)'

if ($Clean -and (Test-Path $Build)) { Remove-Item -Recurse -Force $Build }
foreach ($d in @('binaries', 'binaries_xrb', 'libraries', 'intermediate')) { New-Item -ItemType Directory -Force (Join-Path $Build $d) | Out-Null }

# мост в дерево
$bridgeDst = Join-Path $Trunk 'xr_3da\xrBridgeGame'
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\soc-1.0\xrBridgeGame') $bridgeDst
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common') (Join-Path $bridgeDst 'common')

# решение: только нужные проекты + мост
$slnSrc = Join-Path $Trunk 'xr_3da\XR_3DA.sln'
$sln = [IO.File]::ReadAllText($slnSrc) -replace "`r`n", "`n"
$blocks = [regex]::Matches($sln, '(?s)Project\("\{[^}]+\}"\) = "([^"]+)", "([^"]+)", "(\{[^}]+\})".*?EndProject\n')
$projects = @{}
foreach ($b in $blocks) { $projects[$b.Groups[1].Value] = @{ Text = $b.Value; Path = $b.Groups[2].Value; Guid = $b.Groups[3].Value } }
foreach ($n in $Needed) { if (-not $projects.ContainsKey($n)) { Fail "в XR_3DA.sln нет проекта $n" } }

$out = New-Object Text.StringBuilder
if ($vs.Ver -eq '9.0') { [void]$out.Append("Microsoft Visual Studio Solution File, Format Version 10.00`n# Visual Studio 2008`n") }
else                   { [void]$out.Append("Microsoft Visual Studio Solution File, Format Version 9.00`n# Visual Studio 2005`n") }
foreach ($n in $Needed) { [void]$out.Append($projects[$n].Text) }
[void]$out.Append("Project(`"{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}`") = `"xrBridgeGame`", `"xrBridgeGame\xrBridgeGame.vcproj`", `"$BridgeGuid`"`n" +
                  "`tProjectSection(ProjectDependencies) = postProject`n`t`t$Xr3daGuid = $Xr3daGuid`n`tEndProjectSection`nEndProject`n")
[void]$out.Append("Global`n`tGlobalSection(SolutionConfigurationPlatforms) = preSolution`n")
foreach ($c in @('Debug', 'Mixed', 'Release')) { [void]$out.Append("`t`t$c|Win32 = $c|Win32`n") }
[void]$out.Append("`tEndGlobalSection`n`tGlobalSection(ProjectConfigurationPlatforms) = postSolution`n")
foreach ($n in $Needed) {
    $g = [regex]::Escape($projects[$n].Guid)
    foreach ($m in [regex]::Matches($sln, "(?m)^\t\t$g\.(Debug|Mixed|Release)\|Win32\.(ActiveCfg|Build\.0) = .*$")) { [void]$out.Append($m.Value + "`n") }
}
foreach ($c in @('Debug', 'Mixed', 'Release')) {
    [void]$out.Append("`t`t$BridgeGuid.$c|Win32.ActiveCfg = $c|Win32`n`t`t$BridgeGuid.$c|Win32.Build.0 = $c|Win32`n")
}
[void]$out.Append("`tEndGlobalSection`n`tGlobalSection(SolutionProperties) = preSolution`n`t`tHideSolutionNode = FALSE`n`tEndGlobalSection`nEndGlobal`n")
$slnXrb = Join-Path $Trunk 'xr_3da\XR_3DA_xrb.sln'
[IO.File]::WriteAllText($slnXrb, ($out.ToString() -replace "`n", "`r`n"), $Utf8Bom)
Ok "решение: $slnXrb ($($Needed.Count + 1) проектов)"

# x:\ -> build\soc-1.0\ во всех нужных проектах
$buildSlash = $Build.TrimEnd('\') + '\'
$vcprojs = @($Needed | ForEach-Object { Join-Path (Join-Path $Trunk 'xr_3da') $projects[$_].Path }) + @(Join-Path $bridgeDst 'xrBridgeGame.vcproj')
foreach ($p in $vcprojs) {
    $p = (Resolve-Path $p).Path
    $t = [IO.File]::ReadAllText($p, $Cp1251)
    $t2 = [regex]::Replace($t, '(?i)\bx:\\', $buildSlash.Replace('$', '$$'))
    if ($t2 -ne $t) { [IO.File]::WriteAllText($p, $t2, $Cp1251) }
}
Ok "пути вывода: $Build"

if ($vs.Ver -eq '9.0') {
    Info 'VS2008: перевод проектов в формат 9.0 (vcbuild /upgrade)'
    foreach ($p in $vcprojs) { if ((Run $vs.VcBuild @('/upgrade', '/nologo', (Resolve-Path $p).Path)) -ne 0) { Fail "upgrade: $p" } }
}

# ------------------------------------------------------------------------------------------------
Step "Сборка ($Config|Win32)"

$sdk = Join-Path $Tree 'SDK'
$inc = @((Join-Path $sdk 'stlport')) + ($env:INCLUDE -split ';' | Where-Object { $_ }) + @(
    (Join-Path $dx.Dir 'Include'), (Join-Path $sdk 'boost_1_30_0'), (Join-Path $sdk 'luabind\luabind'), $sdk,
    (Join-Path $sdk 'OpenAL\Include'), (Join-Path $sdk 'Xiph\Include'), (Join-Path $sdk 'eax\Include'),
    (Join-Path $sdk 'FreeImage'), (Join-Path $Trunk 'xrLua\src'))
$lib = @((Join-Path $Build 'libraries')) + ($env:LIB -split ';' | Where-Object { $_ }) + @(
    $dx.Lib, (Join-Path $sdk 'OpenAL\libs'), (Join-Path $sdk 'Xiph\Libs'), (Join-Path $sdk 'eax'), (Join-Path $sdk 'FreeImage'))
$env:INCLUDE = ($inc -join ';')
$env:LIB     = ($lib -join ';')
$env:PATH    = (Join-Path $Build 'binaries') + ';' + $env:PATH

$log = Join-Path $Build "build_$Config.log"
if (Test-Path $log) { Remove-Item $log }
Info "лог: $log"
$rc = Run $vs.VcBuild @('/useenv', '/nologo', $slnXrb, "$Config|Win32") $log
if ($rc -ne 0) { Fail "сборка не удалась (код $rc). Пришли $log" }
foreach ($f in @('binaries\xr_3da.exe', 'binaries\xrRender_R1.dll', 'binaries\xrRender_R2.dll', 'binaries_xrb\xrGame.dll')) {
    if (-not (Test-Path (Join-Path $Build $f))) { Fail "после сборки нет $f — см. $log" }
}
Ok 'xr_3da.exe, xrRender_R1.dll, xrRender_R2.dll, xrGame.dll (мост) собраны'

# ------------------------------------------------------------------------------------------------
Step 'Раскладка runtime'

$bin = Join-Path $Runtime 'bin'
New-Item -ItemType Directory -Force $bin | Out-Null
Get-ChildItem (Join-Path $Build 'binaries') -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
    Copy-Item -Destination $bin -Force
Get-ChildItem (Join-Path $Build 'binaries_xrb') -File -Filter 'xrGame.*' | Copy-Item -Destination $bin -Force
# D3DX той же версии, что d3dx9.lib (если в системе нет)
$redist = Join-Path $dx.Dir 'Developer Runtime\x86'
if (Test-Path $redist) { Get-ChildItem $redist -Filter 'd3dx9_*.dll' | Copy-Item -Destination $bin -Force }

# gamedata без игры: шейдеры и конфиги из исходников
$gd = Join-Path $Runtime 'gamedata'
foreach ($d in @('shaders', 'config')) {
    $dst = Join-Path $gd $d
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Recurse (Join-Path $Trunk "resources\$d") $dst
}
foreach ($d in @('levels', 'meshes', 'textures', 'anims', 'sounds', 'scripts', 'ai', 'spawns')) { New-Item -ItemType Directory -Force (Join-Path $gd $d) | Out-Null }
New-Item -ItemType Directory -Force (Join-Path $Runtime 'appdata') | Out-Null

$fsgame = @'
$app_data_root$ = false| false| $fs_root$| appdata\
$game_data$     = false| true|  $fs_root$| gamedata\
$game_ai$       = true|  false| $game_data$| ai\
$game_spawn$    = true|  false| $game_data$| spawns\
$game_levels$   = true|  false| $game_data$| levels\
$game_meshes$   = true|  true|  $game_data$| meshes\| *.ogf;*.omf| Game Object files
$game_anims$    = true|  true|  $game_data$| anims\| *.anm;*.anms| Animation files
$game_dm$       = true|  true|  $game_data$| meshes\| *.dm| Detail Model files
$game_shaders$  = true|  true|  $game_data$| shaders\
$game_sounds$   = true|  true|  $game_data$| sounds\
$game_textures$ = true|  true|  $game_data$| textures\
$game_config$   = true|  false| $game_data$| config\
$game_scripts$  = true|  false| $game_data$| scripts\| *.script| Game script files
$textures$      = true|  true|  $game_data$| textures\
$level$         = false| false| $game_levels$
$game_saves$    = true|  false| $app_data_root$| savedgames\
$logs$          = true|  false| $app_data_root$| logs\
$screenshots$   = true|  false| $app_data_root$| screenshots\
$downloads$     = false| false| $app_data_root$
'@
[IO.File]::WriteAllText((Join-Path $Runtime 'fsgame.ltx'), ($fsgame -replace "`r?`n", "`r`n"), $Cp1251)
Ok "runtime: $Runtime"

# ------------------------------------------------------------------------------------------------
Step 'Итог'
Info "Хост:     $bin\xr_3da.exe"
Info "Данные:   $gd (шейдеры R1/R2 и конфиги из исходников GSC)"
$kit = @('shaders.xr') | Where-Object { -not (Test-Path (Join-Path $gd $_)) }
if ($kit) {
    Write-Host ''
    Write-Host '   Автономный запуск без игры ещё не готов: нет библиотеки шейдеров shaders.xr, текстур движка и' -ForegroundColor Yellow
    Write-Host '   уровня-подставки (их сделает следующий шаг — набор xrb_kit). Пока в аддоне укажи каталог игры ТЧ.' -ForegroundColor Yellow
}
Info 'В Blender: настройки аддона X-Ray Bridge -> «Хост ТЧ 1.0» = путь выше.'
