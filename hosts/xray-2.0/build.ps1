# Экспонат xray-2.0: X-Ray 2.0 (прототип S.T.A.L.K.E.R. 2, 2011), рендер DX11, x64.
# Подключается из корневого build.ps1 (dot-source): там уже проверены git, Visual Studio, набор инструментов,
# заданы $Root, $Museum, $Config, $NoFetch, $Rebuild, $msbuild, $Toolset, $vsPath и Step/Ok/Info/Warn/Fail/Run.
#
# Исходники: подмодуль museum\xray-2.0 = tsnest/xray-2-2011 @ 1795aa3 (дерево движка 2011 года, решение VS2008).
# Проекты .vcproj переводятся в .vcxproj своим конвертером (tools\vcproj2vcxproj.py, нужен Python 3), сборка —
# Release|x64, MSVC STL вместо STLport (compat\xrb.override.props), правки совместимости — patches\.
# Закрытые библиотеки, которых нет в дереве, заменены своими (compat\): ATI_Compress (кодер BC1-BC5 для
# texture_compressor) и SpeedTree 5.2 (заглушка: деревья не рисуются, в мосту их нет).
# DirectX: D3DX9/11 — пакет NuGet Microsoft.DXSDK.D3DX; XAudio2 2.7/X3DAudio/XAPO (звук) — DirectX SDK June 2010
# (DXSDK_Jun10.exe с download.microsoft.com, ~600 МБ, сверка sha256 и подписи; берутся только Include и Lib\x64).
# Ресурсы: из архива прототипа «S.T.A.L.K.E.R. 2 (Dec 7, 2011 prototype).7z» (-Xr2Archive, 15.6 ГБ) распаковывается
# только нужное рендеру (~150 МБ): шейдеры, материалы, эффекты, конфиги рендера, текстуры движка и редактора.

$Xr2Tree    = Join-Path $Museum 'xray-2.0'
$Xr2Src     = Join-Path $Xr2Tree 'sources'
$Xr2Out     = Join-Path $Xr2Tree 'binaries'
$Xr2Bin     = Join-Path $Xr2Out 'x64'
$Xr2Libs    = Join-Path $Xr2Bin 'libraries'
$Xr2Host    = Join-Path $Root 'hosts\xray-2.0'
$Xr2Runtime = Join-Path $Root 'runtime\xray-2.0'
$Xr2Dsgn    = Join-Path $Xr2Runtime 'xr2-dsgn'          # раскладка прототипа: build\x64 (exe, cwd), mounts, resources
$Xr2Exe     = Join-Path $Xr2Dsgn 'build\x64'

if ($Config -ne 'Release') { Warn "X-Ray 2.0 собирается только как Release|x64 (задано $Config)" }

$py = Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue | Select-Object -First 1 }
if (-not $py) { Fail 'для X-Ray 2.0 нужен Python 3 в PATH (конвертер проектов VS2008)' }
$sevenZip = Get-Command 7z -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $sevenZip) { $sevenZip = Join-Path $env:ProgramFiles '7-Zip\7z.exe' }
if (-not (Test-Path $sevenZip)) { Fail 'для X-Ray 2.0 нужен 7-Zip (https://www.7-zip.org): DirectX SDK и архив прототипа' }

# ------------------------------------------------------------------------------------------------
Step 'X-Ray 2.0: исходники'

$a = @('-C', $Root, 'submodule', 'update', '--init', '--checkout', '--force', '--depth', '1')
if ($NoFetch) { $a += '--no-fetch' }
if ((Run 'git' ($a + @('--', 'museum/xray-2.0'))) -ne 0) { Fail 'git submodule update museum/xray-2.0 не удался' }
# сброс правок прошлого запуска; binaries\ (выходы сборки, в .gitignore дерева нет) не трогаем
if ((Run 'git' @('-C', $Xr2Tree, 'reset', '-q', '--hard')) -ne 0) { Fail "git reset в $Xr2Tree" }
Run 'git' @('-C', $Xr2Tree, 'clean', '-q', '-f', '-d', '-e', '/binaries/') | Out-Null
Ok "xray-2.0: $(git -C $Xr2Tree log -1 --format='%h %ad %s' --date=short)"

foreach ($p in Get-ChildItem (Join-Path $Xr2Host 'patches') -Filter '*.patch' | Sort-Object Name) {
    if ((Run 'git' @('-C', $Xr2Tree, 'apply', '--whitespace=nowarn', $p.FullName)) -ne 0) { Fail "не применилась правка $($p.Name)" }
    Ok "правка: $($p.Name)"
}

# ------------------------------------------------------------------------------------------------
Step 'X-Ray 2.0: DirectX'

$d3dx = Join-Path $Root 'deps\microsoft.dxsdk.d3dx'
if (-not (Test-Path (Join-Path $d3dx 'build\native\release\lib\x64\d3dx11.lib'))) {
    Info 'D3DX9/11: пакет NuGet Microsoft.DXSDK.D3DX (Microsoft)'
    New-Item -ItemType Directory -Force (Split-Path $d3dx) | Out-Null
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -UseBasicParsing -Uri 'https://www.nuget.org/api/v2/package/Microsoft.DXSDK.D3DX' -OutFile "$d3dx.zip"
    Expand-Archive -Force "$d3dx.zip" $d3dx
    Remove-Item "$d3dx.zip"
}
Ok "D3DX: $d3dx"

$dxsdk = Join-Path $Root 'deps\dxsdk_jun2010_full\DXSDK'
if (-not (Test-Path (Join-Path $dxsdk 'Lib\x64\XAPOFX.lib'))) {
    $dl = Join-Path $Root 'deps\dxsdk_jun10_dl'
    $exe = Join-Path $dl 'DXSDK_Jun10.exe'
    New-Item -ItemType Directory -Force $dl | Out-Null
    if (-not (Test-Path $exe)) {
        Info 'DirectX SDK June 2010: скачиваю DXSDK_Jun10.exe (~600 МБ, download.microsoft.com)…'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://download.microsoft.com/download/A/E/7/AE743F1F-632B-4809-87A9-AA1BB3458E31/DXSDK_Jun10.exe' -OutFile $exe
    }
    $hash = (Get-FileHash -Algorithm SHA256 $exe).Hash
    if ($hash -ne '705271DC83BFEE54D9B94E028426E288D5F070784B7446D164F48ECFBB2A02CB') { Remove-Item $exe; Fail "DXSDK_Jun10.exe: не тот sha256 ($hash)" }
    $sig = Get-AuthenticodeSignature $exe
    if ($sig.Status -ne 'Valid') { Fail "DXSDK_Jun10.exe: подпись $($sig.Status)" }
    # только заголовки и библиотеки x64 — SDK не устанавливается
    if ((Run $sevenZip @('x', '-y', $exe, "-o$(Split-Path $dxsdk)", 'DXSDK\Include\*', 'DXSDK\Lib\x64\*', '-bso0', '-bsp0')) -ne 0) { Fail 'не распаковался DXSDK_Jun10.exe' }
    Remove-Item -Recurse -Force $dl
}
Ok "DirectX SDK June 2010: $dxsdk"

# ------------------------------------------------------------------------------------------------
Step 'X-Ray 2.0: проекты VS2008 -> MSBuild'

New-Item -ItemType Directory -Force $Xr2Libs, (Join-Path $Xr2Out 'logs') | Out-Null
$list = Join-Path $Xr2Out 'xrb_projects.txt'
if ((Run $py.Source @((Join-Path $Xr2Host 'tools\vcproj2vcxproj.py'), $Xr2Src, '--toolset', $Toolset, '--list', $list)) -ne 0) {
    Fail 'не сработал конвертер проектов (hosts\xray-2.0\tools\vcproj2vcxproj.py)'
}
Add-Content -Path $list -Value "xrb_host`t$(Join-Path $Xr2Host 'xrb_host\xrb_host.vcxproj')" -Encoding UTF8

# замены закрытых библиотек: собираются компилятором напрямую до проектов, которым они нужны
$vcvars = Join-Path $vsPath 'VC\Auxiliary\Build\vcvars64.bat'
$obj = Join-Path $Xr2Bin 'intermediates\Release\xrb_compat'
New-Item -ItemType Directory -Force $obj | Out-Null
$atiLib = Join-Path $Xr2Src 'amd\compress\vc8\MT DLL Release\x64'
New-Item -ItemType Directory -Force $atiLib | Out-Null
$cmd = @"
@echo off
call "$vcvars" >nul || exit /b 1
cl /nologo /c /O2 /MD /W3 /DNDEBUG /Fo"$obj\ati_compress_xrb.obj" "$Xr2Host\compat\ati_compress\ati_compress_xrb.cpp" || exit /b 1
lib /nologo /out:"$atiLib\ati_compress_mt_dll_vc8.lib" "$obj\ati_compress_xrb.obj" || exit /b 1
cl /nologo /c /O2 /MD /EHsc /W3 /DWIN64 /DNDEBUG /I"$Xr2Src" /Fo"$obj\speedtree_xrb.obj" "$Xr2Host\compat\speedtree\speedtree_xrb.cpp" || exit /b 1
lib /nologo /out:"$Xr2Libs\SpeedTreeCore_v5.2_VC80MTDLL64_Static.lib" "$obj\speedtree_xrb.obj" || exit /b 1
lib /nologo /out:"$Xr2Libs\SpeedTreeForest_v5.2_VC80MTDLL64_Static.lib" "$obj\speedtree_xrb.obj" || exit /b 1
"@
$cmdFile = Join-Path $obj 'xrb_compat.cmd'
[IO.File]::WriteAllText($cmdFile, $cmd)
if ((Run 'cmd.exe' @('/c', $cmdFile)) -ne 0) { Fail 'не собрались замены ATI_Compress / SpeedTree (hosts\xray-2.0\compat)' }
Ok 'ATI_Compress, SpeedTree 5.2: замены из hosts\xray-2.0\compat'

# ------------------------------------------------------------------------------------------------
Step 'X-Ray 2.0: сборка (Release|x64)'

$common = @('/p:Configuration=Release', '/p:Platform=x64', "/p:PlatformToolset=$Toolset", "/p:SolutionDir=$Xr2Src\",
    "/p:XrbOverrideProps=$Xr2Host\compat\xrb.override.props", "/p:XrbD3dx=$d3dx\build\native\", "/p:DXSDK_DIR=$dxsdk\",
    "/p:XrbLibDir=$Xr2Libs\", '/m', '/nologo', '/v:minimal')
if ($Rebuild) { $target = '/t:Rebuild' } else { $target = '/t:Build' }
# игра (game, stalker2) мосту не нужна: хост — свой exe поверх engine_pc
$skip = @('game', 'stalker2 - PC - Windows')
foreach ($line in Get-Content $list) {
    $name, $proj = $line -split "`t", 2
    if (-not $proj -or $skip -contains $name) { continue }
    $log = Join-Path $Xr2Out ("logs\" + ($name -replace '[^\w.-]', '_') + '.log')
    Info "$name"
    if ((Run $msbuild (@($proj, $target) + $common + @("/flp:LogFile=$log;Verbosity=normal"))) -ne 0) {
        Fail "не собрался $name. Пришли $log"
    }
}
if (-not (Test-Path (Join-Path $Xr2Bin 'xrb-xray2.exe'))) { Fail "после сборки нет $Xr2Bin\xrb-xray2.exe" }
Ok "хост: $Xr2Bin\xrb-xray2.exe"

# ------------------------------------------------------------------------------------------------
Step 'X-Ray 2.0: ресурсы прототипа'

$archivePathFile = Join-Path $Xr2Runtime 'archive_path.txt'
if (-not $Xr2Archive -and (Test-Path $archivePathFile)) { $Xr2Archive = (Get-Content $archivePathFile -Raw).Trim() }
if (-not $Xr2Archive) {
    $guess = Join-Path $env:USERPROFILE 'Downloads\S.T.A.L.K.E.R. 2 (Dec 7, 2011 prototype).7z'
    if (Test-Path $guess) { $Xr2Archive = $guess }
}
if (-not $Xr2Archive -or -not (Test-Path $Xr2Archive)) {
    Fail 'нужен архив прототипа: build.bat -Exhibit xray-2.0 -Xr2Archive "<путь>\S.T.A.L.K.E.R. 2 (Dec 7, 2011 prototype).7z" (запомнится)'
}
New-Item -ItemType Directory -Force $Xr2Runtime | Out-Null
Set-Content -Path $archivePathFile -Value $Xr2Archive -Encoding UTF8

# что берётся из архива: всё, что читает рендер без уровня (шейдеры, материалы, эффекты, конфиги, текстуры
# движка и шаблона материала моста); исполняемые файлы прототипа не нужны — хост собран из исходников
$s = 'xr2-dsgn/resources/sources'
$wanted = @('xr2-dsgn/mounts', "$s/startup.cfg", "$s/shaders", "$s/materials", "$s/material_instances", "$s/effects",
    "$s/render", "$s/stages", "$s/library", "$s/textures/editor", "$s/textures/engine", "$s/textures/fx", "$s/textures/ui",
    "$s/textures/no_texture.tga", "$s/textures/no_texture.options",
    "$s/textures/test/sky_19_cube.tga", "$s/textures/test/sky_19_cube.options",
    "$s/textures/test/sky_19_cube#small.tga", "$s/textures/test/sky_19_cube#small.options",
    "$s/textures/test/terrain_debug_bump.tga", "$s/textures/test/terrain_debug_bump.options",
    "$s/textures/props/barrel/baked_barrel_big_1_spec.tga", "$s/textures/props/barrel/baked_barrel_big_1_spec.options")
$marker = Join-Path $Xr2Dsgn 'xrb_resources.txt'
$wantedText = ($wanted -join "`n")
if (-not (Test-Path $marker) -or ((Get-Content $marker -Raw).Trim() -ne $wantedText.Trim())) {
    Info "распаковка из $Xr2Archive (~150 МБ)…"
    $listFile = Join-Path $Xr2Runtime 'xrb_extract.txt'
    [IO.File]::WriteAllText($listFile, $wantedText)
    if ((Run $sevenZip @('x', '-y', $Xr2Archive, "-o$Xr2Runtime", "@$listFile", '-x!*.exe', '-x!*.dll', '-x!*.psd', '-x!*.tif', '-bso0', '-bsp0')) -ne 0) {
        Fail "не распаковался $Xr2Archive"
    }
    Remove-Item $listFile
    [IO.File]::WriteAllText($marker, $wantedText)
}
if (-not (Test-Path (Join-Path $Xr2Dsgn 'resources\sources\shaders'))) { Fail "в $Xr2Dsgn нет resources\sources\shaders: не тот архив?" }
Ok "ресурсы: $Xr2Dsgn\resources"

# ------------------------------------------------------------------------------------------------
Step 'X-Ray 2.0: раскладка runtime'

# resources\exported монтируется всегда (mounts\resources.mount), а движок падает на несуществующей папке
# (vfs: «mount physical path doesnt exist» -> ACCESS_VIOLATION): из архива её содержимое не нужно, папка — пустая.
# xrb_gamedata — текстуры сцены от аддона (DDS), appdata — журнал аддона
New-Item -ItemType Directory -Force $Xr2Exe, (Join-Path $Xr2Dsgn 'user_data'), (Join-Path $Xr2Dsgn 'xrb_gamedata'), (Join-Path $Xr2Dsgn 'appdata'), (Join-Path $Xr2Dsgn 'resources\exported') | Out-Null
# кэш сконвертированных ресурсов (DDS, модели) пишет сам движок; после пересборки компрессора текстур — заново
$tc = Join-Path $Xr2Bin 'xray_texture_compressor.dll'
$tcOld = Join-Path $Xr2Exe 'xray_texture_compressor.dll'
$converted = Join-Path $Xr2Dsgn 'resources\platforms'
if ((Test-Path $converted) -and (-not (Test-Path $tcOld) -or (Get-Item $tc).LastWriteTime -ne (Get-Item $tcOld).LastWriteTime)) {
    Remove-Item -Recurse -Force $converted
    Info 'кэш resources\platforms сброшен (новый компрессор текстур)'
}
foreach ($f in @('xrb-xray2', 'xray_engine_pc', 'xray_texture_compressor', 'xray_nvtt', 'xray_FreeImage', 'bugtrap-x64')) {
    foreach ($ext in @('.exe', '.dll', '.pdb')) {
        $p = Join-Path $Xr2Bin "$f$ext"
        if (Test-Path $p) { Copy-Item $p $Xr2Exe -Force }
    }
}
foreach ($n in @('d3dx9_43.dll', 'd3dx11_43.dll', 'D3DCompiler_43.dll')) {
    $f = Get-ChildItem (Join-Path $d3dx 'build\native\release\bin\x64') -File -Filter $n -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($f) { Copy-Item $f.FullName $Xr2Exe -Force } else { Fail "нет $n в $d3dx" }
}
Ok "хост: $Xr2Exe\xrb-xray2.exe"
