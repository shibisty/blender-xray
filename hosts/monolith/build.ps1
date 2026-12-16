# Экспонат monolith: X-Ray Monolith — движок S.T.A.L.K.E.R. Anomaly 1.5.3 (themrdemonized/xray-monolith, ветка master
# @ 028ccf5 «X-Ray Monolith Engine for S.T.A.L.K.E.R. Anomaly 1.5.3»), x64, один exe на рендер (AnomalyDX8/9/10/11 —
# R1/R2/R3/R4), движок, рендер и игра статически в одном exe. Подключается из корневого build.ps1 (dot-source): там уже
# проверены git и Visual Studio, заданы $Root, $Museum, $NoFetch, $Rebuild, $msbuild, $Toolset, $Cp1251 и
# Step/Ok/Info/Warn/Fail/Run/Reset-Submodule.
#
# Сборка: решение engine.sln записано под VS2015 (v140); собираем набором $Toolset, правки совместимости — без изменения
# проектов: hosts\monolith\compat\xrb.override.props (через ForceImportAfterCppTargets) и правки исходников
# hosts\monolith\patches (только то, что новый MSVC не принимает).
# Мост: в решении exe (xrEngine, конфигурация DX11 = ReleaseR4) ссылается на xrGame. Собираем решение целью xrEngine
# с ForceImportAfterCppTargets = hosts\monolith\xrb_inject.targets: ссылка на xrGame заменяется ссылкой на
# hosts\monolith\xrBridgeGame (статическая библиотека с фабрикой классов). Сейчас собирается рендер R4 (AnomalyDX11.exe).
# Ресурсы: установленная Anomaly 1.5.3 (-AnomalyGame): архивы db\ — ссылкой, gamedata — своя (туда пишет аддон).

$MonoTree    = Join-Path $Museum 'monolith'
$MonoRuntime = Join-Path $Root 'runtime\monolith'
$MonoHost    = Join-Path $Root 'hosts\monolith'

function Mono-Junction($link, $target) {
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

function Mono-FileLink($link, $target) {
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link -Force }
    cmd /c mklink /H "$link" "$target" | Out-Null
    if ($LASTEXITCODE -ne 0) { Copy-Item -LiteralPath $target -Destination $link -Force }
}

# ------------------------------------------------------------------------------------------------
Step 'X-Ray Monolith: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/monolith'))) -ne 0) { Fail 'git submodule update museum/monolith не удался' }
Reset-Submodule $MonoTree
foreach ($p in Get-ChildItem (Join-Path $MonoHost 'patches') -Filter '*.patch' -ErrorAction SilentlyContinue | Sort-Object Name) {
    if ((Run 'git' @('-C', $MonoTree, 'apply', '--ignore-whitespace', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# ------------------------------------------------------------------------------------------------
Step "X-Ray Monolith: сборка (DX11|x64, набор $Toolset)"

# NoDefaultCurrentDirectoryInExePath ломает «call msvcbuild.bat» в NMake-проекте LuaJIT
Remove-Item env:NoDefaultCurrentDirectoryInExePath -ErrorAction SilentlyContinue
$monoLogs = Join-Path $MonoTree '_build\xrb'                 # _build в .gitignore дерева
New-Item -ItemType Directory -Force $monoLogs | Out-Null
$log = Join-Path $monoLogs 'engine.log'
Info "библиотеки, AnomalyDX11.exe + мост, лог: $log"
# проекты записаны с v140 и Windows SDK 8.1 — подставляем свойствами MSBuild, файлы не меняем
# -m:2: рендеры R1-R4 со своими большими PCH параллельно (и каждый с /MP) упираются в память (C3859, C1076)
$x = @((Join-Path $MonoTree 'src\engine.sln'), '-nologo', '-v:minimal', '-m:2', '-t:xrEngine', '-p:Configuration=DX11', '-p:Platform=x64',
    "-p:PlatformToolset=$Toolset", '-p:WindowsTargetPlatformVersion=10.0',
    "-p:ForceImportAfterCppTargets=$(Join-Path $MonoHost 'xrb_inject.targets')",
    "-p:XrbBridgeProject=$(Join-Path $MonoHost 'xrBridgeGame\xrBridgeGame.vcxproj')",
    "-flp:LogFile=$log;Verbosity=normal")
if ($Rebuild) { $x[4] = '-t:xrEngine:Rebuild' }
if ((Run $msbuild $x) -ne 0) { Fail "сборка AnomalyDX11.exe не удалась. Пришли $log" }

# ------------------------------------------------------------------------------------------------
Step 'X-Ray Monolith: раскладка runtime'

$monoBinOut = Join-Path $MonoTree '_build\_game\bin_dbg'
$monoBin = Join-Path $MonoRuntime 'bin'
New-Item -ItemType Directory -Force $monoBin | Out-Null
foreach ($f in @('AnomalyDX11.exe', 'AnomalyDX11.pdb')) {
    if (-not (Test-Path (Join-Path $monoBinOut $f))) { Fail "после сборки нет $monoBinOut\$f" }
    Mono-FileLink (Join-Path $monoBin $f) (Join-Path $monoBinOut $f)
}
foreach ($n in 'd3dx9_43.dll', 'd3dx11_43.dll', 'D3DCompiler_43.dll') {
    if (-not (Test-Path (Join-Path $env:WINDIR "System32\$n"))) { Warn "нет $n в системе: поставь DirectX End-User Runtime (June 2010)" }
}
Ok "bin: $monoBin"

# игра: каталог установленной Anomaly 1.5.3 (bin\, db\, fsgame.ltx); путь запоминается в runtime\monolith\game_path.txt
$pf = Join-Path $MonoRuntime 'game_path.txt'
if (-not $AnomalyGame -and (Test-Path $pf)) { $AnomalyGame = (Get-Content $pf -Raw).Trim() }
if (-not $AnomalyGame -or -not (Test-Path (Join-Path $AnomalyGame 'db\shaders.db0'))) {
    Warn 'Движок собран, но runtime без ресурсов игры не готов: нужна установленная Anomaly 1.5.3:'
    Warn 'build.bat -Exhibit monolith -AnomalyGame "<каталог Anomaly>"'
    return
}
[IO.File]::WriteAllText($pf, $AnomalyGame, (New-Object Text.UTF8Encoding $false))

# библиотеки игры (tbb, icu, discord, OpenAL Soft) — жёсткими ссылками рядом с exe; exe игры не берём
foreach ($f in Get-ChildItem (Join-Path $AnomalyGame 'bin') -File | Where-Object { $_.Extension -ne '.exe' }) {
    Mono-FileLink (Join-Path $monoBin $f.Name) $f.FullName
}
# fsgame.ltx игры как есть: корень — каталог fsgame.ltx (runtime), архивы — db\ (ссылка на игру), gamedata — своя
Copy-Item (Join-Path $AnomalyGame 'fsgame.ltx') (Join-Path $MonoRuntime 'fsgame.ltx') -Force
Mono-Junction (Join-Path $MonoRuntime 'db') (Join-Path $AnomalyGame 'db')
foreach ($d in 'gamedata', 'appdata') { New-Item -ItemType Directory -Force (Join-Path $MonoRuntime $d) | Out-Null }
Ok "ресурсы: архивы $AnomalyGame\db — ссылкой"
Ok "runtime: $MonoRuntime"
