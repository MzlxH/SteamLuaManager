@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "SteamLuaManager.exe" (
  start "" "SteamLuaManager.exe"
  exit /b
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw run.py
) else (
  start "" python run.py
)
