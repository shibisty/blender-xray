@echo off
rem Clone museum engine sources (not part of this repository, see .gitignore).
rem X-Ray 1.0 (Shadow of Chernobyl): OpenXRay/xray, pinned commit.
setlocal
cd /d "%~dp0.."
if not exist museum mkdir museum
if not exist museum\soc-1.0 (
  git clone https://github.com/OpenXRay/xray museum\soc-1.0 || exit /b 1
)
git -C museum\soc-1.0 checkout d7b23596a70374d8a7ffda0e98852f93ce985182 || exit /b 1
echo museum\soc-1.0 ready
