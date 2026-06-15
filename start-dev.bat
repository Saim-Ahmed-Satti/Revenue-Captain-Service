@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
cd /d "%ROOT%"

echo ============================================
echo  Revenue Captain - Starting Dev Environment
echo ============================================
echo.

:: --- Python / backend setup ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.11+ and add it to PATH.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [SETUP] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

echo [SETUP] Checking Python dependencies...
call ".venv\Scripts\activate.bat"
python -c "import fastapi, uvicorn, sqlalchemy, pydantic" >nul 2>&1
if errorlevel 1 (
    echo [SETUP] Installing Python requirements...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] pip install failed.
        pause
        exit /b 1
    )
) else (
    echo [OK] Python dependencies already installed.
)

:: --- Node / frontend setup ---
where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm not found. Install Node.js 18+ and add it to PATH.
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [SETUP] Installing frontend dependencies...
    pushd frontend
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        popd
        pause
        exit /b 1
    )
    popd
) else (
    echo [OK] Frontend dependencies already installed.
)

if not exist "frontend\.env" (
    if exist "frontend\.env.example" (
        echo [SETUP] Creating frontend\.env from .env.example...
        copy /Y "frontend\.env.example" "frontend\.env" >nul
    )
)

:: --- Avoid duplicate servers ---
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo [WARN] Port 8000 is already in use ^(PID %%P^). Run stop-dev.bat first.
    pause
    exit /b 1
)
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":5173" ^| findstr "LISTENING"') do (
    echo [WARN] Port 5173 is already in use ^(PID %%P^). Run stop-dev.bat first.
    pause
    exit /b 1
)

echo.
echo [START] Backend  - http://127.0.0.1:8000
echo [START] Frontend - http://localhost:5173
echo.

start "Revenue Captain API" cmd /k ""%ROOT%\scripts\run-backend.bat""
timeout /t 2 /nobreak >nul
start "Revenue Captain Dashboard" cmd /k ""%ROOT%\scripts\run-frontend.bat""

echo.
echo Both servers are starting in separate windows.
echo Use stop-dev.bat to shut them down.
echo.
pause
