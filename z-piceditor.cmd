@echo off
setlocal
set "DIR=%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%DIR%scripts\z_picedit.py" %*
) else (
  python "%DIR%scripts\z_picedit.py" %*
)
