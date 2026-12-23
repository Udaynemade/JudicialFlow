@echo off
setlocal
cd /d "%~dp0"
title JudicialFlow Setup

echo ==================================================
echo  JudicialFlow - Judicial Case Prioritization
echo ==================================================
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python was not found. Install Python 3.11 or newer and select "Add Python to PATH".
  pause
  exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo ERROR: Node.js was not found. Install Node.js 20 or newer, then reopen this file.
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo ERROR: npm was not found. Reinstall Node.js with npm included.
  pause
  exit /b 1
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo [1/4] Creating Python virtual environment...
  python -m venv backend\.venv
  if errorlevel 1 goto failed
)
echo [2/4] Installing backend packages (requires internet on first run)...
call backend\.venv\Scripts\python.exe -m pip install --upgrade pip
call backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto failed

echo [3/4] Installing frontend packages (requires internet on first run)...
cd frontend
call npm install
if errorlevel 1 goto failed_frontend
cd ..
echo [4/4] Opening backend and frontend windows...
start "JudicialFlow API" cmd /k "cd /d ""%~dp0backend"" && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul
start "JudicialFlow Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev -- --host 127.0.0.1"
timeout /t 3 /nobreak >nul
start "" "http://localhost:5173"
echo.
echo JudicialFlow should open in your browser at http://localhost:5173
echo API documentation: http://localhost:8000/docs
echo Demo mode works without MongoDB or an AI API key.
echo Keep both terminal windows open while using the app.
pause
exit /b 0

:failed_frontend
cd ..
:failed
echo.
echo Setup did not finish. Read the error above, check internet access, then run START_WINDOWS.bat again.
pause
exit /b 1
