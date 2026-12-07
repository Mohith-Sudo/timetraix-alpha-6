@echo off
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%PATH%"
echo.
echo  ========================================
echo   Timetraix Alpha-6  —  FINAL BUILD
echo  ========================================
echo.

REM Fast start by default (no rebuild).
REM To force a full rebuild once:  START-ALPHA.bat build
if /I "%~1"=="build" (
  echo  Full rebuild requested...
  echo  (This can take several minutes the first time)
  echo.
  docker compose up --build -d
) else (
  echo  Quick start — using existing image (no rebuild)...
  echo  Tip: run  START-ALPHA.bat build  only when code/Docker changed.
  echo.
  docker compose up -d
)

if errorlevel 1 (
  echo.
  echo  Start failed. Is Docker Desktop running?
  echo.
  pause
  exit /b 1
)

echo.
echo  Waiting for app to become ready...
set /a _tries=0
:wait_loop
set /a _tries+=1
docker compose ps --status running 2>nul | findstr /I "web" >nul
if not errorlevel 1 goto ready
if %_tries% GEQ 40 goto ready
timeout /t 3 /nobreak >nul
goto wait_loop

:ready
echo.
echo  Open:  http://localhost:8000
echo  Login: admin / Admin@Alpha#2026
echo         HR    / Q12345678#
echo.
echo  See TEAM_RUN_GUIDE.md for full team logins.
echo.
start "" "http://localhost:8000"
pause
