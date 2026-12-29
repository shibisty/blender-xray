# Экспонат funnystalker: RendererNG с трассировкой пути — xray-1.7 (shibisty/funnystalker, ветка mm @ 1da6d33), x64,
# Direct3D 12 через Diligent Engine. Подключается из корневого build.ps1 (dot-source): там уже проверены git и Visual
# Studio, заданы $Root, $Museum, $NoFetch, $Rebuild и Step/Ok/Info/Warn/Fail/Run/Ensure-Junction/Reset-Submodule.
#
# Движок здесь — библиотека (xr::Engine), поэтому xrGame не собираем: хост hosts\funnystalker\xrBridge — своя программа
# рядом с xrFrame движка, со своей «игрой». Исходники движка и рендера не меняются. Нужны Python 3 (build.py) и
# видеокарта с трассировкой лучей (DXR 1.1). Конфигурация всегда Mixed (Release с отладочной информацией).
# Ресурсы: распакованная gamedata ЗП (-CopGame): текстуры и модели — ссылками, конфиги — копией, поверх — res\gamedata
# дерева (шейдеры dg\, конфиги, небо).

$FsTree    = Join-Path $Museum 'funnystalker'
$FsRuntime = Join-Path $Root 'runtime\funnystalker'
$FsHost    = Join-Path $Root 'hosts\funnystalker'

# ------------------------------------------------------------------------------------------------
Step 'funnystalker: исходники'

$fsPython = Get-Command python -ErrorAction SilentlyContinue
if (-not $fsPython) { Fail 'нет Python 3 в PATH (https://www.python.org)' }
$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/funnystalker'))) -ne 0) { Fail 'git submodule update museum/funnystalker не удался' }
Reset-Submodule $FsTree
$fsUpdate = @('submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $fsUpdate += '--no-fetch' }
if ((Run 'git' (@('-C', $FsTree) + $fsUpdate)) -ne 0) { Fail 'не получены подмодули museum\funnystalker (Externals)' }
# вложенные подмодули — только там, где они нужны сборке (у остальных это тесты и примеры)
foreach ($n in 'sentry-native', 'xrLuaFix') {
    $d = Join-Path $FsTree "Externals\$n"
    if (-not (Test-Path (Join-Path $d '.gitmodules'))) { continue }
    if ((Run 'git' (@('-C', $d) + $fsUpdate + '--recursive')) -ne 0) { Fail "не получены подмодули Externals\$n" }
}

# пакеты NuGet (packages.config): nuget.exe — в deps\ (один раз)
if (-not (Test-Path (Join-Path $FsTree 'src\packages\sdl2.nuget.2.32.4'))) {
    $nuget = Join-Path $Root 'deps\nuget.exe'
    if (-not (Test-Path $nuget)) {
        Info 'скачиваю nuget.exe (dist.nuget.org)'
        New-Item -ItemType Directory -Force (Split-Path $nuget) | Out-Null
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri 'https://dist.nuget.org/win-x86-commandline/latest/nuget.exe' -OutFile $nuget
        } catch { Fail "не удалось скачать nuget.exe: $($_.Exception.Message)" }
    }
    if ((Run $nuget @('restore', (Join-Path $FsTree 'src\engine.sln'), '-NonInteractive', '-Verbosity', 'quiet')) -ne 0) { Fail 'nuget restore engine.sln не удался' }
}
Ok 'пакеты NuGet: src\packages'

# ------------------------------------------------------------------------------------------------
Step 'funnystalker: сборка (Mixed|x64: xrEngine, xrSound, xrRenderNG, xrBridge)'

$fsArgs = @((Join-Path $FsHost 'build.py'))
if ($Rebuild) { $fsArgs += '--rebuild' }
if ((Run $fsPython.Source $fsArgs) -ne 0) { Fail "сборка не удалась. Пришли $(Join-Path $FsTree 'build\xrb')" }

# ------------------------------------------------------------------------------------------------
Step 'funnystalker: раскладка runtime'

$fsOut = Join-Path $FsTree 'bin\x64\Mixed'
$fsBin = Join-Path $FsRuntime 'bin'
if (-not (Test-Path (Join-Path $fsOut 'xrBridge.exe'))) { Fail "после сборки нет $fsOut\xrBridge.exe" }
Ensure-Junction $fsBin $fsOut
Ok "bin: $fsBin"

# игра: каталог ЗП с распакованной gamedata; путь запоминается в runtime\funnystalker\game_path.txt
$pf = Join-Path $FsRuntime 'game_path.txt'
if (-not $CopGame -and (Test-Path $pf)) { $CopGame = (Get-Content $pf -Raw).Trim() }
$fsGame = if ($CopGame) { Join-Path $CopGame 'gamedata' } else { '' }
if (-not $fsGame -or -not (Test-Path (Join-Path $fsGame 'shaders.xr')) -or -not (Test-Path (Join-Path $fsGame 'configs\system.ltx'))) {
    Warn 'Движок собран, но runtime без ресурсов игры не готов: нужна ЗП с распакованной gamedata:'
    Warn 'build.bat -Exhibit funnystalker -CopGame "<каталог ЗП>"'
    return
}
[IO.File]::WriteAllText($pf, $CopGame, (New-Object Text.UTF8Encoding $false))

$fsGd  = Join-Path $FsRuntime 'gamedata'
$fsRes = Join-Path $FsTree 'res\gamedata'
foreach ($d in 'gamedata\levels', 'gamedata\textures', 'appdata') { New-Item -ItemType Directory -Force (Join-Path $FsRuntime $d) | Out-Null }
# игру не меняем: большое — ссылками, то, поверх чего ложится res\gamedata дерева, — копией
foreach ($d in 'meshes', 'anims') { if (Test-Path (Join-Path $fsGame $d)) { Ensure-Junction (Join-Path $fsGd $d) (Join-Path $fsGame $d) } }
foreach ($d in Get-ChildItem (Join-Path $fsGame 'textures') -Directory | Where-Object { $_.Name -ne 'sky' }) {
    Ensure-Junction (Join-Path $fsGd "textures\$($d.Name)") $d.FullName
}
foreach ($d in 'configs', 'scripts', 'textures\sky', 'shaders\shared') {
    if (Test-Path (Join-Path $fsGame $d)) {
        robocopy (Join-Path $fsGame $d) (Join-Path $fsGd $d) /E /XF *.bak* /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Fail "не скопировалось $d" }
    }
}
Copy-Item (Join-Path $fsGame '*.xr') $fsGd -Force
# dg_surface.h в ветке mm @ 1da6d33 забыт (его подключает common_functions.h) — кладём свой, файл дерева перекроет его
robocopy (Join-Path $FsHost 'res\gamedata') $fsGd /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { Fail 'не скопировалась hosts\funnystalker\res' }
robocopy $fsRes $fsGd /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { Fail 'не скопировалась res\gamedata' }
$global:LASTEXITCODE = 0

$fsLtx = [IO.File]::ReadAllText((Join-Path $FsTree 'res\fsgame.ltx'), $Cp1251) -replace '_appdata_\\', 'appdata\'
[IO.File]::WriteAllText((Join-Path $FsRuntime 'fsgame.ltx'), $fsLtx, $Cp1251)
Copy-Item (Join-Path $FsTree 'res\openxray_plus.ltx') $FsRuntime -Force
Ok "ресурсы: $fsGame — ссылками, res\gamedata дерева поверх"
Ok "runtime: $FsRuntime"
