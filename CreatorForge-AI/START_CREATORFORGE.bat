@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
if exist "%~dp0runtime\python\python.exe" (
  "%~dp0runtime\python\python.exe" "%~dp0app\manage.py" start %*
) else (
  python "%~dp0app\manage.py" start %*
)
if errorlevel 1 (
  echo See logs\server.log and README.md for diagnostics.
  pause
)
endlocal
