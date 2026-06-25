@echo off
setlocal EnableExtensions
title Mantle DeFi Research Agent
cd /d "%~dp0"

echo ============================================================
echo              Mantle DeFi Research Agent
echo ============================================================
echo.

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js 20+ is not installed or not in PATH.
    echo Install it from https://nodejs.org/ and run this file again.
    goto :failed
)

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.11+ is not installed or not in PATH.
    echo Install it from https://www.python.org/downloads/ and enable Add to PATH.
    goto :failed
)

if not exist "node_modules\" (
    echo [1/5] Installing Mantle Scaffold dependencies...
    call npm install
    if errorlevel 1 goto :failed
) else (
    echo [1/5] Mantle Scaffold dependencies are ready.
)

if not exist "skills\skills\mantle-defi-operator\SKILL.md" (
    echo [2/5] Initializing Mantle AI Agent Skills...
    call npm run skills:init
    if errorlevel 1 goto :failed
) else (
    echo [2/5] Mantle AI Agent Skills are ready.
)

if not exist "integrations\browser-search\SKILL.md" (
    echo [2/5] Initializing optional browser-search integration...
    git submodule update --init --recursive integrations/browser-search
)
if not exist "integrations\camofox-browser\README.md" (
    echo [2/5] Initializing optional Camofox integration...
    git submodule update --init --recursive integrations/camofox-browser
)

if not exist "integrations\browser-search\node_modules\cloakbrowser" (
    echo [2/5] Installing CloakBrowser fallback...
    pushd integrations\browser-search
    call npm install --no-package-lock --ignore-scripts
    if errorlevel 1 (
        popd
        goto :failed
    )
    popd
)
pushd integrations\browser-search
node -e "import('cloakbrowser').then(c=>c.ensureBinary()).catch(e=>{console.error(e);process.exit(1)})"
if errorlevel 1 (
    popd
    goto :failed
)
popd

if not exist "packages\mcp\dist\index.js" (
    echo [3/5] Building Mantle MCP server...
    call npm run build
    if errorlevel 1 goto :failed
) else (
    echo [3/5] Mantle MCP server is ready.
)

if not exist ".venv\Scripts\python.exe" (
    echo [4/5] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 goto :failed
)

echo [4/5] Checking Python dependencies...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto :failed

if not exist ".env" (
    echo [5/5] Creating .env configuration...
    copy /y ".env.research.example" ".env" >nul
)

findstr /B /C:"OPENAI_BASE_URL=http://localhost:11434/v1" ".env" >nul 2>&1
if errorlevel 1 (
    echo.>> ".env"
    echo # Free local Ollama provider - active values>> ".env"
    echo LLM_PROVIDER=openai>> ".env"
    echo OPENAI_API_KEY=ollama>> ".env"
    echo OPENAI_BASE_URL=http://localhost:11434/v1>> ".env"
    echo OPENAI_MODEL=qwen3:4b>> ".env"
)

where ollama >nul 2>&1
if errorlevel 1 (
    echo [5/5] Ollama is not installed. Installing the free local runtime...
    where winget >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] winget is unavailable. Install Ollama from https://ollama.com/download/windows
        goto :failed
    )
    winget install --id Ollama.Ollama -e --accept-package-agreements --accept-source-agreements
    if errorlevel 1 goto :failed
    set "PATH=%LOCALAPPDATA%\Programs\Ollama;%PATH%"
)

where ollama >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Ollama was installed but is not available in PATH yet.
    echo Restart Windows, then run this file again.
    goto :failed
)

ollama list >nul 2>&1
if errorlevel 1 (
    echo [5/5] Starting Ollama...
    start "Ollama" /min ollama serve
    timeout /t 4 /nobreak >nul
)

ollama list 2>nul | findstr /I /C:"qwen3:4b" >nul
if errorlevel 1 (
    echo [5/5] Downloading qwen3:4b once. This can take several minutes...
    ollama pull qwen3:4b
    if errorlevel 1 goto :failed
)

echo [5/5] Free local Ollama model is ready.
where docker >nul 2>&1
if not errorlevel 1 (
    docker info >nul 2>&1
    if not errorlevel 1 (
        docker compose -f integrations\browser-search-compose.yml up -d >nul 2>&1
        curl.exe -fsS "http://localhost:9377/health" >nul 2>&1
        if errorlevel 1 powershell -ExecutionPolicy Bypass -File integrations\start-camofox.ps1 up
    )
)
echo.
echo Starting Manti web interface. Your browser will open automatically.
echo ============================================================
echo.
".venv\Scripts\python.exe" -m streamlit run research_agent\ui.py --server.headless false --browser.gatherUsageStats false
set "AGENT_EXIT=%ERRORLEVEL%"

echo.
if not "%AGENT_EXIT%"=="0" (
    echo Manti stopped with exit code %AGENT_EXIT%.
) else (
    echo Manti stopped normally.
)
pause
exit /b %AGENT_EXIT%

:failed
echo.
echo Setup or startup failed. Review the message above.
pause
exit /b 1
