@echo off
rem xrb: put original xr_3da.exe, renderers and engine DLLs next to our xrGame.dll.
rem The original game xrGame.dll is not copied: the bridge takes its place.
robocopy x:\binaries x:\binaries_xrb *.exe *.dll /XF xrGame.dll xrGame.pdb /NJH /NJS /NP >nul
if errorlevel 8 exit /b 1
exit /b 0
