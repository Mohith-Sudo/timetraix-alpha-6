@echo off
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%PATH%"
echo.
echo  Stopping Timetraix Alpha-6...
echo.
docker compose down
echo.
echo  Stack stopped.
echo.
pause
