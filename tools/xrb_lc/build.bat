@echo off
rem build.bat <output folder> [path to vcvars64.bat]
if not "%~2"=="" call "%~2" >nul
cl /nologo /std:c++20 /O2 /fp:fast /arch:AVX2 /EHsc /MT /utf-8 /W3 /D_CRT_SECURE_NO_WARNINGS "%~dp0xrb_lc.cpp" /Fo"%~1\\" /Fe"%~1\xrb_lc.exe" || exit /b 1
del "%~1\xrb_lc.obj"
