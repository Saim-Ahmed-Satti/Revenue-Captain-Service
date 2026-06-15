@echo off
setlocal EnableExtensions

echo ============================================
echo  Revenue Captain - Stopping Dev Environment
echo ============================================
echo.

set "STOPPED=0"

call :KillPort 8000 "Backend API"
call :KillPort 5173 "Frontend (Vite)"

:: Close titled console windows if still open
taskkill /FI "WINDOWTITLE eq Revenue Captain API" /F >nul 2>&1
if not errorlevel 1 set "STOPPED=1"
taskkill /FI "WINDOWTITLE eq Revenue Captain Dashboard" /F >nul 2>&1
if not errorlevel 1 set "STOPPED=1"

if "%STOPPED%"=="0" (
    echo [INFO] No running dev servers found on ports 8000 or 5173.
) else (
    echo.
    echo [OK] Dev environment stopped.
)

echo.
pause
exit /b 0

:KillPort
set "PORT=%~1"
set "LABEL=%~2"
set "FOUND=0"

for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":%PORT%" ^| findstr "LISTENING"') do (
    echo [STOP] %LABEL% - killing PID %%P on port %PORT%
    taskkill /PID %%P /F /T >nul 2>&1
    set "FOUND=1"
    set "STOPPED=1"
)

if "%FOUND%"=="0" (
    echo [SKIP] %LABEL% - nothing listening on port %PORT%
)

exit /b 0
