@echo off
rem Clone museum engine sources (not part of this repository, see .gitignore).
rem X-Ray 1.0 (Shadow of Chernobyl): OpenXRay/xray at "Patch 1.0007rc1" - the leaked GSC tree before community fixes.
setlocal
cd /d "%~dp0.."
if not exist museum mkdir museum
if not exist museum\soc-1.0 (
  git clone https://github.com/OpenXRay/xray museum\soc-1.0 || exit /b 1
)
git -C museum\soc-1.0 checkout ff6e880 || exit /b 1
echo museum\soc-1.0 ready
