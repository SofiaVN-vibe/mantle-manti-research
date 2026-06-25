@echo off
setlocal
cd /d "%~dp0"
title Manti Browser Search Setup

echo Initializing browser-search and Camofox sources...
git submodule update --init --recursive integrations/browser-search integrations/camofox-browser
if errorlevel 1 goto :failed

echo Installing CloakBrowser dependencies...
pushd integrations\browser-search
call npm install --no-package-lock
if errorlevel 1 (
    popd
    goto :failed
)
node -e "import('cloakbrowser').then(c=>c.ensureBinary()).catch(e=>{console.error(e);process.exit(1)})"
if errorlevel 1 (
    popd
    goto :failed
)
popd
echo CloakBrowser is ready.

where docker >nul 2>&1
if errorlevel 1 (
    echo.
    echo CloakBrowser is available, but Docker Desktop is required for SearXNG and Camofox.
    echo Install it, restart Windows if requested, then run this file again to enable all tiers.
    echo.
    echo Opening the official Docker Desktop installation page...
    start "" "https://docs.docker.com/desktop/setup/install/windows-install/"
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo Docker Desktop is installed but not running. Start Docker Desktop first.
    pause
    exit /b 1
)

echo Starting browser-search SearXNG on http://localhost:8080 ...
docker compose -f integrations\browser-search-compose.yml up -d
if errorlevel 1 (
    echo Failed to start SearXNG.
    pause
    exit /b 1
)

echo Waiting for SearXNG...
timeout /t 8 /nobreak >nul
curl.exe -fsS "http://localhost:8080/search?format=json&q=Mantle" >nul
if errorlevel 1 (
    echo SearXNG started but is not ready yet. Wait one minute and refresh Manti.
) else (
    echo Browser Search is ready.
)

echo Starting Camofox on http://localhost:9377 ...
powershell -ExecutionPolicy Bypass -File integrations\start-camofox.ps1 up
if errorlevel 1 (
    echo Camofox build/start failed. SearXNG and CloakBrowser remain available.
)

echo Waiting for Camofox browser engine...
set /a CAMOFOX_WAIT=0
:wait_camofox
curl.exe -fsS "http://localhost:9377/health" 2>nul | findstr /R /C:"browserRunning.:true" >nul
if not errorlevel 1 goto :camofox_ready
set /a CAMOFOX_WAIT+=1
if %CAMOFOX_WAIT% GEQ 15 goto :camofox_not_ready
timeout /t 2 /nobreak >nul
goto :wait_camofox

:camofox_ready
echo Camofox is ready.
pause
exit /b 0

:camofox_not_ready
echo Camofox is still warming up; Manti will use CloakBrowser until it is ready.
pause
exit /b 0

:failed
echo Browser Search setup failed. Review the error above.
pause
exit /b 1
