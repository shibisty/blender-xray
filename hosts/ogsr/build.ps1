# Экспонаты ogsr-soc и ogsr-cop: OGSR Engine (OGSR/OGSR-Engine), x64, один рендер — R4 (DX11), движок и игра
# статически в одном xrEngine.exe. Подключается из корневого build.ps1 (dot-source) с $OgsrName = 'ogsr-soc' | 'ogsr-cop':
# там уже проверены git и Visual Studio, заданы $Root, $Museum, $NoFetch, $Rebuild, $msbuild, $Cp1251 и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\<экспонат> — коммит, из которого CI OGSR собрал релиз 30.11.2026
#   ogsr-soc: ветка main        @ 68fbac8 (тег 3.612_SoC), релиз SHOC_EDITION 3.613, данные ТЧ 1.0006;
#   ogsr-cop: ветка main_cop_cs @ e5c1798 (тег 3.616_CoP), релиз COP_EDITION 3.615, данные ЗП 1.6.02.
# Внешние компоненты (Update_Components.cmd дерева клонирует их с плавающих веток) закреплены в hosts\ogsr\components.txt:
# клоны в deps\ogsr\<имя>-<коммит>, в дереве — ссылки на них.
# Мост: CI собирает Engine.sln, где XR_3DA (exe) ссылается на xrGame. Мы собираем библиотеки по одной, затем проект
# XR_3DA с ForceImportAfterCppTargets = hosts\ogsr\xrb_inject.targets: ссылка на xrGame заменяется ссылкой на
# hosts\ogsr\xrBridgeGame (статическая библиотека с фабрикой классов, общая для обеих веток). Файлы дерева не меняются.
# Ресурсы: распакованная gamedata игры, поверх — gamedata дерева (Game\Resources_*: шейдеры, конфиги, скрипты OGSR).

$OgsrTree    = Join-Path $Museum $OgsrName
$OgsrRuntime = Join-Path $Root "runtime\$OgsrName"
$OgsrIsCop   = ($OgsrName -eq 'ogsr-cop')
$OgsrVersion = if ($OgsrIsCop) { '3.615' } else { '3.613' }
$OgsrRes     = Join-Path $OgsrTree $(if ($OgsrIsCop) { 'Game\Resources_CoP_1.6.02' } else { 'Game\Resources_SoC_1.0006' })
$OgsrTitle   = if ($OgsrIsCop) { 'OGSR (ЗП)' } else { 'OGSR (ТЧ)' }

function Ogsr-Junction($link, $target) {
    if (Test-Path -LiteralPath $link) {
        $item = Get-Item -LiteralPath $link -Force
        if ($item.LinkType -eq 'Junction') {
            if ($item.Target -eq $target -or "$($item.Target)" -eq $target) { return }
            $item.Delete()
        } else { Fail "$link уже есть и это не ссылка — убери его" }
    }
    New-Item -ItemType Directory -Force (Split-Path $link) | Out-Null
    cmd /c mklink /J "$link" "$target" | Out-Null
    if ($LASTEXITCODE -ne 0) { Fail "не удалось сослаться на $target" }
}

function Ogsr-FileLink($link, $target) {
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link -Force }
    cmd /c mklink /H "$link" "$target" | Out-Null
    if ($LASTEXITCODE -ne 0) { Copy-Item -LiteralPath $target -Destination $link -Force }
}

# слияние каталогов $sources (позже — главнее) в $dst ссылками (как у ixray-1.6): папка только в одном источнике —
# ссылка на неё, в нескольких — своя папка и слияние внутри, файл — жёсткая ссылка на последний источник. $real —
# папки верхнего уровня, которые всегда свои (туда пишет аддон: уровень-подставка, модели и текстуры из Blender)
function Ogsr-Merge($dst, [string[]] $sources, [string[]] $real = @()) {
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
        if ($from.Count -eq 1 -and $n -notin $real) {
            if ((Test-Path -LiteralPath $link) -and -not (Get-Item -LiteralPath $link -Force).LinkType) { cmd /c rmdir /s /q "$link" }
            Ogsr-Junction $link $from[0]
        } else {
            if ((Test-Path -LiteralPath $link) -and (Get-Item -LiteralPath $link -Force).LinkType -eq 'Junction') { (Get-Item -LiteralPath $link -Force).Delete() }
            Ogsr-Merge $link $from
        }
    }
    foreach ($n in $files.Keys) { Ogsr-FileLink (Join-Path $dst $n) $files[$n] }
}

# ------------------------------------------------------------------------------------------------
Step "${OgsrTitle}: исходники"

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', "museum/$OgsrName"))) -ne 0) { Fail "git submodule update museum/$OgsrName не удался" }
# CI OGSR (раннер Windows) получает файлы с core.autocrlf=true — CRLF; так и здесь: .bat LuaJIT (msvcbuild.bat)
# в cmd.exe с LF не работают. Смена autocrlf — с полной перевыборкой файлов
if ((git -C $OgsrTree config core.autocrlf) -ne 'true') {
    Run 'git' @('-C', $OgsrTree, 'config', 'core.autocrlf', 'true') | Out-Null
    Run 'git' @('-C', $OgsrTree, 'rm', '-q', '-r', '--cached', '.') | Out-Null
}
Reset-Submodule $OgsrTree

# ------------------------------------------------------------------------------------------------
Step "${OgsrTitle}: внешние компоненты (hosts\ogsr\components.txt)"

$depsDir = Join-Path $Root 'deps\ogsr'
New-Item -ItemType Directory -Force $depsDir | Out-Null
foreach ($l in Get-Content (Join-Path $Root 'hosts\ogsr\components.txt') -Encoding UTF8) {
    if ($l -match '^\s*(#|$)') { continue }
    $f = $l -split '\|' | ForEach-Object { $_.Trim() }
    $sha = if ($OgsrIsCop -and $f[4] -ne '=') { $f[4] } else { $f[3] }
    $dir = Join-Path $depsDir "$($f[0])-$($sha.Substring(0, 7))"
    if (-not (Test-Path (Join-Path $dir '.git'))) {
        if ($NoFetch) { Fail "нет $dir, а -NoFetch запрещает загрузку" }
        Info "$($f[0]) @ $($sha.Substring(0, 7)) ($($f[2]))"
        New-Item -ItemType Directory -Force $dir | Out-Null
        Run 'git' @('-C', $dir, 'init', '-q') | Out-Null
        Run 'git' @('-C', $dir, 'config', 'core.autocrlf', 'true') | Out-Null
        if ((Run 'git' @('-C', $dir, 'fetch', '-q', '--depth', '1', $f[1], $sha)) -ne 0) { Remove-Item -Recurse -Force $dir; Fail "не удалось скачать $($f[1]) @ $sha" }
        if ((Run 'git' @('-C', $dir, 'checkout', '-q', 'FETCH_HEAD')) -ne 0) { Fail "git checkout в $dir" }
    }
    Ogsr-Junction (Join-Path $OgsrTree ($f[5] -replace '/', '\')) $dir
}
Ok "компоненты: $depsDir"

# ------------------------------------------------------------------------------------------------
Step "${OgsrTitle}: сборка (Release|x64)"

# переменные CI: номер сборки и имя репозитория попадают в exe (build_id.h), CONFIGURATION_GA — в resource.rc
$env:APPVEYOR_BUILD_VERSION = $OgsrVersion
$env:APPVEYOR_REPO_NAME = 'OGSR/OGSR-Engine'
$env:CONFIGURATION_GA = 'Release'
# NoDefaultCurrentDirectoryInExePath ломает «call msvcbuild.bat» в NMake-проекте LuaJIT
Remove-Item env:NoDefaultCurrentDirectoryInExePath -ErrorAction SilentlyContinue

$ogsrLogs = Join-Path $OgsrTree 'ogsr_engine\_TEMP\xrb'           # _TEMP в .gitignore дерева
New-Item -ItemType Directory -Force $ogsrLogs | Out-Null
# SolutionDir — корень дерева без «\» в конце: с «\\» в путях MSVC v145 (VS 2026) с /GL и /FAs не создаёт листинг
# .asm при LTCG (C1083 «Invalid argument», LNK1257)
$common = @('-nologo', '-v:minimal', '-p:Configuration=Release', '-p:Platform=x64', "-p:SolutionDir=$OgsrTree")
if ($Rebuild) { $common += '-t:Rebuild' }
# порядок — по зависимостям Engine.sln; ссылки между проектами не собираем (BuildProjectReferences=false)
$libs = @('libogg_static', 'libvorbis_static', 'libvorbisfile_static', 'libtheora_static', 'lzo', 'ode', 'imgui', 'LuaJIT',
    'liblz4', 'libzstd', 'libsquashfs', 'mimalloc-lib', 'DirectXTex', 'DiscordRPC', 'ffx_backend_dx11_x64', 'ffx_fsr3upscaler_x64',
    'xrCore', 'Luabind', 'xrCDB', 'xrSound', 'xrParticles', 'xrRender_R4')
if ($OgsrIsCop) { $libs += 'xrNetServer' }      # ветка ЗП: нужен движку (см. xrb_inject.targets)
$sln = Get-Content (Join-Path $OgsrTree 'Engine.sln')
foreach ($p in $libs) {
    $m = $sln | Select-String -Pattern ('^Project\("\{[^}]+\}"\) = "' + [regex]::Escape($p) + '", "([^"]+)"') | Select-Object -First 1
    if (-not $m) { Fail "нет проекта $p в Engine.sln" }
    $proj = Join-Path $OgsrTree $m.Matches[0].Groups[1].Value
    $log = Join-Path $ogsrLogs "$p.log"
    Info $p
    if ((Run $msbuild ($common + @($proj, '-m', '-p:BuildProjectReferences=false', "-flp:LogFile=$log;Verbosity=normal"))) -ne 0) { Fail "сборка $p не удалась. Пришли $log" }
}
$log = Join-Path $ogsrLogs 'XR_3DA.log'
Info "xrEngine.exe + мост, лог: $log"
$x = @((Join-Path $OgsrTree 'ogsr_engine\xr_3da\XR_3DA.vcxproj'),
    "-p:ForceImportAfterCppTargets=$(Join-Path $Root 'hosts\ogsr\xrb_inject.targets')",
    "-p:XrbBridgeProject=$(Join-Path $Root 'hosts\ogsr\xrBridgeGame\xrBridgeGame.vcxproj')", "-p:XrbExhibit=$OgsrName",
    "-flp:LogFile=$log;Verbosity=normal")
if ((Run $msbuild ($common + $x)) -ne 0) { Fail "сборка xrEngine.exe не удалась. Пришли $log" }

# ------------------------------------------------------------------------------------------------
Step "${OgsrTitle}: раскладка runtime"

$ogsrBinOut = Join-Path $OgsrTree 'bin_x64'
$ogsrBin = Join-Path $OgsrRuntime 'bin'
New-Item -ItemType Directory -Force $ogsrBin | Out-Null
foreach ($f in @('xrEngine.exe', 'xrEngine.pdb', 'OpenAL32.dll', 'dbghelp.dll', 'nvngx_dlss.dll')) {
    if (-not (Test-Path (Join-Path $ogsrBinOut $f))) { Fail "после сборки нет $ogsrBinOut\$f" }
    Ogsr-FileLink (Join-Path $ogsrBin $f) (Join-Path $ogsrBinOut $f)
}
Ok "bin: $ogsrBin"

# игра: ТЧ — та же, что у soc-1.0 (-Game), ЗП — та же, что у cop-1.6 (-CopGame); нужна распакованная gamedata
if ($OgsrIsCop) {
    $pf = Join-Path $Root 'runtime\cop-1.6\game_path.txt'
    if (-not $CopGame -and (Test-Path $pf)) { $CopGame = (Get-Content $pf -Raw).Trim() }
    $OgsrGame = $CopGame; $hint = '-CopGame "<каталог Call of Pripyat>" (путь запомнится в runtime\cop-1.6)'
} else {
    $pf = Join-Path $Root 'runtime\soc-1.0\game_path.txt'
    if (-not $Game -and (Test-Path $pf)) { $Game = (Get-Content $pf -Raw).Trim() }
    $OgsrGame = $Game; $hint = '-Game "<каталог Shadow of Chernobyl>" (путь запомнится в runtime\soc-1.0)'
}
if (-not $OgsrGame -or -not (Test-Path (Join-Path $OgsrGame 'gamedata\textures'))) {
    Warn "Движок собран, но runtime без ресурсов игры не готов: нужна игра с распакованной gamedata:"
    Warn "build.bat -Exhibit $OgsrName $hint"
    return
}

# fsgame.ltx: корень игры = runtime (exe в bin\, корень — на уровень выше), $app_data_root$ = appdata\.
# Пути — как у игры. $game_weathers$ — только у ЗП: по наличию этого имени OGSR выбирает погоду формата ЗП
# (config\environment\*.ltx, Environment.cpp: USED_COP_WEATHER), у ТЧ погода — секции system.ltx
$cfg = if ($OgsrIsCop) { 'configs\' } else { 'config\' }
$fsgame = @"
`$app_data_root`$          = true|  false| `$fs_root`$|        appdata\
`$game_data`$              = false| true|  `$fs_root`$|        gamedata\
`$game_ai`$                = true|  false| `$game_data`$|      ai\
`$game_spawn`$             = true|  false| `$game_data`$|      spawns\
`$game_levels`$            = true|  false| `$game_data`$|      levels\
`$level`$                  = false| false| `$game_levels`$
`$game_meshes`$            = true|  true|  `$game_data`$|      meshes\|  *.ogf;*.omf| Game Object files
`$game_anims`$             = true|  true|  `$game_data`$|      anims\|   *.anm;*.anms| Animation files
`$game_dm`$                = true|  true|  `$game_data`$|      meshes\|  *.dm| Detail Model files
`$game_shaders`$           = true|  true|  `$game_data`$|      shaders\
`$game_sounds`$            = true|  true|  `$game_data`$|      sounds\
`$game_textures`$          = true|  true|  `$game_data`$|      textures\
`$textures`$               = true|  true|  `$game_data`$|      textures\
`$game_config`$            = true|  false| `$game_data`$|      $cfg
`$game_scripts`$           = true|  false| `$game_data`$|      scripts\|  *.script| Game script files
`$logs`$                   = true|  false| `$app_data_root`$|  logs\
`$screenshots`$            = true|  false| `$app_data_root`$|  screenshots\
`$game_saves`$             = true|  false| `$app_data_root`$|  savedgames\
"@
if ($OgsrIsCop) {
    $fsgame += "`r`n" + '$game_weathers$          = true|  false| $game_config$|    environment\weathers' +
        "`r`n" + '$game_weather_effects$   = true|  false| $game_config$|    environment\weather_effects'
}
[IO.File]::WriteAllText((Join-Path $OgsrRuntime 'fsgame.ltx'), ($fsgame -replace "`r?`n", "`r`n") + "`r`n", $Cp1251)

Ogsr-Merge (Join-Path $OgsrRuntime 'gamedata') @((Join-Path $OgsrGame 'gamedata'), (Join-Path $OgsrRes 'gamedata')) @('levels', 'meshes', 'textures')
Ok "gamedata: игра ($OgsrGame) + $(Split-Path $OgsrRes -Leaf), ссылками"
New-Item -ItemType Directory -Force (Join-Path $OgsrRuntime 'appdata') | Out-Null
Ok "runtime: $OgsrRuntime"
