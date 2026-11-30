<#
.SYNOPSIS
  Сборка хоста X-Ray 1.0 (ТЧ, рендеры R1/R2) одной командой на Visual Studio 2022.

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
  5. Раскладывает runtime\soc-1.0: bin\, gamedata\ (шейдеры и конфиги GSC), fsgame.ltx, appdata\.
     Ресурсы игры не нужны.

.EXAMPLE
  build.bat
  build.bat -Config Mixed
#>
[CmdletBinding()]
param(
    [ValidateSet('Release', 'Mixed', 'Debug')] [string] $Config = 'Release',
    [switch] $NoFetch,
    [switch] $Rebuild
)

$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent $MyInvocation.MyCommand.Path
$Museum  = Join-Path $Root 'museum'
$Tree    = Join-Path $Museum 'soc-1.0'
$Gsc     = Join-Path $Museum 'soc-1.0-gsc'
$Runtime = Join-Path $Root 'runtime\soc-1.0'
$Cp1251  = [Text.Encoding]::GetEncoding(1251)

function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "   $text" -ForegroundColor Green }
function Info($text) { Write-Host "   $text" }
function Warn($text) { Write-Host "   $text" -ForegroundColor Yellow }
function Fail($text) { Write-Host ''; Write-Host "ОШИБКА: $text" -ForegroundColor Red; exit 1 }

function Run($exe, [string[]] $argv) {
    # PowerShell 5.1: stderr утилит при Stop превращается в исключение — здесь важен только код возврата
    $ErrorActionPreference = 'Continue'
    # строки stderr (git пишет туда и обычный ход работы) печатаем как текст, а не как красные ErrorRecord
    & $exe @argv 2>&1 | ForEach-Object { if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.Exception.Message } else { $_ } } | Out-Host
    return $LASTEXITCODE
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
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\soc-1.0\xrBridgeGame') $bridge
Copy-Item -Recurse -Force (Join-Path $Root 'hosts\common') (Join-Path $bridge 'common')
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
$t = @('xrEngine', 'xrRender_R1', 'xrRender_R2') | ForEach-Object { if ($Rebuild) { "${_}:Rebuild" } else { $_ } }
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
foreach ($f in @("$binOut\xrEngine.exe", "$binOut\xrRender_R1.dll", "$binOut\xrRender_R2.dll", "$Tree\Output\Bridge\xrGame.dll")) {
    if (-not (Test-Path $f)) { Fail "после сборки нет $f" }
}
Ok 'xrEngine.exe, xrRender_R1.dll, xrRender_R2.dll, xrGame.dll (мост)'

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

# gamedata без игры: шейдеры и конфиги GSC
$gd = Join-Path $Runtime 'gamedata'
foreach ($d in @('shaders', 'config')) {
    $dst = Join-Path $gd $d
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Recurse (Join-Path $Gsc "trunk\resources\$d") $dst
}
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

# ------------------------------------------------------------------------------------------------
Step 'Итог'
Info "Хост:   $bin\xrEngine.exe"
Info "Данные: $gd (шейдеры R1/R2 и конфиги GSC)"
if (-not (Test-Path (Join-Path $gd 'shaders.xr'))) {
    Write-Host ''
    Warn 'Запуск без игры ещё не готов: нет библиотеки шейдеров shaders.xr, текстур движка и уровня-подставки'
    Warn '(следующий шаг — набор xrb_kit). До него в аддоне можно указать каталог игры ТЧ.'
}
Info 'Blender: настройки аддона X-Ray Bridge -> «Хост ТЧ 1.0» = путь выше.'
