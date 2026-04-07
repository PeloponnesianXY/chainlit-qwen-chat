@echo off
setlocal

cd /d "%~dp0"

set "OLLAMA_EXE=%LocalAppData%\Programs\Ollama\ollama.exe"
set "OLLAMA_URL=http://127.0.0.1:11434/api/tags"

echo Preparing your local AI chat workspace...
echo.
echo Step 1 of 2: Checking Ollama, the local model server that powers the downloaded LLM on this laptop.
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing '%OLLAMA_URL%' | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
  if exist "%OLLAMA_EXE%" (
    echo Ollama is not running yet, so it is being launched now.
    start "Ollama" "%OLLAMA_EXE%" serve
    timeout /t 5 /nobreak >nul
  ) else (
    echo Ollama could not be found at:
    echo %OLLAMA_EXE%
    echo Install Ollama or update this launcher before starting the chat app.
    echo.
  )
) else (
  echo Ollama is already running and ready.
)

echo.
echo Step 2 of 2: Launching the Chainlit chat interface at http://localhost:8001
echo Keep this window open while you use the app.
echo.

set "DEBUG=false"
python -m chainlit run app.py --port 8001

echo.
echo Chainlit stopped. Press any key to close this window.
pause >nul
