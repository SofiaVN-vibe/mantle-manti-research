@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run RUN_AGENT.bat once to finish setup first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m research_agent.cli
pause
