@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   VTU BCS501 - Software Engineering Academic Portal
echo ============================================================

set "PY_CMD=python"
if exist ".venv\Scripts\python.exe" (
    set "PY_CMD=.venv\Scripts\python.exe"
)

%PY_CMD% --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found on PATH. Please install Python 3.10+.
    pause
    exit /b 1
)

echo [1/3] Checking dependencies...
%PY_CMD% -c "import fastapi, uvicorn, sqlalchemy, bcrypt, jwt" >nul 2>&1
if errorlevel 1 (
    echo Installing Python dependencies from requirements.txt...
    %PY_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
)

echo [2/3] Ensuring database is initialized and seeded...
%PY_CMD% -m backend.db.seed
if errorlevel 1 (
    echo [ERROR] Database initialization/seed failed. Check your .env settings.
    pause
    exit /b 1
)

echo [3/3] Starting FastAPI server at http://localhost:8000 ...
echo       Press Ctrl+C in this window to stop the server.
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul && start http://localhost:8000"
%PY_CMD% -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

if errorlevel 1 (
    echo.
    echo [ERROR] Server stopped unexpectedly.
    pause
)
