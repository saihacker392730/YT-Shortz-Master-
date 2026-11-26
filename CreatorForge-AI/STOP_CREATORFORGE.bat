@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0runtime\python\python.exe" (
  "%~dp0runtime\python\python.exe" "%~dp0app\manage.py" stop
) else (
  python "%~dp0app\manage.py" stop
)
if errorlevel 1 pause
endlocal
