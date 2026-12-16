# Экспонат ixray-1.6: IX-Ray 1.6 (ixray-team/ixray-1.6-stcop @ r1.3.5), x64, рендеры xrRender_R1 (DX9),
# xrRender_R2 (DX9: R2a, R2) и xrRender_R4 (DX11). Подключается из корневого build.ps1 (dot-source): там уже проверены
# git и Visual Studio, заданы $Root, $Museum, $Config, $NoFetch, $Rebuild, $vsPath, $Toolset, $Cp1251 и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\ixray-1.6 — тег r1.3.5 (0e56149), из него собран релиз r1.3.5 на ModDB/GitHub.
# Сборка — CMake (как CI IX-Ray: набор Engine-x64-Windows), пакеты NuGet скачивает сам CMake дерева.
# Мост: цель xrBridgeGame (выход xrGame.dll в build\xrb\bridge) добавляется в дерево без правки его файлов —
# CMAKE_PROJECT_IXRay_INCLUDE = xrb_inject.cmake (отложенный add_subdirectory в конце корневого CMakeLists.txt).
# Ресурсы: gamedata дерева IX-Ray (шейдеры, конфиги, скрипты, шрифты) поверх распакованной gamedata ЗП (-CopGame):
# всё ссылками, без копий.

$IxrTree    = Join-Path $Museum 'ixray-1.6'
$IxrBuild   = Join-Path $IxrTree 'build\xrb'          # build*/ в .gitignore дерева — clean не трогает
$IxrRuntime = Join-Path $Root 'runtime\ixray-1.6'
$IxrHost    = Join-Path $Root 'hosts\ixray-1.6'

# ссылки — через mklink: в именах gamedata есть квадратные скобки ([default].ltx), а New-Item -Target понимает
# их как шаблон
function Ixr-Junction($link, $target) {
    if (Test-Path -LiteralPath $link) {
        $item = Get-Item -LiteralPath $link -Force
        if ($item.LinkType -eq 'Junction') { return }
        Fail "$link уже есть и это не ссылка — убери его"
    }
    cmd /c mklink /J "$link" "$target" | Out-Null
    if ($LASTEXITCODE -ne 0) { Fail "не удалось сослаться на $target" }
}

function Ixr-FileLink($link, $target) {
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link -Force }
    cmd /c mklink /H "$link" "$target" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        cmd /c mklink "$link" "$target" | Out-Null
        if ($LASTEXITCODE -ne 0) { Fail "не удалось сослаться на ${target}: игра на другом диске, а символические ссылки недоступны" }
    }
}

# слияние каталогов $sources (позже — главнее) в $dst ссылками: папка только в одном источнике — ссылка на неё,
# в нескольких — своя папка и слияние внутри, файл — жёсткая ссылка на последний источник. $real — имена папок
# верхнего уровня, которые всегда свои (туда пишет аддон: уровень-подставка, модели и текстуры из Blender), $last —
# папки верхнего уровня только из последнего источника (без слияния)
function Ixr-Merge($dst, [string[]] $sources, [string[]] $real = @(), [string[]] $last = @()) {
    New-Item -ItemType Directory -Force $dst | Out-Null
    $dirs = [ordered]@{}; $files = @{}
    foreach ($s in $sources) {
        if (-not (Test-Path -LiteralPath $s)) { continue }
        foreach ($c in Get-ChildItem -LiteralPath $s -Force) {
            if ($c.PSIsContainer) { if (-not $dirs.Contains($c.Name)) { $dirs[$c.Name] = @() }; $dirs[$c.Name] += $c.FullName }
            else { $files[$c.Name] = $c.FullName }
        }
    }
    foreach ($n in @($dirs.Keys)) {
        $link = Join-Path $dst $n
        $from = @($dirs[$n])
        if ($n -in $last) { $from = @($from[-1]) }
        if ($from.Count -eq 1 -and $n -notin $real) { Ixr-Junction $link $from[0] }
        else {
            if ((Test-Path -LiteralPath $link) -and (Get-Item -LiteralPath $link -Force).LinkType -eq 'Junction') { (Get-Item -LiteralPath $link -Force).Delete() }
            Ixr-Merge $link $from
        }
    }
    foreach ($n in $files.Keys) { Ixr-FileLink (Join-Path $dst $n) $files[$n] }
}

# ------------------------------------------------------------------------------------------------
Step 'IX-Ray: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/ixray-1.6'))) -ne 0) { Fail 'git submodule update museum/ixray-1.6 не удался' }
Reset-Submodule $IxrTree

# ------------------------------------------------------------------------------------------------
# Конфигурация — Release. В RelWithDebInfo и Debug дерево определяет DEBUG_DRAW: кадр рисуется в отдельную текстуру
# (RTarget = RenderRTV), а в цепочку обмена его кладёт ImGui вместе с отладочным меню уже после снимка — R4 снимает
# цепочку обмена (DoAsyncScreenshot) и получает пустой кадр. В Release RTarget и есть цепочка обмена.
$IxrConfig = 'Release'
Step "IX-Ray: сборка ($IxrConfig|x64)"

$cmake = Get-Command cmake -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1
if (-not $cmake) { $cmake = Join-Path $vsPath 'Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe' }
if (-not (Test-Path $cmake)) { Fail 'нет CMake: поставь компонент Visual Studio «Средства CMake C++ для Windows» или CMake 3.24+' }
$vsMajor = [int]((& $vswhere -latest -products * -version '[17.0,' -property installationVersion) -split '\.')[0]
$gen = @{ 17 = 'Visual Studio 17 2022'; 18 = 'Visual Studio 18 2026' }[$vsMajor]
if (-not $gen) { Fail "неизвестная версия Visual Studio: $vsMajor" }

# CMake дерева без спроса качает SDK 3ds Max и Maya (только для плагинов редакторов): пустые файлы-заглушки
# на месте архивов — загрузка пропускается (IXRAY_PLUGINS выключен, SDK не нужны)
$dep = Join-Path $IxrBuild 'dep'
New-Item -ItemType Directory -Force $dep | Out-Null
foreach ($z in @('max_2024.zip', 'Autodesk.Maya.Sdk.2024.zip')) { if (-not (Test-Path (Join-Path $dep $z))) { New-Item -ItemType File (Join-Path $dep $z) | Out-Null } }
# nuget.exe: из deps\ (его же берёт openxray), иначе CMake дерева скачает свой
if (Test-Path (Join-Path $Root 'deps\nuget.exe')) { $env:PATH = (Join-Path $Root 'deps') + ';' + $env:PATH }

$ixrLogs = Join-Path $IxrBuild 'logs'
New-Item -ItemType Directory -Force $ixrLogs | Out-Null
$inject = (Join-Path $IxrHost 'xrb_inject.cmake') -replace '\\', '/'
$cfgArgs = @('-S', $IxrTree, '-B', $IxrBuild, '-G', $gen, '-A', 'x64',
    "-DCMAKE_PROJECT_IXRay_INCLUDE=$inject",
    '-DIXRAY_UTILS=OFF', '-DIXRAY_EDITORS=OFF', '-DIXRAY_MP=OFF', '-DIXRAY_PLUGINS=OFF', '-DIXRAY_USE_COMPRESSOR=OFF',
    '-DIXRAY_USE_R1=ON', '-DIXRAY_USE_R2=ON', '-DIXRAY_UNITYBUILD=ON')
Info "CMake: $gen, x64 (набор инструментов — по умолчанию генератора)"
if ((Run $cmake $cfgArgs) -ne 0) { Fail 'настройка CMake IX-Ray не удалась' }

$ixrLog1 = Join-Path $ixrLogs "build_$IxrConfig.log"
Info "движок, рендеры и мост, лог: $ixrLog1"
$bArgs = @('--build', $IxrBuild, '--config', $IxrConfig, '--target', 'xrEngine', 'xrBridgeGame')
if ($Rebuild) { $bArgs += '--clean-first' }
# без -m: параллельные проекты MSBuild пишут одни и те же PCH и .ipdb (C1085, C1088, «Permission
# denied») — проекты по очереди, компиляторы внутри проекта и так параллельны (/MP в msvc.cmake дерева)
if ((Run $cmake ($bArgs + @('--', '-nologo', '-v:minimal', "-flp:LogFile=$ixrLog1;Verbosity=normal"))) -ne 0) {
    Fail "сборка IX-Ray не удалась. Пришли $ixrLog1"
}

# ------------------------------------------------------------------------------------------------
Step 'IX-Ray: раскладка runtime'

$ixrBinOut = Join-Path $IxrBuild "bin\$IxrConfig"
$ixrBin = Join-Path $IxrRuntime 'bin'
New-Item -ItemType Directory -Force $ixrBin | Out-Null
foreach ($f in @('xrEngine.exe', 'xrCore.dll', 'xrAbstractions.dll', 'xrRender_R1.dll', 'xrRender_R2.dll', 'xrRender_R4.dll')) {
    if (-not (Test-Path (Join-Path $ixrBinOut $f))) { Fail "после сборки нет $ixrBinOut\$f" }
}
Get-ChildItem $ixrBinOut -File | Where-Object { $_.Extension -in '.exe', '.dll', '.pdb' -and $_.BaseName -ne 'xrGame' } |
    Copy-Item -Destination $ixrBin -Force
Get-ChildItem (Join-Path $IxrBuild "bridge\$IxrConfig") -File -Filter 'xrGame.*' | Where-Object { $_.Extension -in '.dll', '.pdb' } |
    Copy-Item -Destination $ixrBin -Force
if (-not (Test-Path (Join-Path $ixrBin 'xrGame.dll'))) { Fail 'нет моста xrGame.dll' }
Ok "bin: $ixrBin"

# ресурсы ЗП: распакованная gamedata установленной игры (тот же путь, что у cop-1.6)
$copPathFile = Join-Path $Root 'runtime\cop-1.6\game_path.txt'
if (-not $CopGame -and (Test-Path $copPathFile)) { $CopGame = (Get-Content $copPathFile -Raw).Trim() }
if (-not $CopGame -or -not (Test-Path (Join-Path $CopGame 'gamedata\textures'))) {
    Warn 'Движок и мост собраны, но runtime без ресурсов ЗП не готов: нужна игра с распакованной gamedata:'
    Warn 'build.bat -Exhibit ixray-1.6 -CopGame "<каталог Call of Pripyat>" (путь запомнится в runtime\cop-1.6)'
    return
}

# fsgame.ltx: схема дерева IX-Ray (корень игры = runtime), $app_data_root$ = appdata\
$out = New-Object System.Collections.Generic.List[string]
foreach ($l in [IO.File]::ReadAllLines((Join-Path $IxrTree 'fsgame.ltx'), $Cp1251)) {
    if ($l -match '^\s*\$app_data_root\$') { $out.Add('$app_data_root$         = true | false | $fs_root$|        appdata\'); continue }
    $out.Add($l)
}
[IO.File]::WriteAllLines((Join-Path $IxrRuntime 'fsgame.ltx'), $out, $Cp1251)

# gamedata: ЗП, поверх — gamedata дерева IX-Ray (конфиги, скрипты, шрифты); шейдеры — только IX-Ray (r1, r2,
# d3d11: старые файлы шейдеров ЗП в одной папке с ними не нужны)
$ixrGd = Join-Path $IxrRuntime 'gamedata\shaders'
# прежняя слитая папка (до этого правила): rmdir удаляет ссылки внутри, не трогая то, на что они ведут
if ((Test-Path -LiteralPath $ixrGd) -and -not (Get-Item -LiteralPath $ixrGd -Force).LinkType) { cmd /c rmdir /s /q "$ixrGd" }
Ixr-Merge (Join-Path $IxrRuntime 'gamedata') @((Join-Path $CopGame 'gamedata'), (Join-Path $IxrTree 'gamedata')) @('levels', 'meshes', 'textures') @('shaders')
Ok "gamedata: ЗП ($CopGame) + IX-Ray, ссылками"
New-Item -ItemType Directory -Force (Join-Path $IxrRuntime 'appdata') | Out-Null
Ok "runtime: $IxrRuntime"
